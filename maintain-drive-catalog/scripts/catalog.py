#!/usr/bin/env python3
"""Cross-agent command line for a portable, local DriveCatalog. No network access."""
from __future__ import annotations
import argparse, collections, hashlib, json, os, pathlib, re, secrets, sqlite3, sys
from contextlib import closing
from pathlib import Path
import body_store as store
from body_store import connect, dumps, stamp, start_run, transaction
import inventory
import local_fields

def info(d):
    r=dict(d.execute('''SELECT count(*) files,count(distinct drive_file_id) ids,
          sum(shared IS 1) shared FROM files''').fetchone())
    r.update(dict(d.execute('''SELECT count(*) current_records,
                   coalesce(sum(chars>0),0) with_text,coalesce(sum(chars),0) characters,
                   coalesce(sum(source_chars),0) source_characters,coalesce(sum(meta_chars),0) detail_characters
                   FROM content_sources JOIN content_records USING(file_key,record_id)''').fetchone()))
    r.update(history=d.execute('SELECT count(*) FROM content_records').fetchone()[0],
             observations=d.execute('SELECT count(*) FROM drive_events').fetchone()[0],
             revisions=d.execute('SELECT count(*) FROM revisions').fetchone()[0])
    for label,sql in (
      ('extraction','SELECT extraction_state,count(*) FROM content_records JOIN content_sources USING(file_key,record_id) GROUP BY 1'),
      ('visibility','SELECT coalesce(v.availability,\'listed\'),count(*) FROM files f LEFT JOIN inventory_status v USING(file_key) GROUP BY 1'),
      ('queue','SELECT state,count(*) FROM content_queue GROUP BY 1'),
      ('classification','SELECT status,count(*) FROM current GROUP BY 1'),
      ('decisions','SELECT action,count(*) FROM classification_latest GROUP BY 1')):
        r[label]=dict(d.execute(sql))
    return r


def copy_db(src,out):
    dest=Path(out).resolve()
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with closing(connect(src,True)) as d:
        if dest.exists():raise FileExistsError('Refusing to replace an existing catalog')
        if store.available_bytes(dest.parent)<d.execute('PRAGMA page_count').fetchone()[0]*d.execute('PRAGMA page_size').fetchone()[0]:
            raise OSError('Not enough disk space')
        with dest.open('xb'):pass
        try:
            with closing(connect(dest)) as bak:
                d.backup(bak,pages=2048)
                if bak.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('Backup integrity check failed')
                if bak.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Broken reference')
        except BaseException:
            dest.unlink(missing_ok=True)
            raise
    return {'bytes':dest.stat().st_size}


def verify(d,deep=False):
    if d.execute('PRAGMA user_version').fetchone()[0]!=4:raise ValueError('Expected v4')
    result=info(d)
    import body_index
    if body_index.exists(d):result['search_index']=body_index.verify(d)
    if result['files']!=result['ids'] or sum(result['classification'].values())!=result['files']:raise ValueError('ID coverage')
    if d.execute('PRAGMA '+('integrity_check' if deep else 'quick_check')).fetchone()[0]!='ok':raise ValueError('SQLite integrity')
    if d.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Orphan reference')
    for label,sql in [
      ('revision','''SELECT 1 FROM current c LEFT JOIN revisions r USING(file_key,revision) WHERE c.revision>0 AND (r.data IS NULL OR c.data IS NOT r.data) LIMIT 1'''),
      ('stale text','''SELECT 1 FROM body_inventory WHERE same_timestamp=0 OR extraction_state='changed' LIMIT 1'''),
      ('path','''SELECT 1 FROM files f LEFT JOIN folders x ON f.parent_id=x.folder_id
              WHERE f.parent_id IS NULL OR (f.path IS NOT x.path AND NOT EXISTS (SELECT 1 FROM inventory_status s WHERE s.file_key=f.file_key AND s.availability<>'listed')) LIMIT 1'''),
      ('decisions','''SELECT 1 FROM classification_latest l JOIN classification_log c USING(decision_id)
          LEFT JOIN content_sources s ON s.file_key=l.file_key
          WHERE c.file_key<>l.file_key OR c.action<>l.action OR c.record_id IS NOT s.record_id LIMIT 1'''),
      ('baselines','''SELECT 1 FROM new_baselines b LEFT JOIN content_sources s USING(file_key)
          WHERE b.record_id IS NOT s.record_id LIMIT 1'''),
      ('offset','''SELECT 1 FROM content_locations l JOIN content_records r USING(record_id)
           WHERE l.start_char<0 OR l.char_count<0 OR l.start_char+l.char_count>r.chars LIMIT 1''')]:
        if d.execute(sql).fetchone():raise ValueError('Validation failed: '+label)
    if deep:
        result['verified_draws']=verify_draws(d)
        n=0
        for row in d.execute('SELECT * FROM content_records ORDER BY record_id'):
            try:store.validate_record(d,row)
            except Exception:raise ValueError('Content hash or size mismatch at record '+str(row['record_id'])) from None
            n+=1
        result['verified_records']=n
        for data,digest in d.execute('SELECT body,digest FROM body_blocks'):
            if hashlib.sha256(data.encode('utf8')).digest()!=digest:raise ValueError('Block digest mismatch')
        for data,digest in d.execute('SELECT payload,fingerprint FROM drive_events'):
            if store.hexdigest(data)!=digest:raise ValueError('Metadata digest mismatch')
    result['verified']='deep' if deep else 'quick'
    return result


