"""Verify collected folder receipts, then seal a complete UTF-8 inventory for catalog.py."""
import sys,os,argparse,json
from pathlib import Path
from collections import defaultdict,deque
from inventory import identifier,guard_envelope,normalize,write_manifest,FOLDER,stamp

def seal(source,out):
    with Path(source).open(encoding='utf-8-sig') as f:
        packets=map(json.loads,f)
        root=None;pages={};last=None;head=None;extra=defaultdict(list)
        for packet in packets:
            guard_envelope(packet)
            i=identifier(packet['root_id'])
            if root and root!=i:raise ValueError('Multiple root IDs')
            root=i;last=packet
            if packet['packet']=='root':
                head=packet['item']
                if head['id']!=root or normalize(head)['kind']!='folder':
                    raise ValueError('Root mismatch')
            elif packet['packet']=='folder':
                folder=identifier(packet['folder_id'])
                if packet['page']==1:pages[folder]=[]
                group=pages.get(folder,[])
                if len(group)+1!=packet['page'] or (group and (group[-1]['attempt']!=packet['attempt'] or group[-1]['last'])):
                    raise ValueError('Page gap or duplicate')
                payload=packet['payload']
                if not isinstance(payload['files'],list) or payload.get('incompleteSearch') or payload.get('incomplete_search'):
                    raise ValueError('Incomplete page')
                pages[folder].append(packet)
            elif packet['packet']!='checkpoint':raise ValueError('Unknown receipt type')
    if not root or not head or last.get('packet')!='checkpoint' or last['complete'] is not True or last.get('remaining'):
        raise ValueError('No completed run')
    records={root:head};queue=deque([root]);seen=set()
    while queue:
        i=queue.popleft()
        group=pages.get(i)
        if not group or not group[-1]['last']:raise ValueError('Missing folder or unclosed page')
        receipts=[]
        seen.add(i)
        for p in group:
            obj=p['payload']
            details={k:v for k,v in p.items() if k!='payload'}
            details['count']=len(obj['files'])
            details['provider']={k:v for k,v in obj.items() if k!='files'}
            receipts.append(details)
            for raw in obj['files']:
                v=dict(raw)
                n=normalize(v)
                if n['id'] in records:raise ValueError('Duplicate file ID')
                if n['parent'] and n['parent']!=i:raise ValueError('Parent mismatch')
                if not n['parent']:v['parent_id']=i
                if n['kind']=='folder':queue.append(n['id'])
                records[n['id']]=v
        records[i]=dict(records[i],pages_scanned=len(group),page_receipts=receipts)
    if seen!=set(pages) or len(seen)!=last['processed']:raise ValueError('Reachability mismatch')
    return write_manifest(out,records.values(),root,True,last['observed_at'],folders=len(pages),
                          pages=sum(len(p) for p in pages.values()),collector='folder-receipts-v1')

if __name__=='__main__':
    os.umask(0o077)
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('receipts');arg.add_argument('output')
    a=arg.parse_args();e=seal(a.receipts,a.output)
    print(json.dumps({k:e[k] for k in ('count','folders','pages','complete','observed_at')}))
