from lxml import etree as ET
def xmlss(b):
    root=ET.fromstring(b,parser=ET.XMLParser(load_dtd=False,no_network=True,resolve_entities=False))
    if root.getroottree().docinfo.doctype or root.tag!='{urn:schemas-microsoft-com:office:spreadsheet}Workbook':return None
    ns='{urn:schemas-microsoft-com:office:spreadsheet}'
    tabs=[];out=[];total=0;offset=0;missing=0
    for ws in root.findall('./{*}Worksheet'):
        title=ws.get(ns+'Name','');lines=[];rn=0;formula=[]
        for r in ws.findall('./{*}Table/{*}Row'):
            rn=int(r.get(ns+'Index',rn+1));ci=0;vals=[]
            for c in r.findall('./{*}Cell'):
                ci=int(c.get(ns+'Index',ci+1));v=c.find('./{*}Data')
                if c.get(ns+'Formula'):
                    formula.append([rn,ci,c.get(ns+'Formula')])
                    if v is None:missing+=1
                if v is not None:
                    value=''.join(v.itertext())
                    if value:
                        if ci<=512:
                            vals.extend(['']*(ci-len(vals)))
                            vals[ci-1]=value
                        else:vals.append('【列'+str(ci)+'】'+value)
                        total+=1
                ci+=int(c.get(ns+'MergeAcross',0))
            if vals:lines.append(str(rn)+'\t'+'\t'.join(vals))
        body=('\n\n' if out else '')+'【シート】'+title+'\n'+'\n'.join(lines) if lines else ''
        if body:out.append(body)
        tabs.append(dict(name=title,start=offset,length=len(body),formulas=formula));offset+=len(body)
    if not tabs:return None
    return ''.join(out),'Excel XML形式の全%dシート、保存済み%dセル。行頭は行番号。表示書式は対象外。'%(len(tabs),total),{'tabs':tabs,'uncached':missing},bool(missing)
