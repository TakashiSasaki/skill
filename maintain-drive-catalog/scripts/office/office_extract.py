"""Extract Office text only. Never execute macros, run formulas or load external parts."""
from __future__ import annotations
import os,sys,io,json,re,hashlib,zipfile,subprocess,posixpath,struct
from pathlib import Path
from urllib.parse import unquote
from lxml import etree as ET
from openpyxl.utils.datetime import from_excel,CALENDAR_MAC_1904,CALENDAR_WINDOWS_1900
from openpyxl.styles.numbers import BUILTIN_FORMATS,is_date_format,is_timedelta_format
from openpyxl.utils import get_column_letter,column_index_from_string
import xlrd
from xlrd.compdoc import CompDoc

class Protected(Exception):pass
class Unsupported(Exception):pass
class Changed(Exception):pass
class Format(Exception):pass

def readxml(z,path):
    with z.open(path) as src:
        root=ET.parse(src, ET.XMLParser(resolve_entities=False,no_network=True,load_dtd=False)).getroot()
    if root.getroottree().docinfo.doctype:raise Unsupported()
    return root

def local(el):return el.tag.split('}')[-1] if isinstance(el.tag,str) else ''
def rid(el):return next((v for k,v in el.attrib.items()if k.endswith('}id')),None)
def links(z,path):
    folder,base=posixpath.split(path)
    rel=posixpath.join(folder,'_rels',base+'.rels')
    if rel not in z.namelist():return {}
    d={}
    for n in readxml(z,rel):
        if n.get('TargetMode')=='External':continue
        target=unquote(n.get('Target','')).replace('\\','/')
        d[n.get('Id')]=posixpath.normpath(posixpath.join(folder,target)).lstrip('/')
    return d

def linear(el,kind='word'):
    out=[]
    def walk(e):
        name=local(e)
        if name in {'del','delText','moveFrom','instrText'}:return
        if name=='t':out.append(e.text or '')
        elif name=='tab':out.append('\t')
        elif name in {'br','cr'}:out.append('\n')
        elif name=='noBreakHyphen':out.append('\u2011')
        else:
            for child in e:walk(child)
            if name=='tc':
                if out and out[-1]=='\n':out.pop()
                out.append('\t')
            elif name in ('p','tr'):
                if name=='tr' and out and out[-1]=='\t':out.pop()
                out.append('\n')
    walk(el)
    return ''.join(out)

def sections(pairs):
    out=[];info=[];offset=0
    for label,source,body in pairs:
        if not body.strip():
            info.append({'label':label,'part':source,'length':0});continue
        h=('\n\n' if out else '')+'【'+label+'】\n'
        offset+=len(h);out.extend([h,body]);info.append({'label':label,'part':source,'start':offset,'length':len(body)});offset+=len(body)
    return ''.join(out),info

def word(z):
    names=z.namelist()
    if 'word/document.xml' not in names:raise Unsupported()
    parts=[('本文','word/document.xml')]
    for p in sorted(names):
        m=re.fullmatch(r'word/(header|footer|footnotes|endnotes|comments)([0-9]*)\.xml',p)
        if m:parts.append(({'header':'ヘッダー','footer':'フッター','footnotes':'脚注','endnotes':'文末脚注','comments':'コメント'}[m[1]]+m[2],p))
    errors=[];pairs=[]
    for lbl,p in parts:
        try:pairs.append((lbl,p,linear(readxml(z,p))))
        except Exception:errors.append(p)
    text,info=sections(pairs)
    return text,'文書の本文・表・テキスト枠・ヘッダー・フッター・注記。画像内文字は対象外。',{'sections':info,'unread':len(errors)},bool(errors)