def import_bodies(d,path,run,preview=False):
    counts=collections.Counter()
    with open(path,encoding='utf-8-sig') as f:
        d.execute('BEGIN IMMEDIATE')
        try:
            start_run(d,run,'Acquisition and enrichment')
            for n,line in enumerate(f,1):
                try:
                    v=json.loads(line)
                    inventory.identifier(v['drive_file_id'])
                    for k in ['metadata','provider','transport']:
                        if k in v:inventory.guard_envelope(v[k])
                    if v.get('modified'):inventory.timestamp(v['modified'])
                    if v.get('collected_at'):inventory.timestamp(v['collected_at'])
                    if v.get('status')=='ok' and not v.get('scope'):raise ValueError('Missing scope')
                    key=d.execute('SELECT file_key FROM files WHERE drive_file_id=?',(v['drive_file_id'],)).fetchone()
                    if not key:raise ValueError('Unknown ID')
                    previous=store.current_row(d,key[0])
                    rec,mode=store.ingest(d,run,v)
                    active=store.current_row(d,key[0])
                    if (previous and active and previous['record_id']!=active['record_id']):
                        # When the extraction changes, old decisions remain reviewable. Never retain stale pointers.
                        if d.execute('SELECT 1 FROM new_baselines WHERE file_key=?',(key[0],)).fetchone():
                            row=d.execute('SELECT * FROM files WHERE file_key=?',(key[0],)).fetchone()
                            inventory.update_current(d,key[0],row,local_fields.load_tokens(d),local_fields.original(d,row),'要再確認')
                        d.execute('DELETE FROM new_baselines WHERE file_key=?',(key[0],))
                        d.execute('DELETE FROM classification_latest WHERE file_key=?',(key[0],))
                    counts[mode]+=1
                except Exception as exc:
                    msg=str(exc) if type(exc)==ValueError and len(str(exc))<110 else type(exc).__name__
                    raise ValueError(f'Body batch failed at line {n}. {msg}') from None
            if not counts:raise ValueError('Empty input')
            if not preview:d.commit()
            return dict(counts)
        finally:
            if d.in_transaction:d.rollback()


def plan(d,out,fmt=None,states='pending,refresh',limit=None):
    """Write only operator-selected inputs to a private, append-forbidden manifest."""
    choices=states.split(',')
    if set(choices)-{'pending','refresh','partial','error','empty','structure','denied','missing','unsupported','changed','unplanned','deferred','size','retry'}:
        raise ValueError('Invalid queue state')
    params=list(choices)
    where="coalesce(q.state,'unplanned') IN ("+','.join('?' for _ in choices)+')'
    if fmt:
        fmt=fmt.split(',')
        where+=' AND f.format_code IN ('+','.join('?' for _ in fmt)+')'
        params+=fmt
    sql='''SELECT f.file_key AS key,f.drive_file_id, f.drive_file_id AS id,f.title,f.mime_type,f.modified_utc AS modified,f.modified_utc AS modified_time,
           f.format_code,f.size_bytes,f.shared,q.state,coalesce(q.attempts,0) as attempts
           FROM files f LEFT JOIN content_queue q USING(file_key)
           LEFT JOIN inventory_status v USING(file_key)
           WHERE coalesce(v.availability,'listed')='listed' AND '''+where+''' ORDER BY f.file_key'''
    count=0;by=collections.Counter()
    if limit is not None and limit<1:raise ValueError('Invalid limit')
    with Path(out).open('x',encoding='utf8',newline='\n') as f:
        for row in d.execute(sql,params):
            if inventory.plan_row(row['title'],row['format_code'],row['size_bytes'])[0]!='pending':continue
            f.write(dumps(dict(row))+'\n')
            count+=1;by[row['format_code']]+=1
            if limit and count>=limit:break
    return {'rows':count,'formats':by}


