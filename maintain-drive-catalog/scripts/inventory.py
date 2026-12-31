"""DriveCatalog inventory importer. No network, upload, deletion or remote modification."""
from __future__ import annotations
from collections import Counter, defaultdict, deque
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib
import json
import os
import re
import sqlite3
from body_store import ROOT, connect, dumps, hexdigest, stamp, start_run, transaction, iso_match, set_queue
import classify_format
import local_fields as fields
import suggestions

VOCAB = ROOT.parent/'assets'/'vocabulary.json'
FOLDER='application/vnd.google-apps.folder'
SHORTCUT='application/vnd.google-apps.shortcut'
JST=timezone(timedelta(hours=9))
ID_RE=re.compile(r'^[a-zA-Z0-9_-]{1,250}$')
HEX_RE=re.compile(r'^[0-9a-f]+$')
SECRETS={'authorization','access_token','refresh_token','accesstoken','download_url','downloadurl',
         'page_token','nextpagetoken','file_uri','b64_string','bearer','cookie','set-cookie',
         'client_secret','id_token','private_key','refreshtoken'}
SENSITIVE=re.compile(r"(?:\.pem$|passwords?\.|passw(or)?d\.|(^|\b)credentials?\.|\.private[-_]?key|auth[_-]?token\.|\.env(?:\.|$)|secret[-_]?key|id_(?:ed25519|rsa)|cookies\.|client_secret|ログインパスワード|パスワード一覧)",re.I)


