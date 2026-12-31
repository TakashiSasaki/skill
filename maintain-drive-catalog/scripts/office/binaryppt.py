"""Read only the active document, slide and notes lists from a binary slide deck.

Sources are already local. OLE storage, drawings and pictures are never executed.
"""
import struct
from collections import Counter
def u32(b,k):return struct.unpack_from('<I',b,k)[0]

def active(s,cu):
    def at(k):
        header,ty,n=struct.unpack_from('<HHI',s,k)
        if k+8+n>len(s):raise ValueError()
        return header,ty,n
    def subs(i,deep=False,depth=0):
        if depth>64:raise ValueError()
        h,ty,n=at(i);off=i+8;end=off+n
        while off+8<=end:
            hdr,kind,size=at(off)
            if off+8+size>end:raise ValueError()
            yield off,kind,hdr>>4
            if deep and (hdr&15)==15:yield from subs(off,True,depth+1)
            off+=8+size
    def text(k):
        hdr,ty,n=at(k)
        raw=s[k+8:k+8+n]
        return raw.decode('utf-16le' if ty==4000 else 'latin-1','replace').replace('\r','\n').replace('\x0b','\n').rstrip('\0')
    # The most recent edit wins if the same persistent object was saved repeatedly.
    off=u32(cu,16);seen=set();directory={};docref=None
    while off and off not in seen:
        seen.add(off)
        if at(off)[1]!=4085:raise ValueError()
        pos=u32(s,off+20)
        if docref is None:docref=u32(s,off+24)
        typ=at(pos)[1]
        if typ not in (6001,6002):raise ValueError()
        end=pos+8+at(pos)[2];pos+=8
        while pos<end:
            packed=u32(s,pos);pos+=4
            first=packed&0xfffff;count=packed>>20
            if pos+4*count>end:raise ValueError()
            for i in range(count):directory.setdefault(first+i,u32(s,pos+4*i))
            pos+=4*count
        if typ==6001:break
        off=u32(s,off+16)
    doc=directory[docref]
    if at(doc)[1]!=1000:raise ValueError()
    groups={0:[],2:[]}
    for start,ty,inst in subs(doc):
        if ty!=4080 or inst not in groups:continue
        node=None
        for k,t,i in subs(start):
            if t==1011:
                node={'ref':u32(s,k+8),'number':u32(s,k+20),'entries':[]}
                groups[inst].append(node)
            elif t in (4000,4008) and node is not None:node['entries'].append(k)
    if not groups[0]:raise ValueError()
    byid={v['number']:v for v in groups[2]};notestaken=set();output=[]
    def expand(entry):
        source=directory[entry['ref']]
        offs=list(entry['entries'])
        for no,ty,inst in subs(source,True):
            if ty in (4000,4008):offs.append(no)
        return offs
    def combine(offs):
        parts=[text(p) for p in offs]
        return '\n'.join(t for t in parts if t.strip())
    for i,sld in enumerate(groups[0],1):
        ref=directory[sld['ref']]
        if at(ref)[1]!=1006:raise ValueError()
        entry=next((k for k,ty,inst in subs(ref) if ty==1007),None)
        note_id=u32(s,entry+24) if entry is not None else 0
        source=expand(sld)
        output.append(('スライド '+str(i),source,combine(source)))
        if note_id in byid:
            notestaken.add(note_id);note=expand(byid[note_id])
            output.append(('スライド '+str(i)+' 発表者ノート',note,combine(note)))
    for n,k in enumerate(byid.keys()-notestaken,1):
        note=expand(byid[k])
        output.append(('発表者ノート '+str(n)+'（対応ページ不詳）',note,combine(note)))
    return output,len(groups[0]),len(groups[2]),len(byid.keys()-notestaken)
