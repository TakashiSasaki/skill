"""SQLite persistence for a versioned local content catalog. Standard library only."""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from typing import Iterable

ROOT = Path(__file__).resolve().parent
BLOCK = 32_768
STATES = {'ok','partial','empty','structure','error','changed','denied','missing','unsupported'}
STREAMS = {'body','details','source'}


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def dumps(value):
    try:
        s = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',',':'))
        s.encode()
        return s
    except UnicodeError:
        return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(',',':'))


def hexdigest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def connect(path, readonly=False):
    url=Path(path).resolve().as_uri()+('?mode=ro' if readonly else '?mode=rw')
    db=sqlite3.connect(url,uri=True,timeout=90)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA cache_size=-48000')
    db.execute('PRAGMA temp_store=MEMORY')
    return db


@contextmanager
def transaction(db):
    db.execute('SAVEPOINT body_op')
    try:
        yield
    except BaseException:
        db.execute('ROLLBACK TO body_op')
        raise
    finally:
        db.execute('RELEASE body_op')


def available_bytes(path):
    from shutil import disk_usage
    return disk_usage(path).free


def upgrade_copy(before, after):
    """Seed a private new database. The input is always opened read-only."""
    dest=Path(after).resolve()
    dest.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
    with closing(connect(before,True)) as src:
        version=src.execute('PRAGMA user_version').fetchone()[0]
        if version!=3:
            raise ValueError('Expected a v3 source catalog')
        if src.execute('PRAGMA quick_check').fetchone()[0]!='ok':
            raise ValueError('Source integrity check failed')
        with dest.open('xb'):
            pass
        try:
            with closing(connect(dest)) as out:
                src.backup(out)
                out.executescript((ROOT/'body.sql').read_text(encoding='utf-8'))
                out.executescript((ROOT/'refresh.sql').read_text(encoding='utf-8'))
                if out.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Broken references')
        except BaseException:
            dest.unlink(missing_ok=True)
            raise


def start_run(db,run,description):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',run):
        raise ValueError('Invalid run name')
    db.execute('INSERT OR IGNORE INTO ingestion_runs(run_id,start_utc,description,state) VALUES(?,?,?,?)',
               (run,stamp(),description,'open'))
    if db.execute('SELECT state FROM ingestion_runs WHERE run_id=?',(run,)).fetchone()[0]!='open':
        raise ValueError('Closed run. Choose a new run name.')


def iso_match(left,right):
    if not left or not right:return False
    if left==right:return True
    try:
        return datetime.fromisoformat(left.replace('Z','+00:00'))==datetime.fromisoformat(right.replace('Z','+00:00'))
    except (TypeError,ValueError):return False


def walk_blocks(text):
    start=0
    while start<len(text):
        stop=min(len(text),start+BLOCK)
        if stop<len(text):
            boundary=text.rfind('\n',max(start+1,stop-1024),stop)
            if boundary!=-1:stop=boundary+1
        yield start,text[start:stop]
        start=stop


def store_blocks(db,record,stream,text):
    for part,(start,chunk) in enumerate(walk_blocks(text)):
        digest=hashlib.sha256(chunk.encode('utf-8')).digest()
        b=db.execute('SELECT block_id,characters FROM body_blocks WHERE digest=?',(digest,)).fetchone()
        if b is None:
            block=db.execute('INSERT INTO body_blocks(digest,characters,body) VALUES(?,?,?)',
                             (digest,len(chunk),chunk)).lastrowid
        else:
            if b[1]!=len(chunk):raise ValueError('Inconsistent block size')
            block=b[0]
        db.execute('INSERT INTO content_parts VALUES(?,?,?,?,?)',(record,stream,part,start,block))


def read_parts(db,record,stream='body',start=0,limit=None):
    """Iterate over Unicode ranges without materializing the whole document."""
    if stream not in STREAMS or start<0 or (limit is not None and limit<0):
        raise ValueError('Invalid stream position')
    stop=start+limit if limit is not None else 2**62
    for p,s in db.execute('''SELECT offset_chars,body FROM content_parts p JOIN body_blocks b USING(block_id)
                    WHERE record_id=? AND stream=? AND offset_chars<? AND offset_chars+characters>?
                    ORDER BY part_no''',(record,stream,stop,start)):
        yield s[max(0,start-p):stop-p]


def current_row(db,k):
    return db.execute('SELECT r.* FROM content_sources s JOIN content_records r USING(file_key,record_id) WHERE s.file_key=?',(k,)).fetchone()


