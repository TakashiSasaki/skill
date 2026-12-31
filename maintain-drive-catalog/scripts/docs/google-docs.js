/* Run only in a trusted connector orchestration environment.
   No HTTP clients, secrets, permanent paths, or externally hosted scripts.
   Read references/google-docs.md for the input types and persistence contract. */
async function runDocsBatch({tools, rows, persist, intervalMs=250, parallel=4,
                             chunkSize=32, seconds=240}) {
  if(!Array.isArray(rows)||!rows.every(r=>Number.isSafeInteger(r.key)
      &&typeof r.id==='string' && r.id && r.modified!==undefined)
      ||new Set(rows.map(r=>r.key)).size!==rows.length
      ||new Set(rows.map(r=>r.id)).size!==rows.length)
    throw Error('入力台帳の形式・重複を確認してください');
  if(!Number.isInteger(chunkSize)||chunkSize<1||!Number.isInteger(parallel)
      ||parallel<1||!Number.isFinite(intervalMs)||intervalMs<0||!(seconds>0))
    throw Error('バッチ設定を確認してください');
  const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const until=Date.now()+seconds*1000, counts={};
  let next=0, retryAfter=0, attempts=0, throttles=0, committed=0, consecutive=0;
  const extract=([key,id,mod],b)=>{
 let t=b?.modified_time||'',e={key,drive_file_id:id,method:'google-docs',modified:t,text:'',status:'error',scope:'段落本文',error:''};
 if(b?.documentId!==id||!Array.isArray(b.paragraphs))return {...e,error:'文書の照合または段落取得に失敗'};
 const {paragraphs,documentId,created_time,modified_time,title,revisionId,tabId,mtime_source}=b;
 const base=Object.create(null);
 for(const [k,v] of Object.entries(b)){
  if(!/^(paragraphs|authorization|access_token|refresh_token|file_uri|b64_string|download_url|structuredContent)$/i.test(k))base[k]=v;
 }
 const a=[],meta=[];let prevTab,offset=0;
 for(let p of paragraphs){
  if(prevTab&&p.tabId&&prevTab!==p.tabId){a.push('');offset++}
  let {text:txt,...shape}=p;
  const value=typeof txt==='string'?txt:'';
  if(a.length)offset++;
  a.push(value);
  meta.push({...shape,number:meta.length+1,offset,length:value.length});
  prevTab=p.tabId;offset+=value.length;
 }
 const body=a.join('\n');e.text=body;
 e.raw={...base,offsetUnit:'UTF-16',paragraphs:meta};
 if(!t||!mod||Date.parse(t)!==Date.parse(mod)){e.status='changed';e.error='更新時刻が不一致または不明';e.scope='段落本文（台帳との照合保留）'}
 else if(!body.trim()){e.status='empty';e.scope='抽出可能な段落文字なし。図や画像は未確認'}
 else if(b.truncated){e.status='partial';e.scope='コネクタが返した段落まで。画像は対象外'}
 else {e.status='ok';e.scope='取得できた全段落の本文。画像は対象外'}
 return e;
};
  async function reserve(){
    while(true){
      const delay=Math.max(next,retryAfter)-Date.now();
      if(delay<=0){next=Date.now()+intervalMs;return}
      await wait(delay);
    }
  }
  async function fetchOne({key,id,modified}){
    const failure={key,drive_file_id:id,method:'google-docs',status:'error',modified:'',text:'',
                   scope:'取得不可',error:'文書取得に失敗'};
    for(let pass=0;pass<3;pass++){
      await reserve();
      attempts++;
      let msg='';
      try{
        const ans=await tools.mcp__codex_apps__google_drive_get_document_text({document_id:id});
        let doc=ans?.structuredContent;
        if(doc?.documentId&&doc.documentId!==id){
          failure.error='文書IDの不一致';break;
        }
        if(doc?.documentId===id && Array.isArray(doc.paragraphs)){
          if(!doc.modified_time){
            try{
              const res=await tools.mcp__codex_apps__google_drive_get_file_metadata({
                fileId:id,supportsAllDrives:true});
              const m=res?.structuredContent;
              if(m?.id===id&&m.modified_time)
                doc={...doc,modified_time:m.modified_time,mtime_source:'file_metadata'};
            }catch{/* Keep the body in quarantine when the timestamp cannot be verified. */}
          }
          consecutive=0;
          return extract([key,id,modified],doc);
        }
        msg=String(doc?.error_code||'')+' '+String(doc?.error||ans?.content?.[0]?.text||'');
      }catch(err){msg=String(err)}
      // Never emit raw messages. They may contain URLs, identifiers, or excerpts.
      if(/429|rate.?limit|quota|throttl|too many requests/i.test(msg)){
        throttles++;
        failure.error='利用制限';
        intervalMs+=10;
        retryAfter=Math.max(retryAfter,Date.now()+3000*2**pass+Math.random()*500);
      }else if(/permission|not found|forbidden|denied|unauthorized|404|403/i.test(msg)){
        failure.error='取得権限または参照先の確認が必要';break;
      }else if(/too large|size limit|413|payload/i.test(msg)){
        failure.error='文書サイズの上限';break;
      }else if(pass<2)await wait(950*2**pass);
    }
    consecutive++;
    return failure;
  }
  while(committed<rows.length&&Date.now()<until&&consecutive<10){
    const batch=rows.slice(committed,committed+chunkSize);
    const results=[];
    let pos=0;
    const workers=Array.from({length:Math.min(batch.length,parallel)},async()=>{
      while(pos<batch.length){const n=pos++;results[n]=await fetchOne(batch[n])}
    });
    await Promise.all(workers);
    // persist must finish a full, verified write or throw before this pointer advances.
    await persist(results);
    for(const r of results)counts[r.status]=(counts[r.status]||0)+1;
    committed+=results.length;
  }
  return {committed,counts,attempts,throttles,intervalMs};
}
