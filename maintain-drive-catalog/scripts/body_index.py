"""Portable Unicode substring index. A hit is always verified against actual local text.

Each immutable body part has a unit ID. Every adjacent character pair has a posting list.
ASCII trigrams make large numeric tables cheaper to search. Normalized candidate hits are
rechecked, including the overlap at a block boundary. No extension or external service.
"""
from __future__ import annotations

from array import array
from collections import defaultdict
from contextlib import closing
import argparse
import os
import sqlite3
import sys
import time
import unicodedata
import zlib

OVERLAP=192
MAX_WORD=80
SCHEMA="""
CREATE TABLE IF NOT EXISTS text_units(
 unit INTEGER PRIMARY KEY, record_id INTEGER NOT NULL, part_no INTEGER NOT NULL, block_id INTEGER NOT NULL,
 start_char INTEGER NOT NULL, prev_block INTEGER, UNIQUE(record_id,part_no)
);
CREATE TABLE IF NOT EXISTS text_grams(
 gram INTEGER NOT NULL, batch INTEGER NOT NULL, data BLOB NOT NULL,
 PRIMARY KEY(gram,batch)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS text_indexed(
 record_id INTEGER PRIMARY KEY, text_hash TEXT NOT NULL, units INTEGER NOT NULL, characters INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS text_index_info(
 name TEXT PRIMARY KEY,value TEXT NOT NULL
);
INSERT OR IGNORE INTO text_index_info VALUES('schema','2');
"""
ASCII=1<<42


def fold(s):
    return unicodedata.normalize('NFKC',s).casefold()


def grams(t):
    """Match code points, including Japanese, non-BMP characters and combining marks."""
    result=set()
    if len(t)<2:return result
    a=-1;b=ord(t[0])
    for i in range(1,len(t)):
        c=ord(t[i])
        if b>32 and c>32:
            result.add((b<<21)|c)
            if 32<a<128 and b<128 and c<128:result.add(ASCII|(a<<14)|(b<<7)|c)
        a,b=b,c
    return result


def pack(v):
    if sys.byteorder!='little':v.byteswap()
    raw=v.tobytes()
    return b'Z'+zlib.compress(raw,2) if len(raw)>=120 else b'B'+raw


def unpack(v):
    out=array('I')
    if v[:1] not in (b'B',b'Z'):raise ValueError('Unexpected index data')
    out.frombytes(zlib.decompress(v[1:]) if v[:1]==b'Z' else v[1:])
    if sys.byteorder!='little':out.byteswap()
    return out


def exists(d):
    return d.execute("SELECT 1 FROM sqlite_master WHERE name='text_indexed' AND type='table'").fetchone() is not None


def build(src,dest=None,*,generator=grams,step=16000,progress=None):
    """Append missing versions. A failed segment rolls back. Previous versions can remain indexed."""
    target=dest if dest is not None else src
    target.executescript(SCHEMA)
    if target.execute("SELECT value FROM text_index_info WHERE name='schema'").fetchone()[0]!='2':
        raise ValueError('Unsupported index version')
    done=dict(target.execute('SELECT record_id,text_hash FROM text_indexed'))
    todo=[]
    for rid,h,chars in src.execute('''SELECT record_id,text_sha256,chars FROM content_records
                                JOIN content_sources USING(file_key,record_id) WHERE chars>0 ORDER BY record_id'''):
        if rid in done:
            if done[rid]!=h:raise ValueError('Index belongs to another catalog')
        else:todo.append((rid,h,chars))
    postings=defaultdict(lambda:array('I'))
    unit_rows=[];records=[]
    unit=target.execute('SELECT coalesce(max(unit),0) FROM text_units').fetchone()[0]
    batch=target.execute('SELECT coalesce(max(batch),0) FROM text_grams').fetchone()[0]
    start=time.monotonic();size=0;count=0;items=0
    def commit():
        nonlocal batch,items
        if not unit_rows:return
        batch+=1
        with target:
            target.executemany('INSERT INTO text_units VALUES(?,?,?,?,?,?)',unit_rows)
            target.executemany('INSERT INTO text_grams VALUES(?,?,?)',((g,batch,pack(postings[g])) for g in sorted(postings)))
            target.executemany('INSERT INTO text_indexed VALUES(?,?,?,?)',records)
            target.execute("INSERT OR REPLACE INTO text_index_info VALUES('unicode',?)",(unicodedata.unidata_version,))
        if progress:progress(dict(seconds=round(time.monotonic()-start,1),completed=count,total=len(todo),
                                   units=unit,chars=size,postings=items,distinct=len(postings)))
        unit_rows.clear();records.clear();postings.clear();items=0
    for rid,h,chars in todo:
        off=0;prev=None;lead='';n=0
        # Only copy a small page while holding a read lock. A simultaneous collector may append history.
        for no,bid,pos in src.execute("""SELECT part_no,block_id,offset_chars FROM content_parts
                     WHERE record_id=? AND stream='body' ORDER BY part_no""",(rid,)).fetchall():
            raw=src.execute('SELECT body FROM body_blocks WHERE block_id=?',(bid,)).fetchone()[0]
            if no!=n or pos!=off:raise ValueError('Body segment out of sequence')
            unit+=1
            unit_rows.append((unit,rid,no,bid,pos,prev))
            keys=generator(fold(lead+raw))
            items+=len(keys)
            for g in keys:postings[g].append(unit)
            prev=bid;lead=raw[-OVERLAP:]
            n+=1;off+=len(raw);size+=len(raw)
        if off!=chars:raise ValueError('Body length mismatch')
        records.append((rid,h,n,chars))
        count+=1
        if len(unit_rows)>=step or items>32_000_000 or len(postings)>1_000_000:commit()
    commit()
    return dict(new_records=count,units=unit,added_characters=size)


