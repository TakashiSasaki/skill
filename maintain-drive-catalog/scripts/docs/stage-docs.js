/* Linux shell stage writer for the connector environment, with local verification.
   stage is an existing private absolute directory, dedicated to these records.
   Use only on a trusted runner whose tool inputs are not logged or shared. */
function docsWriter(tools, stage) {
  const encode=s=>{
 const b=new Uint8Array(s.length*3);
 let i=0;
 for(let p=0;p<s.length;p++){
  let c=s.charCodeAt(p);if(c<0x80)b[i++]=c;else if(c<0x800){b[i++]=0xc0|(c>>6);b[i++]=0x80|(c&63)}
  else if(c>=0xd800&&c<=0xdbff&&p+1<s.length&&s.charCodeAt(p+1)>=0xdc00&&s.charCodeAt(p+1)<=0xdfff){c=s.codePointAt(p++);b[i++]=0xf0|(c>>18);b[i++]=0x80|((c>>12)&63);b[i++]=0x80|((c>>6)&63);b[i++]=0x80|(c&63)}
  else {b[i++]=0xe0|(c>>12);b[i++]=0x80|((c>>6)&63);b[i++]=0x80|(c&63)}
 }
 return b.subarray(0,i).toBase64()
};
  async function run(cmd){
    try{
      const r=await tools.exec_command({cmd:'umask 077; '+cmd,workdir:stage,max_output_tokens:40});
      if(r.exit_code!==0)throw Error();
    }catch{throw Error('一時保存に失敗。途中ファイルと完了済みファイルを照合してください。')}
  }
  return async rows=>{
    if(!rows.length||!rows.every(x=>Number.isSafeInteger(x.key)&&x.key>=0))
      throw Error('保存対象が不正です。');
    const name='docs-'+rows[0].key+'-'+rows.length+'.jsonl';
    const buf=encode(rows.map(row=>JSON.stringify(row)).join('\n')+'\n');
    const bytes=buf.length*3/4-(buf.endsWith("==")?2:buf.endsWith("=")?1:0);
    await run("test ! -e "+name+" && test ! -e "+name+".part");
    for(let i=0;i<buf.length;i+=96000){
      const part=buf.slice(i,i+96000);
      await run("base64 -d "+(i?'>>':'>')+" "+name+".part <<'DOCS_CHUNK'\n"+part+"\nDOCS_CHUNK\n");
    }
    await run("test $(wc -c < "+name+".part) -eq "+bytes+
       " && test $(wc -l < "+name+".part) -eq "+rows.length+
       " && test ! -e "+name+" && mv "+name+".part "+name);
  };
}