def locations(obj,text):
    """Locations use 0-based code point offsets. Original vendor indexes stay in details."""
    pos=0
    if obj.get('method') in ('google-sheet','google-slide','word','excel','ppt'):
        from office.office_locations import locations as areas
        yield from areas(obj,text)
        return
    pages=obj.get('page_map') or []
    if pages:
        scores=obj.get('confidence') or {}
        for item in pages:
            if not isinstance(item,(tuple,list)) or len(item)<3:continue
            page,source,n=item[:3]
            if not isinstance(n,int) or n<0 or pos+n>len(text):continue
            conf=scores.get(str(page)) if isinstance(scores,dict) else None
            if not isinstance(conf,(float,int)):conf=None
            yield (str(page)+'ページ',str(source),pos,n,conf,None)
            pos+=n
            if text.startswith('\n\f\n',pos):pos+=3
        return
    if obj.get('method')=='google-docs':
        h=(obj.get('raw') or {}).get('paragraphs',[])
        # The native paragraph structure and UTF-16 offsets are stored in full in details.
        # Limit the cross-references to structural headings, keeping inserts small.
        last=0;index=0
        for a in h:
            if not isinstance(a,dict):continue
            name=a.get('namedStyleType','') or ''
            if not (name.startswith('HEADING') or name in ('TITLE','SUBTITLE')):continue
            offset=a.get('offset')
            if not isinstance(offset,int) or offset<last:continue
            while last<offset and index<len(text):
                last+=2 if ord(text[index])>65535 else 1
                index+=1
            if last!=offset:continue
            n=text.find('\n',index)
            yield ('段落'+str(a.get('number','')),name,index,(len(text) if n<0 else n)-index,None,None)
        return
    if '\n\f\n' in text:
        for i,part in enumerate(text.split('\n\f\n')):
            yield ('区切り'+str(i+1),obj.get('method'),pos,len(part),None,None)
            pos+=len(part)+3


def set_queue(db,run,key,state,reason='',attempted=True):
    time=stamp() if attempted else None
    db.execute('''INSERT INTO content_queue(file_key,last_run,state,detail,last_attempt,attempts)
      VALUES(?,?,?,?,?,?) ON CONFLICT(file_key) DO UPDATE SET
      last_run=excluded.last_run,state=excluded.state,detail=excluded.detail,
      last_attempt=coalesce(excluded.last_attempt,content_queue.last_attempt),
      attempts=attempts+excluded.attempts''',(key,run,state,reason or '',time,int(attempted)))