def query_words(value):
    if not isinstance(value,str) or len(value)>600 or '\x00' in value:raise ValueError('本文検索の入力を確認してください。')
    words=tuple(dict.fromkeys(fold(value).split()))
    if len(words)>6 or any(len(x)<2 or len(x)>MAX_WORD or any(ord(c)<33 for c in x) for x in words):
        raise ValueError('本文検索は1語2～80文字、スペースで区切って6語までです。')
    return words


def unit_ids(d,word):
    """Find candidates by intersecting the shortest postings first."""
    keys=list(grams(word))
    if not keys:return []
    lengths=dict(d.execute('SELECT gram,sum(length(data)) FROM text_grams WHERE gram IN ('+
                           ','.join('?' for _ in keys)+') GROUP BY gram',keys))
    if len(lengths)!=len(keys):return []
    ids=None
    for key in sorted(lengths,key=lengths.get)[:18]:
        current=set()
        for (b,) in d.execute('SELECT data FROM text_grams WHERE gram=?',(key,)):
            current.update(unpack(b))
        if ids is None:ids=current
        else:ids.intersection_update(current)
        if len(ids)<2:break
    return sorted(ids or [])


def candidates(d,word,has):
    if has:
        picks=unit_ids(d,word)
        for i in range(0,len(picks),700):
            ids=picks[i:i+700]
            yield from d.execute('''SELECT s.file_key,u.record_id,u.block_id,u.start_char,u.prev_block
              FROM text_units u JOIN content_sources s ON s.record_id=u.record_id
              WHERE u.unit IN ('''+','.join('?' for _ in ids)+') ORDER BY u.unit',ids)
    # Full coverage even when an incremental import is newer than the index.
    sql="""SELECT s.file_key,p.record_id,p.block_id,p.offset_chars,
        (SELECT old.block_id FROM content_parts old WHERE old.record_id=p.record_id
           AND old.stream='body' AND old.part_no=p.part_no-1)
      FROM content_sources s JOIN content_parts p USING(record_id)
      WHERE p.stream='body'"""
    if has:sql+=" AND NOT EXISTS(SELECT 1 FROM text_indexed x WHERE x.record_id=s.record_id)"
    yield from d.execute(sql+' ORDER BY p.record_id,p.part_no')


def original_position(raw,normalized,where):
    if where==0 or raw==normalized:return where
    # Find the boundary before the normalization expansion that contains this hit.
    lo,hi=0,len(raw)
    while lo<hi:
        m=(lo+hi+1)//2
        if len(fold(raw[:m]))<=where:lo=m
        else:hi=m-1
    return lo


def find(d,words):
    """Return first match offsets in the source, never unverified substring candidates."""
    if not words:return {}
    hits=None
    has=exists(d)
    for word in words:
        matched={}
        for k,rec,b,off,prev in candidates(d,word,has):
            if k in matched or (hits is not None and k not in hits):continue
            raw=d.execute('SELECT body FROM body_blocks WHERE block_id=?',(b,)).fetchone()[0]
            if prev is not None:
                prefix=d.execute('SELECT body FROM body_blocks WHERE block_id=?',(prev,)).fetchone()[0][-OVERLAP:]
                raw=prefix+raw;off-=len(prefix)
            normalized=fold(raw)
            n=normalized.find(word)
            if n<0:continue
            if hits is not None:matched[k]=hits[k];continue
            pos=original_position(raw,normalized,n)
            start=max(0,off+pos)
            snippet=' '.join(raw[max(0,pos-38):pos+len(word)+75].split())
            matched[k]={'start':start,'snippet':snippet,'record':rec}
        hits=matched
        if not hits:break
    return hits or {}


def verify(d):
    if not exists(d):return {'indexed':0}
    bad=d.execute('''SELECT 1 FROM text_indexed x LEFT JOIN content_records r USING(record_id)
       WHERE r.record_id IS NULL OR x.text_hash<>r.text_sha256 OR x.characters<>r.chars OR x.units<>(SELECT count(*) FROM text_units u WHERE u.record_id=x.record_id) LIMIT 1''').fetchone()
    if bad:raise ValueError('Invalid search index record')
    if d.execute("""SELECT 1 FROM text_units u LEFT JOIN content_parts p
          ON p.record_id=u.record_id AND p.stream='body' AND p.part_no=u.part_no
          WHERE u.block_id IS NOT p.block_id OR u.start_char IS NOT p.offset_chars LIMIT 1""").fetchone():
        raise ValueError('Invalid search index position')
    return dict(indexed=d.execute('SELECT count(*) FROM text_indexed').fetchone()[0],
        pending=d.execute('''SELECT count(*) FROM content_records r JOIN content_sources USING(file_key,record_id)
              WHERE chars>0 AND NOT EXISTS(SELECT 1 FROM text_indexed x WHERE x.record_id=r.record_id)''').fetchone()[0])


if __name__=='__main__':
    import body_store
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True)
    p.add_argument('--verify-only',action='store_true')
    args=p.parse_args()
    with closing(body_store.connect(args.db,args.verify_only)) as con:
        if not args.verify_only:print(build(con,progress=lambda s:print(s,flush=True)))
        print(verify(con))