def sample(d,run,batch,n,seed,fmt=None,action=None):
    """Reproducible uniform draw without replacement from distinct active files."""
    if n<1:raise ValueError('Invalid sample size')
    if not seed:seed=secrets.token_hex(16)
    if not re.fullmatch('[A-Za-z0-9_.-]{1,90}',batch):raise ValueError('Invalid sample name')
    params=[]
    where="r.chars>0 AND coalesce(v.availability,'listed')='listed'"
    if fmt:
        where+=' AND f.format_code=?'
        params.append(fmt)
    if action:
        where+=' AND a.action=?'
        params.append(action)
    population=[]
    for i,k,rec in d.execute('''SELECT f.drive_file_id,s.file_key,s.record_id
               FROM content_sources s JOIN content_records r USING(file_key,record_id)
               JOIN files f USING(file_key)
               LEFT JOIN inventory_status v USING(file_key)
               LEFT JOIN classification_latest a USING(file_key) WHERE '''+where,params):
        population.append((store.hexdigest(seed+'\n'+i),k,rec))
    population.sort()
    if not population:raise ValueError('No eligible items')
    if not d.execute("select 1 from sqlite_master where name='audit_protocol'").fetchone():
        d.executescript((store.ROOT/'refresh.sql').read_text(encoding='utf8'))
    with d:
        start_run(d,run,'Reproducible audit')
        if d.execute('SELECT 1 FROM review_samples WHERE run_id=? AND batch=?',(run,batch)).fetchone():
            raise ValueError('Use a different batch name or reuse the existing draw')
        scope=dumps({'active_with_text':True,'format':fmt,'decision':action})
        d.execute('INSERT INTO audit_protocol VALUES(?,?,?,?,?,?,?,?)',
                  (run,batch,scope,seed,'sha256-order-v1',len(population),min(n,len(population)),0))
        d.executemany('INSERT INTO audit_population VALUES(?,?,?,?,?)',
                      ((run,batch,k,rec,h) for h,k,rec in population))
        for j,(_,k,rec) in enumerate(population[:n],1):
            row=d.execute('SELECT * FROM files WHERE file_key=?',(k,)).fetchone()
            saved={'initial_status':row['initial_status'],'frozen':local_fields.original(d,row),
                   'format':fmt,'action':action,'sampler':'sha256-order-v1'}
            proposed=d.execute('''SELECT c.action,c.rule_set,c.kinds_json FROM classification_latest a
                JOIN classification_log c USING(file_key,decision_id) WHERE c.file_key=? AND c.record_id=?''',(k,rec)).fetchone()
            if proposed:
                saved.update(action=proposed[0],rule_set=proposed[1],suggested=[v['id'] for v in json.loads(proposed[2])])
            d.execute('''INSERT INTO review_samples(run_id,batch,file_key,record_id,draw_order,population,seed,before_json)
                         VALUES (?,?,?,?,?,?,?,?)''',(run,batch,k,rec,j,len(population),seed,dumps(saved)))
    return {'drawn':min(n,len(population)),'population':len(population),'batch':batch,'seed':seed}


def blind(d,run,batch,out):
    # Keep the rule's actual decision and all source titles out of the reviewer packet.
    rows=d.execute('''SELECT x.draw_order AS i,x.file_key AS k,x.record_id AS r,r.extractor,
                     r.extraction_state,r.chars FROM review_samples x JOIN content_records r USING(record_id,file_key)
                     WHERE x.run_id=? AND x.batch=? AND x.after_json IS NULL ORDER BY x.draw_order''',
                   (run,batch)).fetchall()
    if not rows:raise ValueError('No pending review')
    with Path(out).open('x',encoding='utf8',newline='') as f:
        for row in rows:f.write(dumps(dict(row))+'\n')
    return {'pending':len(rows)}


