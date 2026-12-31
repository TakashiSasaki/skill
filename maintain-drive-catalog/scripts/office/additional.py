"""Collect display text in Office parts outside the main paragraph/cell streams."""
from __future__ import annotations
from lxml import etree as ET
from pathlib import Path
import posixpath,re,zipfile
from urllib.parse import unquote

PARTS = re.compile(r"(?:xl|ppt|word)/(?:charts/(?:chart|chartEx)|diagrams/data|drawings/worksheetdrawing|comments/comment|threadedComments/threadedComment)\d+\.xml$")
def xml(z,p):
    with z.open(p) as src:
        tree=ET.parse(src,ET.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
    if tree.docinfo.doctype:raise ValueError('Unexpected document type')
    return tree.getroot()
def rels(z,p):
    # Read relative ZIP relationships only. Never follow an external target.
    folder,base=posixpath.split(p)
    rel=posixpath.join(folder,'_rels',base+'.rels')
    if rel not in z.NameToInfo:return {}
    data={}
    for el in xml(z,rel):
        if el.get('TargetMode')=='External':continue
        target=unquote(el.get('Target','')).replace('\\','/')
        data[el.get('Id')]=posixpath.normpath(posixpath.join(folder,target)).lstrip('/')
    return data

def owners(z,targets):
    refs={}
    if 'xl/workbook.xml'in z.NameToInfo:
        wb='xl/workbook.xml';m=rels(z,wb)
        for i,t in enumerate(xml(z,wb).findall('./{*}sheets/{*}sheet'),1):
            k=m.get(next((v for n,v in t.attrib.items()if n.endswith('}id')),None))
            if not k:continue
            for a in rels(z,k).values():
                if a in targets:refs.setdefault(a,[]).append(('sheet',i))
                if a.startswith('xl/drawings/'):
                    for chart in rels(z,a).values():
                        if chart in targets:refs.setdefault(chart,[]).append(('sheet',i))
    if 'ppt/presentation.xml'in z.NameToInfo:
        main='ppt/presentation.xml';m=rels(z,main)
        for i,t in enumerate(xml(z,main).findall('./{*}sldIdLst/{*}sldId'),1):
            k=m.get(next((v for n,v in t.attrib.items()if n.endswith('}id')),None))
            if not k:continue
            for a in rels(z,k).values():
                if a in targets:refs.setdefault(a,[]).append(('slide',i))
    return refs

def labels(root):
    text=[];group=[]
    # Avoid re-copying full numerical plot caches. Include textual label caches.
    for action,node in ET.iterwalk(root,events=('start','end')):
        if not isinstance(node.tag,str):continue
        name=node.tag.rsplit('}',1)[-1]
        if action=='start':
            if name=='p':group.append([])
            elif name=='t' and node.text:
                if group:group[-1].append(node.text)
                else:text.append(node.text)
            elif name=='text'and node.text and node.text.strip():text.append(node.text)
            elif name=='v' and node.text and any(
                isinstance(p.tag,str) and p.tag.rsplit('}',1)[-1] in ('strCache','strLit','tx','title')
                for p in node.iterancestors()
            ):text.append(node.text)
        elif name=='p' and group:text.append(''.join(group.pop()))
    return '\n'.join(t for t in text if t.strip())

def supplement(source,result):
    """Append label texts, preserving offsets and all previously recorded content."""
    if not zipfile.is_zipfile(source) or result.get("status") not in {"ok","empty","partial"}:return False
    extra=result.setdefault('extra',{})
    if 'additionalParts'in extra:return False
    with zipfile.ZipFile(source) as z:
        candidates=sorted(p for p in z.namelist() if PARTS.fullmatch(p))
        if not candidates:return False
        known={s.get('part')for s in extra.get('sections',[]) if s.get('length')}
        try:loc=owners(z,set(candidates))
        except Exception:loc={}
        chunks=[];meta=[];failed=0;position=len(result['text'])
        for p in candidates:
            if p in known and '/comments/' not in p:continue
            try:txt=labels(xml(z,p))
            except Exception:
                failed+=1;meta.append({'part':p,'unread':True});continue
            if not txt.strip():continue
            attached=loc.get(p,[])
            caption='・'.join(('シート' if kind=='sheet' else 'スライド')+str(n)for kind,n in attached)
            family='コメント' if 'comment' in p.lower()else '図表内の文字'
            prefix=('\n\n' if position else '')+'【'+(caption+' 'if caption else '')+family+'】\n'
            position+=len(prefix);meta.append({'part':p,'owner':attached,'start':position,'length':len(txt)})
            chunks.extend([prefix,txt]);position+=len(txt)
        if not meta:return False
        extra['additionalParts']=meta
        if chunks:
            result['text']+=''.join(chunks)
            result['scope']+='図表等の付属テキストを追加。'
            if result['status']=='empty':result['status']='ok'
        if failed:
            result['scope']+='付属データの一部は未取得。'
            result['status']='partial'
        return True
