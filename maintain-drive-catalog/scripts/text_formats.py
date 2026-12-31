"""Lossless text ingestion for standalone files. Never execute documents or follow links."""
from __future__ import annotations

import csv
import email
from email import policy
import hashlib
import io
import json
import re
from html.parser import HTMLParser
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile


def decode(data: bytes) -> tuple[str, str, bool]:
    """Return decoded text, encoding and whether decoding required replacements."""
    encs = ['utf-8-sig','cp932','euc_jp','iso2022_jp','cp1252']
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        encs.insert(0,'utf-16')
    elif data[:2000].count(b'\x00') > max(2,len(data[:2000])*.13):
        encs.insert(0,'utf-16-le' if data[1:2000:2].count(b'\0')>data[:2000:2].count(b'\0') else 'utf-16-be')
    elif b'\x1b$' in data[:10240]:
        encs.insert(0,'iso2022_jp')
    for enc in encs:
        try:
            return data.decode(enc),enc,False
        except UnicodeError:
            pass
    guess='utf-8' if data.decode('utf-8','replace').count('\ufffd') <= data.decode('cp932','replace').count('\ufffd') else 'cp932'
    return data.decode(guess,'replace'),guess,True


class _VisibleHTML(HTMLParser):
    BLOCKS=set('aside body br article div figcaption h1 h2 h3 h4 h5 h6 header section li p tr table blockquote pre title dt dd option ul dl ol hr'.split())
    SKIP={'style','script','svg','template'}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.txt=[];self.skip=0;self.links=[];self.headings=[]
        self.h=None
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t in self.SKIP:self.skip+=1
        if self.skip:return
        if t in self.BLOCKS:self.txt.append('\n')
        if t in ('td','th'):self.txt.append('\t')
        if t=='img' and a.get('alt'):self.txt.extend([' ',a['alt'],' '])
        if t=='a' and a.get('href'):self.links.append(a['href'])
        if t in ('title','h1','h2','h3'):self.h=[t,len(self.txt)]
    def handle_endtag(self,t):
        if t in self.SKIP:self.skip=max(self.skip-1,0)
        if self.skip:return
        if self.h and t==self.h[0]:
            self.headings.append([t,''.join(self.txt[self.h[1]:]).strip()])
            self.h=None
        if t in self.BLOCKS:self.txt.append('\n')
    def handle_data(self,s):
        if not self.skip:self.txt.append(s)


def visible_markup(s):
    p=_VisibleHTML()
    p.feed(s)
    p.close()
    return '\n'.join(a.strip() for a in ''.join(p.txt).splitlines() if a.strip()),p.headings,p.links


def conversation(value):
    """Retain the complete original separately. Annotate all branches in native traversal order."""
    docs=value if isinstance(value,list) else [value]
    chunks=[];maprows=[]
    for j,v in enumerate(docs):
        if not isinstance(v,dict):continue
        mapping=v.get('mapping')
        if isinstance(mapping,dict):items=mapping.items()
        elif isinstance(v.get('messages'),list):items=enumerate(v['messages'])
        else:continue
        if v.get('title'):chunks.append(str(v['title']))
        for mid,node in items:
            if not isinstance(node,dict):continue
            msg=node.get('message',node)
            if not isinstance(msg,dict):continue
            author=msg.get('author') or {}
            who=(author.get('role') if isinstance(author,dict) else '') or msg.get('role','')
            payload=msg.get('content','')
            if isinstance(payload,dict):
                tokens=payload.get('parts') or [payload.get('text') or payload.get('result') or '']
                if not isinstance(tokens,list):tokens=[tokens]
                val='\n'.join(x if isinstance(x,str) else str(x.get('text','')) if isinstance(x,dict) else '' for x in tokens)
            elif isinstance(payload,str):val=payload
            else:continue
            if not val.strip(): continue
            maprows.append([j,mid,who,len(val)])
            chunks.append((str(who)+'\n' if who else '')+val)
    return '\n\n'.join(chunks),maprows