def review(d,run,batch,source,apply=False):
    vocabulary=set(k for (k,) in d.execute('SELECT kind FROM kinds'))
    decision_counts=collections.Counter()
    d.execute('BEGIN IMMEDIATE')
    try:
        start_run(d,run,'Independent assessment')
        if not d.execute('SELECT 1 FROM audit_protocol WHERE run_id=? AND batch=?',(run,batch)).fetchone():
            raise ValueError('Missing draw')
        with Path(source).open(encoding='utf-8-sig') as f:
            for line in f:
                if not line.strip():continue
                a=json.loads(line)
                if not isinstance(a,dict) or set(a)!={'i','k','r','kinds','note'}:raise ValueError('Invalid review row')
                if any(type(a[k])!=int or a[k]<1 for k in ('i','k','r')):raise ValueError('Invalid review identifiers')
                kinds=a['kinds']
                if (not isinstance(kinds,list) or len(kinds)>len(vocabulary)
                        or any(type(k)!=str or k not in vocabulary for k in kinds)
                        or len(kinds)!=len(set(kinds))):raise ValueError('Invalid kinds')
                if not isinstance(a['note'],str) or len(a['note'])>800:raise ValueError('Invalid review note')
                identity=(run,batch,a['k'],a['r'],a['i'])
                row=d.execute('''SELECT before_json,after_json,notes FROM review_samples
                    WHERE run_id=? AND batch=? AND file_key=? AND record_id=? AND draw_order=?''',identity).fetchone()
                if not row:raise ValueError('Draw or version mismatch')
                after=dumps(dict(independent=kinds))
                if row[1]:
                    if row[1]==after and row[2]==a['note']:decision_counts['再取込なし']+=1;continue
                    raise ValueError('Existing assessment cannot be replaced')
                saved=json.loads(row[0])
                proposals=set(saved.get('suggested',[]))
                if not kinds:verdict='保留'
                elif not proposals:verdict='別途候補あり'
                elif proposals==set(kinds):verdict='完全一致'
                elif proposals.intersection(kinds):verdict='一部一致'
                else:verdict='異なる候補'
                d.execute('''UPDATE review_samples SET after_json=?,judgement=?,notes=?
                            WHERE run_id=? AND batch=? AND file_key=? AND record_id=? AND draw_order=?''',
                          (after,verdict,a['note'],*identity))
                decision_counts[verdict]+=1
        if not decision_counts:raise ValueError('No review records')
        d.execute('''UPDATE audit_protocol SET checked=(SELECT count(*) FROM review_samples
                    WHERE run_id=? AND batch=? AND after_json IS NOT NULL) WHERE run_id=? AND batch=?''',
                  (run,batch,run,batch))
        if apply:d.commit()
        return {'committed':apply,'counts':dict(decision_counts)}
    finally:
        if d.in_transaction:d.rollback()


def verify_draws(d):
    if not d.execute("SELECT 1 FROM sqlite_master WHERE name='audit_protocol'").fetchone():return 0
    checked=0
    for run,batch,seed,n,m,reviewed in d.execute('SELECT run_id,batch,seed,population,sample_size,checked FROM audit_protocol'):
        population=[]
        for k,r,h,i in d.execute('''SELECT a.file_key,a.record_id,a.selection_hash,f.drive_file_id FROM audit_population a
            JOIN files f USING(file_key) JOIN content_records c USING(file_key,record_id)
            WHERE a.run_id=? AND a.batch=?''',(run,batch)):
            if store.hexdigest(seed+'\n'+i)!=h:raise ValueError('Invalid draw hash')
            population.append((h,k,r))
        rows=d.execute('''SELECT draw_order,file_key,record_id,population,seed,after_json FROM review_samples
                  WHERE run_id=? AND batch=? ORDER BY draw_order''',(run,batch)).fetchall()
        expected=[(j,k,r,n,seed) for j,(_,k,r) in enumerate(sorted(population)[:m],1)]
        if (n!=len(population) or m!=len(rows) or sum(r[5] is not None for r in rows)!=reviewed
                    or [tuple(r[:5]) for r in rows]!=expected):raise ValueError('Inconsistent sampled population')
        checked+=1
    return checked