def deck(z):
    names=set(z.namelist());parts=[];failed=0;full=False
    root='ppt/presentation.xml'
    if root in names:
        d=links(z,root)
        for e in readxml(z,root).findall('./{*}sldIdLst/{*}sldId'):
            p=d.get(rid(e))
            if p and p in names:parts.append(p)
            else:failed+=1
        full=True
    if not parts:
        parts=sorted((p for p in names if re.fullmatch(r'ppt/slides/slide\d+\.xml',p)),key=lambda p:int(re.search(r'(\d+)\.xml',p).group(1)))
        full=False
    if not parts:raise Unsupported()
    pairs=[];notes=0;drawable=0
    def component(part,label):
        nonlocal failed
        try:
            e=readxml(z,part)
            if 'notesSlides' in part:
                for shape in e.findall('.//{*}sp'):
                    find=shape.find('.//{*}ph')
                    if find is not None and find.get('type') in {'sldNum','sldImg','dt','ftr','hdr'}:shape.getparent().remove(shape)
            t=linear(e,'ppt')
            if '/charts/' in part:
                t+='\n'.join(v.text for v in e.findall('.//{*}v') if v.text)
            pairs.append((label,part,t))
        except Exception:failed+=1
    for i,p in enumerate(parts,1):
        title='スライド '+str(i)
        component(p,title)
        try:
            for relationship in links(z,p).values():
                if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',relationship):
                    notes+=1;component(relationship,title+' 発表者ノート')
                elif re.fullmatch(r'ppt/(?:charts/chart|diagrams/data|comments/comment)\d+\.xml',relationship):
                    drawable+=1;component(relationship,title+' 図表・注記')
        except Exception:failed+=1
    text,info=sections(pairs)
    return text,'全%d枚の本文・表・図形・ノート。画像内文字は対象外。'%len(parts),{'sections':info,'notes':notes,'slides':len(parts),'unread':failed,'order':'presented' if full else 'numeric'},failed>0 or not full

def shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist():return []
    a=[]
    with z.open('xl/sharedStrings.xml')as stream:
        for _,node in ET.iterparse(stream,events=('end',),tag='{*}si',resolve_entities=False,no_network=True,load_dtd=False):
            a.append(''.join(t.text or ''for t in node.iter('{*}t') if local(t.getparent())!='rPh'))
            node.clear()
            while node.getprevious()is not None:del node.getparent()[0]
    return a

def excel_styles(z):
    fmts=dict(BUILTIN_FORMATS);index=[]
    if 'xl/styles.xml' in z.namelist():
        root=readxml(z,'xl/styles.xml')
        for e in root.findall('./{*}numFmts/{*}numFmt'):
            fmts[int(e.get('numFmtId'))]=e.get('formatCode','')
        for xf in root.findall('./{*}cellXfs/{*}xf'):
            index.append(fmts.get(int(xf.get('numFmtId',0)),''))
    return index

def tab_lines(name,found,offset):
    return ('\n\n' if offset else '')+'【シート】'+name+'\n'+'\n'.join(found) if found else ''

def format_val(v,attr,sty,shared,epoch):
    if attr=='s':return shared[int(v)] if v!='' else ''
    if attr=='b':return 'TRUE' if v=='1' else 'FALSE'
    if attr in ('n',None) and v and sty:
        try:
            if is_date_format(sty):return str(from_excel(float(v),epoch=epoch,timedelta=is_timedelta_format(sty)))
            if re.fullmatch('0{2,}',sty):return v.zfill(len(sty))
            if re.fullmatch(r'0(\.0+)?%',sty):
                from decimal import Decimal
                return format(Decimal(v)*100,'.'+str(len(sty.split('.')[1])-1 if '.'in sty else 0)+'f')+'%'
        except Exception:pass
    return v

def excel_sheet(z,path,shared,styles,epoch):
    lines=[];formulas={};meta=[];missing=0;count=0;rn=0;refs=[]
    with z.open(path)as stream:
        for _,row in ET.iterparse(stream,events=('end',),tag='{*}row',resolve_entities=False,no_network=True,load_dtd=False):
            rn=int(row.get('r',rn+1));ci=0;vals=[]
            for e in row:
                if local(e)!='c':continue
                coord=e.get('r')or get_column_letter(ci+1)+str(rn)
                ci=column_index_from_string(coord.rstrip('0123456789'))
                attr=e.get('t','n');si=int(e.get('s',0))
                style=styles[si] if 0<=si<len(styles) else ''
                if attr=='inlineStr':
                    v=''.join(x.text or '' for x in e.iter('{*}t') if local(x.getparent())!='rPh')
                else:v=e.findtext('./{*}v') or ''
                f=e.find('./{*}f')
                if f is not None:
                    formula=f.text or ''
                    formulas[coord]=[formula,dict(f.attrib)]if f.attrib else formula
                    if v=='' and attr not in ('str','inlineStr'):
                        missing+=1
                try:display=format_val(v,attr,style,shared,epoch)
                except Exception:display=v;missing+=1
                if not display:continue
                if attr not in ('s','inlineStr') and v!=display:meta.append([coord,v,si])
                count+=1
                if ci<=600:
                    if len(vals)<ci: vals.extend(['']*(ci-len(vals)))
                    vals[ci-1]=display
                else:vals.append('【'+coord+'】'+display)
                if '\n' in display or '\t' in display or ci>600:refs.append([coord,display])
            if vals:lines.append(str(rn)+'\t'+'\t'.join(vals))
            row.clear()
            while row.getprevious()is not None:del row.getparent()[0]
    return lines,dict(count=count,uncached=missing,formulas=formulas,original=meta,special=refs)