def parse_bytes(raw, extension, mime=''):
    ext=(extension or '').lower().lstrip('.')
    out={'status':'ok','scope':'全テキストを復号','method':'plain','error':''}
    info={}
    if raw[:5]==b'%PDF-':
        import pymupdf
        with pymupdf.open(stream=raw,filetype='pdf') as doc:
            if doc.needs_pass:raise ValueError('locked')
            parts=[p.get_text() for p in doc]
        out.update(text='\n\f\n'.join(parts),method='pdf-text',scope='全ページの文字層',pages=len(parts),
                   page_map=[[i+1,'text',len(t)] for i,t in enumerate(parts)])
        if not all(p.strip() for p in parts):out['status']='partial'
        return out
    if ext in ('eml','mht','mhtml') or mime=='message/rfc822':
        msg=email.message_from_bytes(raw,policy=policy.default)
        info['headers']=list(msg.items())
        info['parts']=[];chunks=[]
        if msg.get('subject'):chunks.append(str(msg['subject']))
        for sub in msg.walk():
            typ=sub.get_content_type()
            info['parts'].append([typ,sub.get_filename()])
            if typ.startswith('text/'):
                try:s=sub.get_content()
                except (LookupError,UnicodeError):s=decode(sub.get_payload(decode=True) or b'')[0]
                if not isinstance(s,str):continue
                if typ=='text/html':
                    try:
                        info.setdefault('html',[]).append(s)
                        s=visible_markup(s)[0]
                    except (ValueError,AssertionError):pass
                chunks.append(s)
        out.update(method='message',text='\n\n'.join(chunks),extra=info,scope='ヘッダーとテキストの各部。バイナリ添付は対象外')
        return out
    s,enc,lossy=decode(raw)
    info['encoding']=enc
    if lossy:
        out.update(status='partial',error='復号時の置換文字あり')
        info['replacements']=s.count('\ufffd')
    out['text']=s
    if ext in ('html','htm','xhtml') or mime=='text/html':
        try:
            text,h,l=visible_markup(s)
            out.update(method='html',scope='HTMLの表示文字列。元のマークアップも保存',text=text,source_text=s)
            info.update(headings=h,links=l)
        except (ValueError,RecursionError,AssertionError):
            out.update(scope='HTML原文。表示文字の分離は未完了',status='partial')
    elif ext in ('json','ipynb') or mime=='application/json':
        try:
            value=json.loads(s)
            info.update(root='list' if isinstance(value,list) else 'object' if isinstance(value,dict) else 'value')
            out['method']='json'
            if isinstance(value,(list,dict)):info['members']=len(value)
            if ext=='ipynb' and isinstance(value,dict):
                parts=[]
                for b in value.get('cells',[]):
                    parts.append(''.join(b.get('source',[])))
                    for output in b.get('outputs',[]):
                        if output.get('text'):parts.append(''.join(output['text']))
                        if output.get('data',{}).get('text/plain'):parts.append(''.join(output['data']['text/plain']))
                if parts:
                    out.update(method='notebook',scope='セルとテキスト出力。元のJSONも保存',source_text=s,text='\n\n'.join(parts))
            else:
                txt,loc=conversation(value)
                if txt and loc:
                    info['message_map']=loc
                    out.update(method='dialog-json',scope='発言を分岐ごとに抽出。元のJSONも保存',source_text=s,text=txt)
        except (ValueError,TypeError,AttributeError,RecursionError):
            info['json_decoded']=False
    elif ext in ('csv','tsv'):
        out['method']=ext
        delim='\t' if ext=='tsv' else ','
        try:
            rows=csv.reader(io.StringIO(s,newline=''),delimiter=delim)
            sizes={}
            for x in rows:sizes[len(x)]=sizes.get(len(x),0)+1
            info.update(row_count=sum(sizes.values()),columns=sizes,delimiter=delim)
        except csv.Error:info['csv_structure']='raw'
    elif ext in ('tex','bib','md','rst','xml','log'):
        out['method']=ext
    out['extra']=info
    if not out['text'].strip():out['status']='empty'
    return out


ARCH_TEXT=set('txt md rst log xml tsv csv py tex bib html htm js css yml yaml properties ini xhtml ipynb json jsonl mf srt f90 cpp h java'.split())
MATERIAL=set('docx xlsx pptx pdf doc xls ppt odt ods odp'.split())
AVOID=re.compile(r'(?:^|/)(?:\.git|\.env|client_secret|credentials?|cookies|passwords?|id_rsa|id_ed25519|secret[-_]?key|auth[-_]?token)(?:/|[._-]|$)',re.I)


def archive(raw):
    """Inventory all ZIP members, never extract paths to disk or run their contents."""
    members=[];chunks=[];bytes_read=0
    with ZipFile(io.BytesIO(raw)) as z:
        for i,r in enumerate(z.infolist()):
            st=r.filename;ext=PurePosixPath(st).suffix.lower().lstrip('.')
            info={'entry':i+1,'path':st,'bytes':r.file_size,'compressed':r.compress_size,
                  'method':r.compress_type,'crc32':f'{r.CRC:08x}','date':r.date_time,'directory':r.is_dir()}
            members.append(info)
            if r.flag_bits & 1:info['state']='encrypted';continue
            if r.is_dir() or not r.file_size or ext not in ARCH_TEXT|MATERIAL:continue
            if AVOID.search(st):info['state']='restricted';continue
            if r.file_size>8_000_000 or bytes_read+r.file_size>48_000_000 or r.file_size>250*max(1,r.compress_size):
                info['state']='size';continue
            try:
                with z.open(r) as item:part=item.read(r.file_size+1)
                bytes_read+=len(part)
                if len(part)!=r.file_size:raise ValueError('size')
                if ext in MATERIAL and ext!='pdf':
                    if ext not in {'docx','xlsx','pptx','odt','ods','odp'}:continue
                    val=office_markup(part)
                    if not val:continue
                else:
                    obj=parse_bytes(part,ext)
                    val=obj.get('text','')
                    if 'source_text' in obj:info['source_text']=obj['source_text']
                if val.strip():
                    info.update(state='read',chars=len(val),part=len(chunks)+1)
                    chunks.append(st+'\n'+val)
            except Exception:info['state']='unreadable'
    return dict(status='partial' if chunks else 'structure',scope='書庫内の全項目名と、読み取れたテキスト項目。入れ子・保護データ等は目次のみ',
                method='zip-members',extra={'members':members,'read':len(chunks)},
                text='\n\f\n'.join(chunks),error='')


def office_markup(binary):
    from defusedxml import ElementTree as ET
    items=[];total=0
    with ZipFile(io.BytesIO(binary)) as z:
        for r in z.infolist():
            if not re.fullmatch(r'(?:word/document|word/footnotes|ppt/slides/slide\d+|xl/sharedStrings|xl/worksheets/sheet\d+|content)\.xml',r.filename):continue
            if r.file_size>32000000-total or r.file_size>200*max(1,r.compress_size):continue
            total+=r.file_size
            root=ET.fromstring(z.read(r))
            bits=[]
            for el in root.iter():
                if el.text and el.text.strip() and el.tag.rsplit('}',1)[-1] in ('t','p','v','span','h'):
                    bits.append(el.text)
            if bits:items.append(r.filename+'\n'+'\t'.join(bits))
    return '\n'.join(items)