def ingest(db,run,payload,*,trusted_map=False):
    """Add one extraction to an immutable history and conditionally update its active pointer."""
    obj=dict(payload)
    if type(obj.get('key')) is int and trusted_map:
        match=db.execute('SELECT * FROM files WHERE file_key=?',(obj['key'],)).fetchone()
    else:
        match=db.execute('SELECT * FROM files WHERE drive_file_id=?',(obj.get('drive_file_id'),)).fetchone()
    if not match:raise ValueError('Unknown file. Import metadata first.')
    key=match['file_key']
    for supplied in [obj.get('drive_file_id'),(obj.get('metadata')or{}).get('id') if obj.get('input')=='Drive' else None,
                     (obj.get('raw') or {}).get('documentId') if obj.get('method')=='google-docs' else None]:
        if supplied and supplied!=match['drive_file_id']:
            raise ValueError('Drive ID mismatch')
    if 'key' in obj and obj['key']!=key:raise ValueError('Internal key mismatch')
    obj['key']=key
    # Fetching credentials and session URLs must not be written to the data store.
    for field in ('download_url','access_token','refresh_token','file_uri','accessToken','Authorization'):
        if obj.get(field):raise ValueError('Remove temporary credentials from acquisition envelope')
    method=str(obj.get('method') or '')
    if not method:raise ValueError('Extraction method required')
    source_time=obj.get('modified') or None
    same=iso_match(source_time,match['modified_utc'])
    if same:source_time=match['modified_utc']
    state=str(obj['status'])
    if state not in STATES:raise ValueError('Invalid extraction state')
    body=obj.pop('text','') or ''
    source=obj.pop('source_text','') or ''
    if not isinstance(body,str) or not isinstance(source,str):
        raise ValueError('Body and source must be strings')
    try:
        body.encode('utf-8');source.encode('utf-8')
    except UnicodeEncodeError:
        obj['original_unicode_escapes']={'body':body,'source':source}
        body=body.encode('utf-8','replace').decode()
        source=source.encode('utf-8','replace').decode()
        state='partial'
    if source_time and not same:state='changed'
    elif state=='ok' and not body.strip():state='empty'
    if not trusted_map and not source_time and state in ('ok','partial'):
        raise ValueError('Modified time required for an external import')
    details=dumps(obj)
    text_hash=hexdigest(body)
    h=hashlib.sha256()
    for txt in (text_hash,hexdigest(source),details):
        h.update(txt.encode('utf-8'))
    fingerprint=h.hexdigest()
    old=db.execute('SELECT record_id,extraction_state FROM content_records WHERE file_key=? AND payload_sha256=?',
                   (key,fingerprint)).fetchone()
    if old:
        # A newer version may have arrived before its metadata. Revalidate without destroying
        # the original held record or activating an explicitly inconsistent payload.
        if old[1]=='changed' and same and state in ('ok','partial','structure','empty'):
            if 'revalidated_from' in payload:raise ValueError('Inconsistent version history')
            return ingest(db,run,dict(payload,revalidated_from=old[0]),trusted_map=trusted_map)
        return old[0],'same'
    quality=obj.get('ocr_confidence')
    if quality is None and method in ('google-slide','ppt','word','excel','google-sheet'):
        from office.office_locations import ocr_score
        quality=ocr_score(obj)
    if not isinstance(quality,(int,float)):quality=None
    total=obj.get('pages')
    if not isinstance(total,int):total=None
    now=obj.get('collected_at') or stamp()
    prev=current_row(db,key)
    with transaction(db):
        record=db.execute('''INSERT INTO content_records(
          run_id,file_key,source_modified,collected_at,sha256,extractor,extraction_state,scope,error,
          page_total,ocr_score,chars,source_chars,meta_chars,text_sha256,payload_sha256,origin)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
          (run,key,source_time,now,obj.get('sha256') or None,method,state,obj.get('scope') or '',
           obj.get('error') or '',total,quality,len(body),len(source),len(details),text_hash,fingerprint,
           obj.get('input') or obj.get('group') or 'connector')).lastrowid
        for typ,stream in (('body',body),('source',source),('details',details)):
            store_blocks(db,record,typ,stream)
        db.executemany('INSERT INTO content_locations VALUES(?,?,?,?,?,?,?,?)',
                       ((record,i,*loc)for i,loc in enumerate(locations(obj,body),1)))
        keep=(state in ('error','denied','missing','unsupported','changed') or
            (prev and prev['chars']>0 and (not body.strip() or
              (prev['source_modified']==source_time and prev['extraction_state']=='ok'
                and state!='ok' and len(body)<prev['chars']))))
        if not keep or prev is None and state!='changed':
            db.execute('INSERT OR REPLACE INTO content_sources VALUES(?,?)',(key,record))
        else:
            db.execute('INSERT INTO content_checks VALUES(?,?,?,?)',
                        (record,'activation','held','版の相違または現行の取得結果を保護'))
        set_queue(db,run,key,state,obj.get('error') or '')
        if not source_time:
            db.execute('INSERT INTO content_checks VALUES(?,?,?,?)',
                      (record,'timestamp','unknown','取得時の更新日時を照合できず'))
    return record,('held' if keep and (prev or state=='changed') else 'added')


def validate_record(db,row):
    data=hashlib.sha256()
    for field,n in [('body',row['chars']),('source',row['source_chars']),('details',row['meta_chars'])]:
        length=0
        h=hashlib.sha256()
        for idx,pos,chars,chunk in db.execute('''SELECT part_no,offset_chars,characters,body FROM content_parts
            JOIN body_blocks USING(block_id) WHERE record_id=? AND stream=? ORDER BY part_no''',
            (row['record_id'],field)):
            if pos!=length or len(chunk)!=chars:raise ValueError('Non-contiguous body blocks')
            length+=chars
            if field=='details':data.update(chunk.encode())
            else:h.update(chunk.encode())
        if length!=n:raise ValueError('Unexpected stream length')
        if field!='details':
            if field=='body' and h.hexdigest()!=row['text_sha256']:raise ValueError('Text mismatch')
            data.update(h.hexdigest().encode())
    if data.hexdigest()!=row['payload_sha256']:raise ValueError('Payload mismatch')
    return True