def excel(z):
    wb='xl/workbook.xml'
    if wb not in z.namelist():raise Unsupported()
    root=readxml(z,wb);d=links(z,wb);shared=shared_strings(z);styles=excel_styles(z)
    h=root.find('./{*}workbookPr')
    epoch=CALENDAR_MAC_1904 if h is not None and h.get('date1904') in ('true','1') else CALENDAR_WINDOWS_1900
    tabs=[];txt=[];offset=0;missing=0;failed=0;cells=0
    for el in root.findall('./{*}sheets/{*}sheet'):
        idx=rid(el);part=d.get(idx);title=el.get('name','')
        tab={'name':title,'state':el.get('state','visible'),'part':part};tabs.append(tab)
        try:
            if not part or 'worksheets/' not in part:raise Unsupported()
            lines,extra=excel_sheet(z,part,shared,styles,epoch)
            t=tab_lines(title,lines,offset)
            tab.update(extra);tab['start']=offset;tab['length']=len(t)
            if t:txt.append(t);offset+=len(t)
            missing+=extra['uncached'];cells+=extra['count']
            add=[]
            for related in links(z,part).values():
                if re.fullmatch(r'xl/(?:drawings/drawing|comments/?comment|comments|charts/chart)\d+\.xml',related):
                    doc=readxml(z,related);collected=linear(doc)
                    if collected.strip():add.append(('図形・セル注記',related,collected))
            if add:
                text,meta=sections(add)
                tab['objects']=meta;tab['objectsStart']=offset+2
                txt.extend(['\n\n',text]);offset+=2+len(text)
        except Exception:
            failed+=1;tab['unread']=True
    if not tabs:raise Unsupported()
    scope='全%dシート、%dセル。各行の先頭は行番号。保存済みの値と日付を抽出。表示書式は一部未反映。'%(len(tabs),cells)
    if missing:scope+='計算結果の保存がない等のセル%d件は別欄に式を記録。'%missing
    if failed:scope+='未読箇所のあるシート%d件。'%failed
    return ''.join(txt),scope,{'tabs':tabs,'formats':styles,'unread':failed,'uncached':missing},bool(failed or missing)

def old_xls(b):
    try:w=xlrd.open_workbook(file_contents=b,logfile=io.StringIO(),on_demand=True)
    except xlrd.biffh.XLRDError as e:
        if 'encrypt' in str(e).lower():raise Protected()
        raise
    tabs=[];txt=[];offset=0;cells=0;failed=0
    try:
        for i,n in enumerate(w.sheet_names()):
            tab={'name':n};tabs.append(tab);ll=[]
            try:
                ws=w.sheet_by_index(i)
                for y in range(ws.nrows):
                    vals=[]
                    for c in ws.row(y):
                        v=c.value
                        if c.ctype==xlrd.XL_CELL_DATE:
                            try:v=xlrd.xldate_as_datetime(v,w.datemode)
                            except Exception:pass
                        elif c.ctype==xlrd.XL_CELL_BOOLEAN:v='TRUE' if v else 'FALSE'
                        elif c.ctype==xlrd.XL_CELL_ERROR:v=xlrd.biffh.error_text_from_code.get(v,'#ERROR')
                        if isinstance(v,float) and v.is_integer():v=int(v)
                        if v!='':cells+=1
                        vals.append(str(v))
                    if any(vals):ll.append(str(y+1)+'\t'+'\t'.join(vals).rstrip('\t'))
                tab.update({'rows':ws.nrows,'columns':ws.ncols,'hidden':bool(ws.visibility)})
                w.unload_sheet(i)
            except Exception:failed+=1;tab['unread']=True
            text=tab_lines(n,ll,offset);tab.update({'start':offset,'length':len(text)})
            if text:txt.append(text);offset+=len(text)
    finally:w.release_resources()
    return ''.join(txt),'旧形式の全%dシート。保存済みの値%dセル。行頭は行番号。書式、数式本体、画像内文字は対象外。'%(len(tabs),cells),{'tabs':tabs,'unread':failed},bool(failed)

