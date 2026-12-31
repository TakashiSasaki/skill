/** Read-only My Drive walk. Supply adapter functions from the host, never credentials in prompts.
 * getRoot() returns the actual folder object. listPage({url,page_size,page_token}) returns
 * {files,next_page_token?}. savePage(packet) must durably save one object as one line.
 * Pass receipts from the same interrupted run via prior. Tokens are transient, not logged.
 */
const FOLDER = 'application/vnd.google-apps.folder';
function validID(value) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9_-]{1,250}$/.test(value)) throw Error('unknown item identifier');
  return value;
}
function clean(v) {
  if (Array.isArray(v)) return v.map(clean);
  if (!v || typeof v !== 'object') return v;
  const data = Object.create(null);
  for (const [k,x] of Object.entries(v)) {
    if (/^(authorization|access_?token|refresh_?token|cookie|set-cookie|page_?token|next_?page_?token|file_uri|download_?url|b64_string|private_key|client_secret|id_token)$/i.test(k)) continue;
    data[k]=clean(x);
  }
  return data;
}
export async function collect({getRoot, listPage, savePage, prior = [], limit = Infinity, pace = 300, attempts = 4,
                               delay = ms=>new Promise(ok=>setTimeout(ok,ms))}) {
  const root=clean(await getRoot());
  const top=validID(root.id);
  if (top==='root' || (root.mime_type || root.mimeType)!==FOLDER) throw Error('real root ID required');
  const finished=new Set(), batch=new Map();
  let queued=[top], heads=0, attempt=0;
  for (const p of prior) {
    if (p.root_id!==top) throw Error('root mismatch');
    if (p.packet==='folder') {
      const id=validID(p.folder_id);
      const list=batch.get(id)||[];
      list.push(p);
      batch.set(id,list);
    }
  }
  await savePage({packet:'root',root_id:top,observed_at:new Date().toISOString(),item:root});
  while (queued.length && heads<limit) {
    const id=queued.shift();
    if (finished.has(id)) continue;
    const latest=batch.get(id)||[];
    const priorLast=latest.at(-1);
    let pages=[];
    if (priorLast?.last) {
      pages=latest.filter(x=>x.attempt===priorLast.attempt);
      if(pages.length!==priorLast.page || !pages.every((x,i)=>x.page===i+1)) pages=[];
    }
    if (!pages.length) {
      attempt++;
      const run=new Date().toISOString()+'-'+attempt;
      let token=null;
      const tokens=new Set();
      do {
        let result;
        for (let i=0;i<attempts;i++) {
          await delay(pace);
          try {
            const args={url:id===top?'root':'https://drive.google.com/drive/folders/'+id,page_size:1000};
            if (token) args.page_token=token;
            result=await listPage(args);
            if (!Array.isArray(result?.files) || result.incompleteSearch || result.incomplete_search) throw Error('incomplete page');
            break;
          } catch(e) {
            if(i+1===attempts) throw Error('incomplete folder; resume with receipts');
            await delay(1500*(2**i));
          }
        }
        token=result.next_page_token || result.nextPageToken || null;
        if (token && tokens.has(token)) throw Error('pagination loop');
        if(token) tokens.add(token);
        const slice=clean(result);
        const page={packet:'folder',root_id:top,folder_id:id,attempt:run,page:pages.length+1,last:!token,
                    observed_at:new Date().toISOString(),payload:slice};
        await savePage(page);
        pages.push(page);
      } while(token);
      heads++;
    }
    finished.add(id);
    for (const page of pages) {
      for (const file of page.payload.files) {
        if (file.trashed || file.drive_id || file.driveId) throw Error('unexpected item outside root');
        if ((file.mime_type||file.mimeType)===FOLDER) queued.push(validID(file.id));
      }
    }
  }
  const result={packet:'checkpoint',root_id:top,observed_at:new Date().toISOString(),complete:queued.length===0,
                processed:finished.size,remaining:queued.length};
  await savePage(result);
  return result;
}