def inspect_stream(d,out,record,stream):
    row=d.execute('SELECT * FROM content_records WHERE record_id=?',(record,)).fetchone()
    if not row:raise ValueError('Missing record')
    store.validate_record(d,row)
    ct=0
    with Path(out).open('x',encoding='utf8',newline='') as f:
        for chunk in store.read_parts(d,record,stream):
            f.write(chunk);ct+=len(chunk)
    return {'characters':ct,'stream':stream}


def main(argv=None):
    os.umask(0o077)
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf8')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',required=True,type=Path,help='Working catalog path. Use copy before updating a live file.')
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('init',help='Create an empty v4 database. Never overwrites.')
    for a in ('copy','upgrade'):
        p=sub.add_parser(a)
        p.add_argument('--out',type=Path,required=True)
    sub.add_parser('status')
    p=sub.add_parser('verify');p.add_argument('--deep',action='store_true')
    p=sub.add_parser('plan')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--formats')
    p.add_argument('--states',default='pending,refresh')
    p.add_argument('--limit',type=int)
    p=sub.add_parser('stream')
    p.add_argument('--record',type=int,required=True)
    p.add_argument('--stream',choices=('body','details','source'),default='body')
    p.add_argument('--out',type=Path,required=True)
    for a in ('inventory','content','sample','finish','classify','blind','review'):
        p=sub.add_parser(a);p.add_argument('--run',required=True)
        if a in ('inventory','content'):
            p.add_argument('--input',type=Path,required=True)
            p.add_argument('--apply',action='store_true',help='Commit. Otherwise perform the same operation then roll back.')
            if a=='inventory':p.add_argument('--full',action='store_true',help='Require a sealed completed inventory with root and all parents.')
        elif a in ('blind','review'):
            p.add_argument('--batch',required=True)
            if a=='blind':p.add_argument('--out',type=Path,required=True)
            else:
                p.add_argument('--input',type=Path,required=True)
                p.add_argument('--apply',action='store_true')
        elif a=='sample':
            p.add_argument('--batch',required=True)
            p.add_argument('--size',type=int,default=100)
            p.add_argument('--seed')
            p.add_argument('--format')
            p.add_argument('--decision')
        elif a=='finish':
            p.add_argument('--deep',action='store_true')
        elif a=='classify':
            p.add_argument('--apply',action='store_true')
    args=parser.parse_args(argv)
    a=args.action
    if a=='copy':return copy_db(args.db,args.out)
    if a=='upgrade':
        store.upgrade_copy(args.db,args.out)
        with closing(connect(args.out,True)) as d:return info(d)
    if a=='init':inventory.create(args.db)
    with closing(connect(args.db,a in ('verify','status','plan','stream','init','blind'))) as d:
        if d.execute('PRAGMA user_version').fetchone()[0]!=4:raise ValueError('Run upgrade on v3 first')
        if a=='verify':return verify(d,args.deep)
        if a=='plan':return plan(d,args.out,args.formats,args.states,args.limit)
        if a=='stream':return inspect_stream(d,args.out,args.record,args.stream)
        if a=='inventory':return dict(inventory.apply_inventory(d,args.run,args.input,full=args.full,preview=not args.apply),committed=args.apply)
        if a=='content':return dict(import_bodies(d,args.input,args.run,preview=not args.apply),committed=args.apply)
        if a=='blind':return blind(d,args.run,args.batch,args.out)
        if a=='review':return review(d,args.run,args.batch,args.input,args.apply)
        if a=='sample':return sample(d,args.run,args.batch,args.size,args.seed,args.format,args.decision)
        if a=='classify':
            import evidence
            return evidence.assess(d,args.run,preview=not args.apply)
        if a=='finish':
            data=verify(d,args.deep)
            with d:
                if d.execute("UPDATE ingestion_runs SET state='closed',finish_utc=?,facts_json=? WHERE run_id=? AND state='open'",
                             (stamp(),dumps(data),args.run)).rowcount!=1:raise ValueError('Run missing or already locked')
            return data
        return info(d)


if __name__=='__main__':
    try:print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (OSError,sqlite3.Error,ValueError,KeyError,TypeError) as exc:
        # Avoid dumping file names, document contents, transport headers or authorization data.
        message=str(exc) if type(exc)==ValueError else type(exc).__name__
        print('catalog: '+message[:180],file=sys.stderr)
        raise SystemExit(2)