def u16(b,k):return struct.unpack_from('<H',b,k)[0]
def u32(b,k):return struct.unpack_from('<I',b,k)[0]
def legacy_doc(ole):
    x=ole.get_named_stream("WordDocument")
    if not x:raise Unsupported()
    flags=u16(x,10)
    if flags & 0x8100:raise Protected()
    table=ole.get_named_stream("1Table"if flags&0x200 else "0Table")
    p=32;p+=2+2*u16(x,p);n=u16(x,p);p+=2
    if n<11:raise Unsupported()
    lengths=list(struct.unpack_from('<8I',x,p+3*4));p+=n*4
    if u16(x,p)<34 or not table:raise Unsupported()
    off,size=struct.unpack_from('<II',x,p+2+33*8)
    clx=table[off:off+size];k=0
    while k<len(clx) and clx[k]==1:k+=3+u16(clx,k+1)
    if k>=len(clx) or clx[k]!=2:raise Unsupported()
    n=(u32(clx,k+1)-4)//12;k+=5
    if n<1 or k+12*n+4>len(clx):raise Format()
    raw=bytearray();loss=False
    for i in range(n):
        c0=u32(clx,k+4*i);c1=u32(clx,k+4*i+4)
        ref=u32(clx,k+4*(n+1)+8*i+2)
        packed=bool(ref&0x40000000)
        offset=(ref&0x3fffffff)//(2 if packed else 1)
        rawpart=x[offset:offset+(c1-c0)*(1 if packed else 2)]
        if packed:rawpart=rawpart.decode('cp1252','replace').encode('utf-16-le')
        if len(rawpart)!=2*(c1-c0):loss=True
        raw.extend(rawpart)
    blocks=[];k=0
    for cnt,title in zip(lengths,('本文','脚注','ヘッダー・フッター','補足','コメント','文末脚注','テキスト枠','ヘッダー内の枠')):
        if not cnt:continue
        val=raw[k:k+cnt*2].decode('utf-16-le','replace');k+=cnt*2
        # Keep displayed field results. Omit control characters and embedded fields' instructions.
        val=re.sub(r'\x13[^\x13-\x15]*(?:\x14|\x15)','',val)
        val=val.translate({7:9,11:10,12:10,13:10,30:45})
        val=re.sub(r'[\x00-\x08\x0b-\x1f]', '',val)
        if '\ufffd'in val:loss=True
        blocks.append((title,'WordDocument',val))
    txt,parts=sections(blocks)
    return txt,'旧Wordの文書本文・注記・テキスト枠を文字列の配置情報から抽出。画像や書式は対象外。',{'sections':parts},loss

def legacy_ppt(ole):
    curr=ole.get_named_stream('Current User')
    if curr and u32(curr,12)==0xf3d1c4df:raise Protected()
    stream=ole.get_named_stream('PowerPoint Document')
    if not stream:raise Unsupported()
    def parse(start,end,depth=0):
        if depth>64:raise Format()
        j=start
        while j+8<=end:
            hdr,ty,n=struct.unpack_from('<HHI',stream,j)
            tail=j+8+n
            if tail>end:break
            yield j,ty,n
            if hdr&15==15:yield from parse(j+8,tail,depth+1)
            j=tail
    # Include only text-bearing records (never embed media or extract executable objects).
    txt=[];n=0;metadata=[];pos=0
    for off,rec,lenb in parse(0,len(stream)):
        if rec not in (4000,4008):continue
        source=stream[off+8:off+8+lenb]
        val=source.decode('utf-16-le' if rec==4000 else 'latin-1','replace').replace('\r','\n').replace('\x0b','\n').rstrip('\0')
        if val.strip():
            if n:pos+=1
            metadata.append({'recordOffset':off,'start':pos,'length':len(val)});txt.append(val);pos+=len(val);n+=1
    from binaryppt import active
    try:
        current,slidecount,notecount,orphan=active(stream,curr)
        body,loc=sections(current)
        # Preserve non-current text atoms separately, not as part of the active presentation.
        used={k for _,refs,_ in current for k in refs}
        extra={'sections':loc,'slides':slidecount,'notes':notecount,'unmappedNotes':orphan,
               'unassignedRecords':[[entry['recordOffset'],value] for entry,value in zip(metadata,txt) if entry['recordOffset'] not in used],
               'unassignedScope':'格納されたその他のテキスト。旧版・マスターを含み、現行ページ本文と分離。'}
        return body,'旧PowerPointの現行スライド%d枚・ノート%d件。画像内の文字は対象外。'%(slidecount,notecount),extra,bool(orphan)
    except Exception:
        return '\n'.join(txt),'旧PowerPointの文字列記録を抽出。格納順で、版の重複やマスターを含む可能性あり。ページ対応・画像内文字は未確認。',{'records':metadata},True

