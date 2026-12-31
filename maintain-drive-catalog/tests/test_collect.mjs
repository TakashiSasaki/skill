import assert from 'node:assert/strict';
import {collect} from '../scripts/collect.mjs';
const type='application/vnd.google-apps.folder';
const receipts=[];
const calls=[];
const getRoot=async()=>({id:'actual',title:'Root',mime_type:type});
const savePage=async p=>receipts.push(p);
const listPage=async args=>{
  calls.push(args.url);
  if(args.url==='root' && !args.page_token) return {files:[],next_page_token:'private-cursor'};
  if(args.url==='root') {
    assert.equal(args.page_token,'private-cursor');
    return {files:[{id:'child',title:'Child',mime_type:type}]};
  }
  return {files:[{id:'doc',title:'Example',mime_type:'text/plain',modified_time:'2025-06-01T00:00:00Z',download_url:'never-log'}]};
};
const init={getRoot,listPage,savePage,pace:0};
const a=await collect({...init,limit:1});
assert.equal(a.complete,false);
const b=await collect({...init,prior:receipts.slice()});
assert.equal(b.complete,true);
assert.equal(b.processed,2);
assert.equal(calls.length,3);
assert.equal(JSON.stringify(receipts).includes('private-cursor'),false);
assert.equal(JSON.stringify(receipts).includes('never-log'),false);
await assert.rejects(collect({...init,attempts:1,listPage:async()=>({files:[],incompleteSearch:true})}),/incomplete folder/);
await assert.rejects(collect({...init,listPage:async()=>({files:[],next_page_token:'loop'})}),/pagination loop/);
console.log('ok: pagination, resume, skipped transport fields, duplicate cursor, incomplete search');