def guard_envelope(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if k.casefold() in SECRETS:
                raise ValueError('Remove credentials or raw file channels from the provider envelope')
            guard_envelope(v)
    elif isinstance(x,list):
        for v in x:guard_envelope(v)


def create(dest):
    """Create the same empty, versioned catalog on any Python 3.10+ computer."""
    dest=Path(dest).resolve()
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with dest.open('xb'):pass
    try:
        with closing(connect(dest)) as d:
            d.executescript((ROOT/'empty.sql').read_text(encoding='utf8'))
            vocabulary=json.loads(VOCAB.read_text(encoding='utf8'))
            with d:
                for name in ('axes','options','roles','kinds','aliases'):
                    values=vocabulary[name]
                    marks=','.join('?' for _ in values[0])
                    d.executemany(f'INSERT INTO {name} VALUES ({marks})',values)
                d.executemany('INSERT INTO settings VALUES(?,?)',
                              [('schema','3'),('snapshot','一覧未取得'),('total','0'),
                               ('scope','マイドライブ'),('source','Google Drive'),('imported_samples','0')])
            for name in ('body.sql','refresh.sql'):
                d.executescript((ROOT/name).read_text(encoding='utf8'))
            if d.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Schema error')
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


def suffix(name):
    s=name.rpartition('.')[2].lower().strip() if '.' in name else ''
    return s if re.fullmatch(r'[a-z0-9_+-]{1,24}',s) else ''


def timestamp(s):
    if not isinstance(s,str):raise ValueError('Require an ISO 8601 timestamp')
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError('Require a UTC offset')
    return t.astimezone(timezone.utc)


def identifier(s):
    if not isinstance(s,str) or not ID_RE.fullmatch(s):raise ValueError('Invalid object ID')
    return s


def safe_string(s):
    if not isinstance(s,str) or not s or '\x00' in s:raise ValueError('Invalid string field')
    s.encode('utf8')
    return s


def object_type(m):
    return 'folder' if m==FOLDER else ('shortcut' if m==SHORTCUT else 'file')


def _clean_hex(value,expected_len,label):
    if value is None or value=='':
        return None
    if not isinstance(value,str):
        raise ValueError(f'Invalid {label}')
    cleaned=value.lower()
    if len(cleaned)!=expected_len or not HEX_RE.fullmatch(cleaned):
        raise ValueError(f'Invalid {label}')
    return cleaned


def normalize(row):
    """Accept the Drive API's fields or connector equivalents. Keep the envelope as supplied."""
    i=identifier(row.get('id') or row.get('drive_file_id'))
    mime=safe_string(row.get('mimeType') or row.get('mime_type'))
    kind=object_type(mime)
    name=safe_string(row.get('name') or row.get('title'))
    parents=row.get('parents',row.get('parent_ids',[]))
    if not parents and row.get('parent_id'):parents=[row['parent_id']]
    if not isinstance(parents,list) or len(parents)>1:raise ValueError('Parent ambiguity')
    parent=identifier(parents[0]) if parents else None
    if i==parent:raise ValueError('Self parent')
    mt=row.get('modifiedTime') or row.get('modified_time') or row.get('modified_utc')
    ct=row.get('createdTime') or row.get('created_time') or row.get('created_utc')
    if kind=='file' or mt:timestamp(mt)
    if ct:timestamp(ct)
    size=row.get('size',row.get('file_size_bytes',row.get('size_bytes')))
    if size is not None:
        if isinstance(size,bool) or not str(size).isascii() or not str(size).isdecimal() or int(size)>=2**63:
            raise ValueError('Invalid file size')
        size=int(size)
    shared=row.get('shared')
    if shared is not None and shared not in (1,0):raise ValueError('Invalid shared flag')
    if row.get('trashed') or row.get('driveId') or row.get('drive_id'):
        raise ValueError('Manifest contains trash or a different drive')
    md5=_clean_hex(row.get('md5Checksum'),32,'md5Checksum')
    sha1=_clean_hex(row.get('sha1Checksum'),40,'sha1Checksum')
    sha256=_clean_hex(row.get('sha256Checksum'),64,'sha256Checksum')
    has_description_key='description' in row
    raw_desc=row.get('description')
    if raw_desc is None:
        description=None
    else:
        if not isinstance(raw_desc,str) or '\x00' in raw_desc:
            raise ValueError('Invalid description')
        raw_desc.encode('utf8')
        stripped_desc=raw_desc.strip()
        description=stripped_desc if stripped_desc else None
    digest=(
        f'sha256Checksum:{sha256}' if sha256 else
        f'sha1Checksum:{sha1}' if sha1 else
        f'md5Checksum:{md5}' if md5 else None
    )
    return dict(id=i,kind=kind,parent=parent,mime=mime,name=name,mt=mt,ct=ct,size=size,shared=shared,
                digest=digest,md5=md5,sha1=sha1,sha256=sha256,
                description=description,has_description_key=has_description_key,
                version=row.get('version'),head=row.get('headRevisionId'),raw=row)


def read_manifest(path):
    """Check a connector-neutral UTF-8 JSONL manifest. Never infer completeness by counting rows."""
    objects={};h=hashlib.sha256();proof=None
    with Path(path).open('rb') as f:
        for n,line in enumerate(f,1):
            if proof is not None:raise ValueError('Unexpected data after proof')
            row=json.loads(line.decode('utf-8-sig' if n==1 else 'utf-8'))
            if not isinstance(row,dict):raise ValueError('Object required')
            guard_envelope(row)
            if row.get('record')=='end':
                proof=row
                if row.get('sha256')!=h.hexdigest() or row.get('count')!=len(objects):
                    raise ValueError('Incomplete manifest or different bytes')
                continue
            h.update(line)
            v=normalize(row)
            if v['id'] in objects:raise ValueError('Duplicate ID in manifest')
            objects[v['id']]=v
    if not objects:raise ValueError('No inventory objects')
    if proof:
        timestamp(proof['observed_at'])
        identifier(proof['root_id'])
    return objects,h.hexdigest(),proof


def write_manifest(outfile,rows,root_id,complete=False,observed_at=None,**evidence):
    """Seal the exact bytes of a completed export. 'complete' is an explicit collector assertion."""
    i=0;h=hashlib.sha256()
    identifier(root_id)
    with Path(outfile).open('xb') as f:
        for row in rows:
            guard_envelope(row)
            normalize(row)
            b=(dumps(row)+'\n').encode()
            h.update(b);f.write(b);i+=1
        proof=dict(evidence,record='end',count=i,root_id=root_id,sha256=h.hexdigest(),
                   observed_at=observed_at or stamp(),complete=bool(complete))
        guard_envelope(proof)
        f.write((dumps(proof)+'\n').encode())
    return proof


def add_event(d,run,i,kind,when,payload):
    raw=dumps(payload)
    fingerprint=hexdigest(raw)
    r=d.execute('''INSERT OR IGNORE INTO drive_events(run_id,drive_id,entity,observed_at,payload,fingerprint)
        VALUES(?,?,?,?,?,?)''',(run,i,kind,when,raw,fingerprint))
    if r.rowcount:return r.lastrowid
    return d.execute('SELECT event_id FROM drive_events WHERE run_id=? AND drive_id=? AND entity=? AND fingerprint=?',
                     (run,i,kind,fingerprint)).fetchone()[0]


def update_current(d,key,row,tokens,data,status):
    """Rebuild the local search fields. No versioned manual data is overwritten."""
    fields._validate(data,tokens)
    txt=fields.build_text(fields.static_text(row),data,tokens)
    r=d.execute('''UPDATE current SET status=?,topic=?,search_text=?
                   WHERE file_key=? AND revision=0 AND data IS NULL''',(status,data['topic'],txt,key))
    if not r.rowcount:return False
    for table in ('active_kinds','active_roles','active_tags'):
        d.execute('DELETE FROM '+table+' WHERE file_key=?',(key,))
    d.executemany('INSERT INTO active_kinds VALUES (?,?,?)',((key,k['id'],k['position']) for k in data['kinds']))
    d.executemany('INSERT INTO active_roles VALUES (?,?)',((key,r) for r in data['roles']))
    d.executemany('INSERT INTO active_tags VALUES (?,?,?,?,?)',((key,t['axis'],t['opt'] or None,t['value'] or None,t['position']) for t in data['tags']))
    return True


def refresh_search(d,key,tokens):
    row=d.execute('''SELECT f.*,coalesce(c.data,b.data) as saved FROM files f JOIN current c USING(file_key)
                   LEFT JOIN new_baselines b USING(file_key) WHERE file_key=?''',(key,)).fetchone()
    data=json.loads(row['saved']) if row['saved'] is not None else fields.original(d,row)
    d.execute('UPDATE current SET search_text=? WHERE file_key=?',(fields.build_text(fields.static_text(row),data,tokens),key))


def stale(d,key,tokens,reason):
    """Retain every historical stream, detach stale text and keep prior decisions for review."""
    d.execute('DELETE FROM content_sources WHERE file_key=?',(key,))
    d.execute('DELETE FROM classification_latest WHERE file_key=?',(key,))
    d.execute('DELETE FROM new_baselines WHERE file_key=?',(key,))
    row=d.execute('SELECT * FROM files WHERE file_key=?',(key,)).fetchone()
    update_current(d,key,row,tokens,fields.original(d,row),'要再確認')
    refresh_search(d,key,tokens)


def plan_row(name,code,size):
    if SENSITIVE.search(name):return 'restricted','認証情報の候補。開かずに取扱確認'
    if size==0 and code not in ('doc','slide','sheet','otherg'):return 'zero','0バイト'
    if code in ('app','model','video','audio'):return 'metadata','メタデータのみ。本文は対象外'
    return 'pending','未取得'


def baseline(d,key,tokens):
    row=d.execute('SELECT * FROM files WHERE file_key=?',(key,)).fetchone()
    candidate=suggestions.suggest(row['title'],row['path'],row['format_code'],row['mime_type'],row['size_bytes'])
    if candidate:
        k,reason=candidate
        role=d.execute('SELECT default_role FROM kinds WHERE kind=?',(k,)).fetchone()
        if role:
            d.execute("INSERT INTO file_kinds VALUES(?,?,'',1,'自動候補')",(key,k))
            d.execute("INSERT INTO file_roles VALUES(?,?,'','種別の既定値','自動候補')",(key,role[0]))
            d.execute("UPDATE files SET initial_status='自動候補',summary=? WHERE file_key=?",('名前・パス・形式からの推定。'+reason,key))
    row=d.execute('SELECT * FROM files WHERE file_key=?',(key,)).fetchone()
    d.execute("INSERT INTO current(file_key,status,topic,search_text) VALUES (?,?,?,'')",(key,row['initial_status'],row['topic']))
    update_current(d,key,row,tokens,fields.original(d,row),row['initial_status'])


def _folder_plan(d,objects,root,full):
    previous={r['folder_id']:dict(r) for r in d.execute('SELECT * FROM folders')}
    tree={i:(r['parent_id'],r['title']) for i,r in previous.items()}
    for i,v in objects.items():
        if v['kind']!='folder':continue
        if i==root:
            if v['parent'] is not None:raise ValueError('Root cannot have parent')
            tree[i]=(None,previous.get(i,{}).get('title','マイドライブ'))
        else:
            if not v['parent']:raise ValueError('Missing folder parent')
            tree[i]=(v['parent'],v['name'])
    if root not in tree:raise ValueError('Missing root row')
    by_parent=defaultdict(list)
    for i,(p,_) in tree.items():
        if i!=root:by_parent[p].append(i)
    paths={};nodes=deque([(root,tree[root][1],0)])
    while nodes:
        i,path,depth=nodes.popleft()
        if i in paths:raise ValueError('Folder cycle')
        paths[i]=(path,depth)
        nodes.extend((k,path+' / '+tree[k][1],depth+1) for k in by_parent[i])
    if set(paths)!=set(tree):raise ValueError('Missing parent or folder cycle')
    for i,v in objects.items():
        if i==root:
            if v['kind']!='folder':raise ValueError('Unexpected root type')
            continue
        if v['parent'] not in paths or (full and v['parent'] not in objects):
            raise ValueError('Unresolved folder reference')
    return previous,paths


def apply_inventory(d,run,path,*,full=False,preview=True):
    """One atomic inventory sweep. Destructive actions are never inferred from omissions."""
    objects,digest,proof=read_manifest(path)
    if full and (not proof or proof.get('complete') is not True or proof.get('incompleteSearch')
                 or proof.get('errors') or proof.get('pending_pages')):
        raise ValueError('A verified complete inventory and all pages are required')
    facts=Counter()
    vocab=json.loads(VOCAB.read_text(encoding='utf-8'))['formats']
    tokens=fields.load_tokens(d)
    when=proof['observed_at'] if proof else stamp()
    d.execute('BEGIN IMMEDIATE')
    try:
        roots=[r[0] for r in d.execute('SELECT folder_id FROM folders WHERE parent_id IS NULL')]
        proposed=[i for i,r in objects.items() if r['kind']=='folder' and not r['parent']]
        if len(roots)>1 or len(proposed)>1 or not (roots or proposed):raise ValueError('Require a single root folder')
        root=(roots or proposed)[0]
        if (proposed and proposed!=[root]) or (proof and proof['root_id']!=root):
            raise ValueError('Root/authorized account mismatch')
        if full and root not in objects:raise ValueError('Complete inventory must include its root')
        if d.execute('SELECT 1 FROM run_manifests WHERE run_id=? AND sha256=?',(run,digest)).fetchone():
            return dict(already_applied=1)
        last=d.execute("SELECT value FROM settings WHERE name='inventory_utc'").fetchone()
        if last and timestamp(when)<timestamp(last[0]):raise ValueError('Older inventory. Keep historical files separately.')
        old,paths=_folder_plan(d,objects,root,full)
        existing={v[0]:v[1] for v in d.execute('SELECT drive_file_id,file_key FROM files')}
        links={v[0] for v in d.execute('SELECT drive_file_id FROM shortcuts')}
        counts=Counter(v['parent'] for v in objects.values())
        start_run(d,run,'Drive metadata and body enrichment')
        d.execute('''CREATE TABLE IF NOT EXISTS inventory_hashes(
         file_key INTEGER PRIMARY KEY REFERENCES files(file_key),
         md5 TEXT CHECK(md5 IS NULL OR length(md5)=32),
         sha1 TEXT CHECK(sha1 IS NULL OR length(sha1)=40),
         sha256 TEXT CHECK(sha256 IS NULL OR length(sha256)=64),
         source_modified TEXT,
         observed_utc TEXT NOT NULL
        )''')
        d.execute('CREATE INDEX IF NOT EXISTS idx_inventory_hashes_sha256 ON inventory_hashes(sha256) WHERE sha256 IS NOT NULL')
        d.execute('CREATE INDEX IF NOT EXISTS idx_inventory_hashes_md5 ON inventory_hashes(md5) WHERE md5 IS NOT NULL')
        d.execute('''CREATE TABLE IF NOT EXISTS inventory_descriptions(
         entity_type TEXT NOT NULL CHECK(entity_type IN ('file','folder')),
         drive_id TEXT NOT NULL,
         file_key INTEGER REFERENCES files(file_key),
         folder_id TEXT REFERENCES folders(folder_id),
         description TEXT NOT NULL,
         source_modified TEXT,
         observed_utc TEXT NOT NULL,
         PRIMARY KEY(entity_type, drive_id),
         CHECK((entity_type='file' AND file_key IS NOT NULL AND folder_id IS NULL)
            OR (entity_type='folder' AND folder_id IS NOT NULL AND file_key IS NULL))
        )''')
        d.execute('CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_file_key ON inventory_descriptions(file_key) WHERE file_key IS NOT NULL')
        d.execute('CREATE INDEX IF NOT EXISTS idx_inventory_descriptions_folder_id ON inventory_descriptions(folder_id) WHERE folder_id IS NOT NULL')
        # A complete scan must be asserted by the collector. Raw observations are immutable.
        events={}
        for i,v in objects.items():
            kind='file' if i in existing else 'shortcut' if i in links else 'folder' if i in old else None
            if kind and kind!=v['kind']:raise ValueError('Existing Drive ID changed object type')
            events[i]=add_event(d,run,i,v['kind'],when,v['raw'])
            facts[v['kind']+'s']+=1
        changed_paths=set()
        for i,(folderpath,depth) in paths.items():
            p=old.get(i);v=objects.get(i)
            if not v:
                if p['path']!=folderpath:
                    d.execute('UPDATE folders SET path=?,depth=? WHERE folder_id=?',(folderpath,depth,i))
                    changed_paths.add(i)
                continue
            if p and p['path']!=folderpath:changed_paths.add(i)
            d.execute('''INSERT INTO folders(folder_id,parent_id,title,path,shared,depth,modified_utc,created_utc,pages,indexed_children)
              VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(folder_id) DO UPDATE SET
              parent_id=excluded.parent_id,title=excluded.title,path=excluded.path,
              shared=coalesce(excluded.shared,folders.shared),depth=excluded.depth,
              modified_utc=coalesce(excluded.modified_utc,folders.modified_utc),
              created_utc=coalesce(excluded.created_utc,folders.created_utc),pages=excluded.pages,
              indexed_children=excluded.indexed_children''',
              (i,v['parent'],v['name'] if i!=root else folderpath,folderpath,v['shared'],depth,v['mt'],v['ct'],
               int(v['raw'].get('pages_scanned',p['pages'] if p else 0)),counts[i] if full else (p['indexed_children'] if p else 0)))
            folder_changed=bool(p and v['mt'] and p['modified_utc'] and not iso_match(v['mt'],p['modified_utc']))
            folder_mt=p['modified_utc'] if (p and v['mt'] and p['modified_utc'] and iso_match(v['mt'],p['modified_utc'])) else (v['mt'] or (p['modified_utc'] if p else None))
            if v['description'] is not None:
                d.execute('''INSERT OR REPLACE INTO inventory_descriptions(
                          entity_type,drive_id,file_key,folder_id,description,source_modified,observed_utc)
                          VALUES('folder',?,NULL,?,?,?,?)''',(i,i,v['description'],folder_mt,when))
            elif v['has_description_key'] or folder_changed:
                d.execute("DELETE FROM inventory_descriptions WHERE entity_type='folder' AND drive_id=?",(i,))
        for i,v in objects.items():
            if v['kind']=='folder':continue
            name,mt,ct,shared,par,mime,size=(v[x] for x in ('name','mt','ct','shared','parent','mime','size'))
            if v['kind']=='shortcut':
                d.execute('''INSERT INTO shortcuts VALUES(?,?,?,?,?,?) ON CONFLICT(drive_file_id) DO UPDATE SET
                          parent_id=excluded.parent_id,title=excluded.title,modified_utc=excluded.modified_utc,
                          created_utc=coalesce(excluded.created_utc,shortcuts.created_utc),shared=coalesce(excluded.shared,shortcuts.shared)''',
                          (i,par,name,mt,ct,shared))
                continue
            where=paths[par][0]
            day=timestamp(mt).astimezone(JST).date().isoformat()
            ext=suffix(name);code=classify_format.fmt(ext,mime)
            typ=vocab[code]
            key=existing.get(i)
            if key is None:
                facts['new']+=1
                changed=False
                key=d.execute('''INSERT INTO files(drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,
                     day,shared,size_bytes,extension,format_code,format,initial_status,summary)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'未分類','メタデータ取得。本文未判定。')''',
                     (i,par,name,where,mime,mt,ct,day,shared,size,ext,code,typ)).lastrowid
                baseline(d,key,tokens)
                state,why=plan_row(name,code,size)
                set_queue(d,run,key,state,why,False)
                out_md5,out_sha1,out_sha256=v['md5'],v['sha1'],v['sha256']
            else:
                prev=d.execute('''SELECT f.*,v.content_hash,v.head_revision,v.last_version,
                               h.md5 AS prev_md5,h.sha1 AS prev_sha1,h.sha256 AS prev_sha256
                               FROM files f LEFT JOIN inventory_versions v USING(file_key)
                               LEFT JOIN inventory_hashes h USING(file_key) WHERE f.file_key=?''',(key,)).fetchone()
                if prev['modified_utc'] and timestamp(mt)<timestamp(prev['modified_utc']):
                    facts['older_held']+=1
                    d.execute("INSERT OR REPLACE INTO inventory_status VALUES(?,?,'review','古い版のメタデータを保留')",(key,run))
                    continue
                same=iso_match(mt,prev['modified_utc'])
                if same:mt=prev['modified_utc']
                if ct is None:ct=prev['created_utc']
                if shared is None:shared=prev['shared']
                if size is None and same:size=prev['size_bytes']
                diff_size=size is not None and prev['size_bytes'] is not None and size!=prev['size_bytes']
                prev_hashes={'sha256':prev['prev_sha256'],'sha1':prev['prev_sha1'],'md5':prev['prev_md5']}
                if prev['content_hash'] and ':' in prev['content_hash']:
                    alg_key,_,alg_val=prev['content_hash'].partition(':')
                    alg_name={'sha256Checksum':'sha256','sha1Checksum':'sha1','md5Checksum':'md5'}.get(alg_key)
                    if alg_name and not prev_hashes[alg_name]:prev_hashes[alg_name]=alg_val.lower()
                diff_hash=(
                    bool(v['digest'] and prev['content_hash'] and v['digest'].partition(':')[0]==prev['content_hash'].partition(':')[0] and v['digest']!=prev['content_hash'])
                    or any(bool(v[alg] and prev_hashes[alg] and v[alg]!=prev_hashes[alg]) for alg in ('sha256','sha1','md5'))
                )
                diff_head=bool(v['head'] and prev['head_revision'] and v['head']!=prev['head_revision'])
                changed=not same or mime!=prev['mime_type'] or diff_size or diff_hash or diff_head
                renamed=name!=prev['title'] or where!=prev['path'] or par!=prev['parent_id']
                # A version counter may change with permissions or a rename; it is not a content hash.
                if not changed and not renamed and prev['format_code'] in vocab:
                    code,typ=prev['format_code'],prev['format']
                values=(par,name,where,mime,mt,ct,day,shared,size,ext,code,typ)
                if values!=tuple(prev[x] for x in ('parent_id','title','path','mime_type','modified_utc','created_utc','day','shared','size_bytes','extension','format_code','format')):
                    d.execute('''UPDATE files SET parent_id=?,title=?,path=?,mime_type=?,modified_utc=?,created_utc=?,
                              day=?,shared=?,size_bytes=?,extension=?,format_code=?,format=? WHERE file_key=?''',(*values,key))
                if changed:
                    facts['changed']+=1
                    stale(d,key,tokens,'Drive更新')
                    state,why=plan_row(name,code,size)
                    if state=='pending':state,why='refresh','更新版の再取得待ち'
                    set_queue(d,run,key,state,why,False)
                    out_md5,out_sha1,out_sha256=v['md5'],v['sha1'],v['sha256']
                else:
                    if renamed:
                        facts['moved_or_renamed']+=1
                        refresh_search(d,key,tokens)
                    else:facts['unchanged']+=1
                    out_md5=v['md5'] or prev['prev_md5']
                    out_sha1=v['sha1'] or prev['prev_sha1']
                    out_sha256=v['sha256'] or prev['prev_sha256']
                    best_digest=(
                        f'sha256Checksum:{out_sha256}' if out_sha256 else
                        f'sha1Checksum:{out_sha1}' if out_sha1 else
                        f'md5Checksum:{out_md5}' if out_md5 else None
                    )
                    v['digest']=best_digest or v['digest'] or prev['content_hash']
                    v['head']=v['head'] or prev['head_revision']
                    v['version']=v['version'] or prev['last_version']
            d.execute('INSERT OR REPLACE INTO inventory_versions VALUES(?,?,?,?,?)',(key,events[i],v['digest'],v['version'],v['head']))
            if out_md5 or out_sha1 or out_sha256:
                d.execute('''INSERT OR REPLACE INTO inventory_hashes(file_key,md5,sha1,sha256,source_modified,observed_utc)
                          VALUES(?,?,?,?,?,?)''',(key,out_md5,out_sha1,out_sha256,mt,when))
            elif changed:
                d.execute('DELETE FROM inventory_hashes WHERE file_key=?',(key,))
            if v['description'] is not None:
                d.execute('''INSERT OR REPLACE INTO inventory_descriptions(
                          entity_type,drive_id,file_key,folder_id,description,source_modified,observed_utc)
                          VALUES('file',?,?,NULL,?,?,?)''',(i,key,v['description'],mt,when))
            elif v['has_description_key'] or changed:
                d.execute("DELETE FROM inventory_descriptions WHERE entity_type='file' AND drive_id=?",(i,))
            d.execute("INSERT OR REPLACE INTO inventory_status VALUES(?,?,'listed','')",(key,run))
        for i in changed_paths:
            for key,ident in d.execute('SELECT file_key,drive_file_id FROM files WHERE parent_id=? AND path<>?',(i,paths[i][0])):
                if ident in objects:continue
                d.execute('UPDATE files SET path=? WHERE file_key=?',(paths[i][0],key))
                refresh_search(d,key,tokens)
                facts['descendant_path']+=1
        if full:
            # Work from the actual ID set, never a run timestamp or a partial pagination result.
            missing=[(key,run) for i,key in existing.items() if i not in objects]
            facts['not_seen']=len(missing)
            d.executemany("INSERT OR REPLACE INTO inventory_status VALUES(?,?,'not_seen','一覧に見当たらず。移動や権限変更等を要確認')",missing)
            d.execute('UPDATE ingestion_runs SET complete_scan=1 WHERE run_id=?',(run,))
            d.execute("UPDATE settings SET value=? WHERE name='snapshot'",(timestamp(when).astimezone(JST).strftime('%Y-%m-%d %H:%M JST'),))
        d.execute("INSERT OR REPLACE INTO settings VALUES('inventory_utc',?)",(when,))
        d.execute("UPDATE settings SET value=(SELECT cast(count(*) as text) FROM files) WHERE name='total'")
        d.execute("INSERT INTO run_manifests VALUES(?,?,?,?,?,?,?)",(run,digest,when,int(full),root,dumps(facts),dumps(proof or {})))
        if d.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Foreign key failure')
        if not preview:d.commit()
        return dict(facts)
    finally:
        if d.in_transaction:d.rollback()
