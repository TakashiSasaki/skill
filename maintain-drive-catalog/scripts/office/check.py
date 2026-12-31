"""Validate field and position consistency. Do not emit user-provided content."""
import json,sys,re,collections
from pathlib import Path

def require(b):
    if not b:raise ValueError()

def audit(d):
    require(isinstance(d['text'],str) and d['status'] in ('ok','partial','error','changed','empty'))
    if d['status']=='ok':require(bool(d['text'].strip()))
    if d['status']=='empty':require(not d['text'].strip())
    if d['status']=='changed':require(not d['text'])
    x=d.get('extra',{})
    n=len(d['text'])
    for sub in x.get('sections',[])+x.get('additionalParts',[])+x.get('tabs',[]):
        if sub.get('length'):
            require(0<=sub['start'] and sub['start']+sub['length']<=n)
    if d['method']!='google-sheet':return
    for tab in x.get('tabs',[]):
        g=tab['properties'].get('gridProperties',{})
        pos=1
        for rr in tab.get('ranges',[]):
            if rr.get('unread'):require(d['status']!='ok');continue
            require(len(rr['values'])==rr['rows'])
            require(rr['col']==1)
            if d['status']=='ok':require(rr['row']==pos)
            end=int(re.search(r'(\d+)$',rr['a1'])[1])
            require(rr['rows']<=end-rr['row']+1)
            for row in rr['values']:
                require(len(row)<=g['columnCount'])
            pos=end+1
        if d['status']=='ok':require(pos==g['rowCount']+1)

    if 'formulaCapture' in x:audit_formula(x,x['formulaCapture'])

def audit_formula(x, capture):
    if __package__:from .formula_delta import restore
    else:from formula_delta import restore
    require(capture['encoding']=='delta-v1' and capture['indexBase']==1)
    require(len(capture['tabs'])==len(x['tabs']))
    total=0;equal=0;diff=0;unread=0
    for i,tab in enumerate(capture['tabs'],1):
        require(i==tab['tab'])
        display=x['tabs'][i-1]
        require(tab['sheetId']==display['properties'].get('sheetId'))
        if tab.get('unread'):
            unread+=1
            continue
        grid=display['properties']['gridProperties']
        start=1
        for part in tab['ranges']:
            end=int(re.search(r'(\d+)$',part['a1'])[1])
            require(part['a1'].startswith('A'+str(start)+':') and end>=start)
            if part.get('unread'):
                unread+=1
                start=end+1
                continue
            require(part['row']==start and part['col']==1)
            require(part['rows']==len(part['rowWidths'])<=end-start+1)
            require(all(isinstance(n,int) and 0<=n<=grid['columnCount']for n in part['rowWidths']))
            for r,c,v in part['delta']:
                require(start<=r<start+part['rows'] and 1<=c<=part['rowWidths'][r-start])
            cells=restore(display,part)
            diff+=len(part['delta'])
            positions=[]
            for r,row in enumerate(cells,start):
                for c,v in enumerate(row,1):
                    if v is not None and v!='':total+=1
                    if isinstance(v,str) and v.startswith('='):positions.append([r,c])
            require(positions==part['formulaCells'])
            equal+=len(positions)
            start=end+1
        require(start==grid['rowCount']+1)
    require(diff==capture['differentCells'] and equal==capture['formulaCandidates'])
    require(total==capture['dataCells'] and unread==capture['unread'])

def main(paths):
    counts=collections.Counter()
    for path in paths:
        try:
            with Path(path).open(encoding='utf-8')as f:record=json.load(f)
            audit(record)
            counts[record['status']]+=1
            del record
        except Exception:counts['check_failed']+=1
    print(dict(counts))
    return int(bool(counts['check_failed'] or not counts))

if __name__=='__main__':sys.exit(main(sys.argv[1:]))
