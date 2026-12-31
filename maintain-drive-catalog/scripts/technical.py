"""Static text and descriptive fields from legacy page-description files. No rendering."""
from __future__ import annotations
import re
from text_formats import decode


def postscript(data):
    """Keep DSC comments and human-readable string operands. Never interpret PostScript."""
    comments=[]
    for line in re.finditer(br'(?m)^%%([a-zA-Z_]\w*):[ \t]?([^\r\n]*)',data):
        text,enc,lossy=decode(line.group(2))
        comments.append([line.group(1).decode('ascii'),text,line.start(),enc,lossy])
    operands=[]
    for m in re.finditer(br'\(((?:[^()\\\x00]|\\.){1,8192})\)[ \t]*(?:[a-zA-Z]*show|[a-zA-Z]{1,4}\b)',data):
        a=m.group(1)
        t,enc,lossy=decode(a)
        operands.append([m.start(),t,enc,lossy])
    txt='\n'.join([t[1] for t in comments if t[0].lower() in ('title','author','subject','keywords')]+[v[1] for v in operands])
    return dict(method='postscript-static',status='partial' if txt.strip() else 'structure',text=txt,
                scope='PostScriptの文書コメント、表示文字列の候補。図形・画像・フォントは未解釈',
                extra=dict(comments=comments,strings=operands),error='')


def dvi(data):
    """Read DVI instruction lengths, strings, page offsets and font names without executing specials."""
    if not data.startswith(b'\xf7'):raise ValueError('DVI preamble not found')
    i=0;head=[];pages=[];fonts=[];specials=[];runs=[];buffer=bytearray();bad=False
    def take(n):
        nonlocal i
        if n<0 or n>len(data)-i:raise ValueError('Invalid instruction length')
        result=data[i:i+n];i+=n
        return result
    def num(n):return int.from_bytes(take(n),'big')
    def flush():
        if buffer:
            runs.append([len(pages),buffer.decode('ascii')]);buffer.clear()
    try:
        while i<len(data):
            p=i;op=num(1)
            if op<=127:
                if 32<=op<127:buffer.append(op)
                else:flush()
                continue
            flush()
            if 128<=op<=131:take(op-127)
            elif op in (132,137):take(8)
            elif 133<=op<=136:take(op-132)
            elif op==139:pages.append(p);take(44)
            elif op in (138,140,141,142,147,152,161,166) or 171<=op<=234:pass
            elif 143<=op<=170:
                for lo in (143,148,153,157,162,167):
                    if lo<=op<=lo+3:take(op-lo+1);break
            elif 235<=op<=238:take(op-234)
            elif 239<=op<=242:
                n=num(op-238);t,enc,lossy=decode(take(n));specials.append([p,t,enc,lossy])
            elif 243<=op<=246:
                key=num(op-242);take(12);k=num(1)+num(1)
                fonts.append([key,*decode(take(k))])
            elif op==247:
                take(13);head=list(decode(take(num(1))))
            elif op==248:take(28)
            elif op==249:break
            else:bad=True;break
    except ValueError:bad=True
    flush()
    text='\n'.join(x[1] for x in runs if len(x[1])>=2)
    return dict(method='dvi-static',status='partial' if text else 'structure',text=text,pages=len(pages),
                scope='DVIの文字コード列のうちASCIIを抽出。和文フォントや特殊命令は未解釈',
                error='命令位置の一部を解釈できず' if bad else '',
                extra=dict(preamble=head,pages=pages,fonts=fonts,specials=specials,ascii_runs=runs))
