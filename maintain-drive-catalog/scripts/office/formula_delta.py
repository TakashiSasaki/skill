"""Add a second, FORMULA-rendered read to existing Google Sheet output without replacing text.

All row and column positions are one-based. Explicit row widths distinguish null
cells, empty strings, absent trailing cells, and omitted rows. All changed values
are retained without running expressions.
"""
from __future__ import annotations
from datetime import datetime

def _stamp(iso):
    return datetime.fromisoformat(iso.replace('Z','+00:00'))

def _same(a,b):
    return type(a) is type(b) and a==b

def _reference(tab):
    base={}
    for p in tab['ranges']:
        if p.get('unread'):continue
        if p.get('col',1)!=1:raise ValueError('Expected A-based grid')
        for row,values in enumerate(p['values'],p['row']):
            if row in base:raise ValueError('Overlapping display ranges')
            base[row]=values
    return base

def restore(display_tab,delta_range):
    if delta_range.get('unread'):return None
    source=_reference(display_tab)
    pos=delta_range['row'];rows=[]
    for i,width in enumerate(delta_range['rowWidths'],pos):
        match=source.get(i,[])
        rows.append(match[:width]+[None]*max(0,width-len(match)))
    for i,j,v in delta_range['delta']:
        rows[i-pos][j-1]=v
    return rows

def formula_delta(display,raw):
    if display.get('key') is None or display.get('key')!=raw.get('key'):raise ValueError('Mismatched local key')
    if _stamp(display['modified'])!=_stamp(raw['modified']):raise ValueError('Mismatched version')
    if raw.get('status')in ('error','changed') or display.get('status')in ('error','changed'):raise ValueError('Unavailable source')
    if display['extra'].get('valueRenderOption')!='FORMATTED_VALUE':raise ValueError('Display render option')
    if raw['extra']['valueRenderOption']!='FORMULA':raise ValueError('Value render option')
    a=display['extra']['tabs'];b=raw['extra']['tabs']
    if len(a)!=len(b):raise ValueError('Mismatched sheets')
    tabs=[];nvalues=0;nformulas=0;ndiff=0;nonformula=0;missing=0;unread=0
    for tabno,(src,tab)in enumerate(zip(a,b),1):
        fields=('sheetId','title','sheetType','gridProperties')
        if any(src['properties'].get(k)!=tab['properties'].get(k) for k in fields):
            raise ValueError('Mismatched tab structure')
        original=_reference(src)
        data={'tab':tabno,'sheetId':src['properties'].get('sheetId'),'ranges':[]}
        if tab.get('unread'):data['unread']=True;unread+=1
        tabs.append(data)
        for p in tab['ranges']:
            q={k:v for k,v in p.items() if k!='values'}
            data['ranges'].append(q)
            if p.get('unread'):unread+=1;continue
            if p.get('col')!=1:raise ValueError('Expected A-based grid')
            q.update(delta=[],rowWidths=[],formulaCells=[])
            for i,cells in enumerate(p['values'],p['row']):
                q['rowWidths'].append(len(cells))
                display_values=original.get(i,[])
                for j,v in enumerate(cells,1):
                    if v is not None and v!='':nvalues+=1
                    formula=isinstance(v,str) and v.startswith('=')
                    if formula:
                        q['formulaCells'].append([i,j]);nformulas+=1
                    if j>len(display_values) or not _same(v,display_values[j-1]):
                        q['delta'].append([i,j,v]);ndiff+=1
                        if not formula:nonformula+=1
                    if j>len(display_values):missing+=1
            reconstructed=restore(src,q)
            if len(reconstructed)!=len(p['values']):raise ValueError('Lost rows')
            for restored,actual in zip(reconstructed,p['values']):
                if len(restored)!=len(actual) or any(not _same(x,y) for x,y in zip(restored,actual)):
                    raise ValueError('Lossy value conversion')
    return {'valueRenderOption':'FORMULA','modified':raw['modified'],'status':raw['status'],
            'encoding':'delta-v1','indexBase':1,'tabs':tabs,
            'dataCells':nvalues,'formulaCandidates':nformulas,'differentCells':ndiff,
            'nonFormulaChanges':nonformula,'cellsBeyondDisplay':missing,'unread':unread,
            'reference':'extra.tabs の同一タブ同一座標。各範囲は row から rowWidths の幅で行を復元し、delta の行番号・列番号・値で上書きする。formulaCells は先頭が等号のセル候補で、文字列として入力された等号を含み得る。'}
