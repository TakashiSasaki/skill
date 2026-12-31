#!/usr/bin/env python3
"""Accept one verified extraction or local input, never fetch over a network."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
from body_store import stamp,dumps,iso_match,STATES
from inventory import normalize,guard_envelope,plan_row,suffix
from classify_format import fmt
from text_formats import archive,parse_bytes

def bind(metadata,data):
    """Associate the result with provider-confirmed ID/version; retain the embedded response."""
    guard_envelope(metadata)
    m=normalize(metadata)
    if m['kind']!='file':raise ValueError('A file is required')
    record=dict(data)
    if record.get("key") is None:record.pop("key",None)
    guard_envelope({k:v for k,v in record.items() if k not in ('text','source_text','extra','raw')})
    if not record.get('method') or record.get('status') not in STATES:raise ValueError('Missing extraction method/state')
    for ident in [record.get('drive_file_id'),record.get('id'),(record.get('raw') or {}).get('documentId'),
                  (record.get('metadata') or {}).get('id')]:
        if ident is not None and ident!=m['id']:raise ValueError('Mismatched file ID')
    record['drive_file_id']=m['id']
    if record.get('modified') and not iso_match(record['modified'],m['mt']):
        record['status']='changed'
        record['version_note']='取得元と抽出時の更新時刻が不一致'
    if not record.get('modified'):record['modified']=m['mt']
    record.setdefault('collected_at',stamp())
    record.setdefault('input','provider')
    record['acquisition_metadata']=metadata
    return record


def extract_file(path,metadata,mode='auto',ocr_lang='jpn',ocr_pages='first'):
    guard_envelope(metadata)
    m=normalize(metadata)
    ext=suffix(m['name']);code=fmt(ext,m['mime'])
    if m['kind']!='file' or plan_row(m['name'],code,m['size'])[0]=='restricted':
        raise ValueError('Not eligible for automatic text acquisition')
    if path.is_symlink() or not path.is_file():raise ValueError('Provide a private ordinary input file')
    # Check the bytes before dispatch. Do not accept arbitrary executable file types.
    h=hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda:f.read(1048576),b''):h.update(part)
    digest=h.hexdigest()
    size=path.stat().st_size
    mismatch=(m['size'] is not None and size!=m['size']) or (metadata.get('sha256Checksum') and metadata['sha256Checksum'].casefold()!=digest)
    if mode=='auto':mode=code
    if ext in ('eps','dvi','ps'):
        if size>64_000_000:raise ValueError('Use a bounded static parser for larger documents')
        from technical import postscript,dvi
        result=(dvi if ext=='dvi' else postscript)(path.read_bytes())
    elif mode=='pdf':
        sys.path.insert(0,str(Path(__file__).resolve().parent/'pdf'))
        from extract_pdf import extract,Reader
        reader=Reader(lang=ocr_lang)
        try:result=extract(path,mode=ocr_pages,reader=reader)
        finally:reader.close()
    elif mode in ('word','excel','ppt'):
        sys.path.insert(0,str(Path(__file__).resolve().parent/'office'))
        from office_extract import extract
        result=extract(path,mode,expected_sha256=digest)
    elif mode=='image':
        from picture import read_image
        result=read_image(path,ocr_lang)
    elif mode=='zip':
        if size>128_000_000:raise ValueError('Use a bounded streaming archive reader for large inputs')
        result=archive(path.read_bytes())
    elif mode in ('text','code','data') and (ext in
           'txt csv tsv md markdown rst tex bib xml json jsonl html htm xhtml log yml yaml ipynb eml mhtml mht py c h cpp java ts js sql css'.split()
           or m['mime'].startswith('text/') or m['mime'] in ('application/json','message/rfc822')):
        if size>192_000_000:raise ValueError('Use a streaming reader for large inputs')
        result=parse_bytes(path.read_bytes(),ext,m['mime'])
    else:raise ValueError('Unsupported file type. Use the correct native or static adapter.')
    result.update(sha256=digest,bytes=size)
    if mismatch:
        result.update(status='changed',version_note='受信サイズまたはチェックサム不一致。照合保留')
    return bind(metadata,result)


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--metadata',type=Path,required=True,help='One sanitized provider file object with ID and modified time')
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--input',type=Path,help='Private temporary file supplied by the user or the authenticated reader')
    g.add_argument('--result',type=Path,help='A verified extraction object with text, structure and scope')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lang',default='jpn')
    p.add_argument('--ocr',choices=['none','first','all'],default='first')
    a=p.parse_args()
    if a.out.exists():raise FileExistsError('Choose a new output')
    meta=json.loads(a.metadata.read_text(encoding='utf-8-sig'))
    if a.result:record=bind(meta,json.loads(a.result.read_text(encoding='utf-8-sig')))
    else:record=extract_file(a.input,meta,ocr_lang=a.lang,ocr_pages=a.ocr)
    with a.out.open('x',encoding='utf8',newline='\n') as f:f.write(dumps(record)+'\n')
    print(dumps({'status':record['status'],'characters':len(record.get('text') or '')}))


if __name__=='__main__':
    try:main()
    except Exception as e:
        print('prepare: '+type(e).__name__,file=sys.stderr)
        raise SystemExit(2)