def parse(path,fmt):
    with path.open('rb')as f:head=f.read(32)
    if fmt=='excel' and (head.startswith((b'<?xml',b'\xef\xbb\xbf<?xml')) or head.startswith(b'<Workbook')):
        from xmlss import xmlss
        parsed=xmlss(path.read_bytes())
        if parsed:return parsed
    if head.startswith(b'PK'):
        with zipfile.ZipFile(path)as z:
            if any(i.flag_bits&1 for i in z.infolist()):raise Protected()
            if 'xl/workbook.xml' in z.namelist():return excel(z)
            if 'word/document.xml' in z.namelist():return word(z)
            if 'ppt/presentation.xml' in z.namelist():return deck(z)
            raise Unsupported()
    b=path.read_bytes()
    if head.startswith(b'\xd0\xcf'):
        ole=CompDoc(b,logfile=io.StringIO())
        if any(d.name in ('EncryptedPackage','EncryptionInfo','EncryptedSummary') for d in ole.dirlist):raise Protected()
        streams={d.name.casefold()for d in ole.dirlist};
        if 'worddocument' in streams:return legacy_doc(ole)
        if streams & {'workbook','book'}:return old_xls(b)
        if 'powerpoint document' in streams:return legacy_ppt(ole)
        raise Unsupported()
    if head.startswith(b'{\\rtf'):
        t=subprocess.run(['pandoc','--sandbox','--from=rtf','--to=plain','--wrap=none'],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,check=True)
        return t.stdout.decode('utf8'),'RTFの本文と表の文字を抽出。画像内文字や埋込データは対象外。',{'format':'rtf'},False
    if b'<html' in b[:2000].lower() or b'<!doctype html' in b[:2000].lower():
        from lxml import html
        root=html.fromstring(b,parser=html.HTMLParser(no_network=True))
        for e in root.xpath('//script|//style|//head|//noscript'):e.drop_tree()
        body='\n'.join(s for s in root.itertext() if s.strip())
        return body,'HTML形式の本文を静的に抽出。外部要素を取得せず、画像内文字は対象外。',{'format':'html'},'\ufffd'in body
    raise Unsupported()


def extract(path,fmt,expected_sha256=None):
    """Return JSON-serializable parsed text. The caller handles Drive metadata checks."""
    from additional import supplement
    import contextlib,warnings
    path=Path(path)
    if fmt not in ('excel','word','ppt'):raise ValueError('Unsupported Office type')
    rec={'method':fmt,'text':'','status':'error','scope':'文字未取得','error':''}
    try:
        sha=hashlib.sha256()
        with path.open('rb') as f:
            while chunk:=f.read(1024*1024):sha.update(chunk)
        if expected_sha256 and expected_sha256.lower()!=sha.hexdigest():raise Changed()
        with open(os.devnull,'w')as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            text,scope,extra,partial=parse(path,fmt)
            extra.update({'sha256':sha.hexdigest(),'sourceBytes':path.stat().st_size})
            rec.update(text=text,scope=scope,status=('partial' if partial else 'ok') if text.strip() else ('error' if partial else 'empty'),extra=extra)
            if rec['status']=='error':rec['error']='有効な文字情報を確認できず'
            try:supplement(path,rec)
            except Exception:
                if rec['status']=='ok':rec['status']='partial'
                rec['error']='図表等の付属テキストの取得に失敗'
    except Protected:rec['error']='保護された文書のため保留'
    except Unsupported:rec['error']='未対応または内部形式の不一致'
    except Changed:rec.update(status='changed',error='原本の照合値が不一致')
    except Exception:rec['error']='静的な文字の読み取りに失敗'
    return rec

def main():
    import argparse,tempfile
    os.umask(0o077)
    parser=argparse.ArgumentParser(description='手元のOffice複製から表示用テキストを静的に抽出')
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--format',required=True,choices=['word','excel','ppt'])
    parser.add_argument('--sha256')
    args=parser.parse_args()
    target=args.destination
    if not args.source.is_file() or target.exists() or target.is_symlink():
        raise SystemExit('入力と未使用の出力先を確認してください。')
    target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    obj=extract(args.source,args.format,args.sha256)
    with tempfile.TemporaryDirectory(dir=target.parent)as d:
        tmp=Path(d)/'content.tmp'
        with tmp.open('w',encoding='utf-8') as f:
            json.dump(obj,f,ensure_ascii=False,separators=(',',':'))
        if os.name=='nt':os.rename(tmp,target)
        else:os.link(tmp,target)
    print(obj['status'],len(obj['text']))
    return 0 if obj['status'] in {'ok','empty','partial'} else 1

if __name__=='__main__':
    try:sys.exit(main())
    except OSError:sys.exit('入出力を確認してください。')
