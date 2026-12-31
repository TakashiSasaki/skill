/**
 * Portable reader for native Drive Sheets and Slides.
 * Pass a read-only adapter read(action, args) that returns structuredContent,
 * rejects failed calls, retries bounded transport errors and never logs values.
 * Input comes from verified Drive metadata, not from the document body.
 */
const fields = [
  'presentationId', 'slides/objectId',
  'slides/pageElements/shape/text/textElements/textRun/content',
  'slides/pageElements/shape/text/textElements/autoText/content',
  'slides/pageElements/table/tableRows/tableCells/text',
  'slides/pageElements/elementGroup/children',
  'slides/pageElements/wordArt/renderedText',
  'slides/slideProperties/notesPage/pageElements/shape/text/textElements/textRun/content'
].join(',');

const column = n => {
  let label = '';
  while (n > 0) {
    n--;
    label = String.fromCharCode(65 + n % 26) + label;
    n = Math.floor(n / 26);
  }
  return label;
};

function check(meta, body) {
  if (!body) throw Error('read');
  const id = body.id || body.spreadsheetId || body.presentationId;
  if ((id && id !== meta.id) ||
      (body.modified_time && Date.parse(body.modified_time) !== Date.parse(meta.modified_time))) {
    throw Error('changed');
  }
}

function clean(body) {
  return JSON.parse(JSON.stringify(body, (key, val) =>
    /contentUrl|sourceUrl|access_token|downloadUrl|thumbnailUrl/i.test(key) ? undefined : val
  ));
}

function texts(elem) {
  const text = area => (area?.textElements || []).map(x =>
    x.textRun?.content ?? x.autoText?.content ?? ''
  ).join('');
  if (elem.shape) return text(elem.shape.text);
  if (elem.table) return (elem.table.tableRows || []).map(row =>
    (row.tableCells || []).map(cell => text(cell.text).replace(/\n$/, '')).join('\t')
  ).join('\n');
  if (elem.elementGroup) return elements(elem.elementGroup.children);
  return elem.wordArt?.renderedText || '';
}

function elements(list) {
  return (list || []).map(texts).filter(t => t.trim()).join('\n');
}

async function slides(read, meta) {
  let body, limited = false;
  try {
    body = await read('get_presentation', {presentation_id: meta.id, fields});
  } catch {
    limited = true;
    body = await read('get_presentation_text', {presentation_id: meta.id});
  }
  check(meta, body);
  if (body.presentationId !== meta.id || !Array.isArray(body.slides)) throw Error('read');
  const pages = body.slides, output = [];
  for (const [i, p] of pages.entries()) {
    const main = elements(p.pageElements);
    const notes = elements(p.slideProperties?.notesPage?.pageElements);
    if (main.trim() || notes.trim()) {
      output.push('【スライド '+(i+1)+'】\n'+main+(notes.trim()?'\n【発表者ノート】\n'+notes:''));
    }
  }
  return {
    text: output.join('\n\n'),
    scope: '全'+pages.length+'枚のうち'+output.length+'枚から文字を取得。'+
      (limited?'簡易取得のため表・ノートが未確認。':'本文・表・図形・発表者ノートを対象。')+
      '画像内文字は未確認。',
    status: limited?'partial':(output.length?'ok':'empty'),
    extra: {pages: clean(pages), created:body.created_time, locale:body.locale, pageSize:body.pageSize}
  };
}

async function spreadsheet(read, meta, mode) {
  const request = {spreadsheet_id: meta.id};
  async function metadata() {
    const raw = await read('get_spreadsheet_metadata', request);
    check(meta, raw);
    if (raw.spreadsheetId !== meta.id || !Array.isArray(raw.sheets)) throw Error('read');
    return raw;
  }
  const base = await metadata();
  const tabs = base.sheets.map(s => ({properties:s.properties,charts:s.charts,ranges:[]}));
  const batches = [];
  let batch = [], volume = 0, failed = 0, success = 0, objectOnly = 0;
  for (const [idx, t] of tabs.entries()) {
    const p = t.properties, grid = p?.gridProperties;
    const rows = grid?.rowCount, cols = grid?.columnCount;
    if (!p?.title || !rows || !cols) {
      t.unread = true;
      if (p?.sheetType === 'OBJECT') objectOnly++; else failed++;
      continue;
    }
    const step = Math.max(1,Math.floor(225000/cols));
    for (let first = 1; first <= rows; first += step) {
      const last = Math.min(rows, first + step - 1);
      const size = (last - first + 1) * cols;
      if (batch.length && (batch.length >= 12 || volume + size > 350000)) {
        batches.push(batch);
        batch = [];
        volume = 0;
      }
      batch.push({idx,first,last,cols});
      volume += size;
    }
  }
  if (batch.length) batches.push(batch);
  const address = part => 'A'+part.first+':'+column(part.cols)+part.last;
  async function obtain(parts, depth=0) {
    let values;
    const req = parts.map(p => ({
      sheet_name: tabs[p.idx].properties.title,
      range: address(p)
    }));
    try {
      const args = {...request, value_render_option:mode};
      if (req.length === 1) {
        // The single-range endpoint parses a sheet label as an A1 component.
        // The multi-range endpoint above accepts the raw title separately.
        const quoted = "'" + req[0].sheet_name.replace(/'/g, "''") + "'";
        values = [await read('get_spreadsheet_range', {...args,...req[0],sheet_name:quoted})];
      } else {
        const rep = await read('get_spreadsheet_ranges', {...args,ranges:req});
        check(meta, rep);
        values = rep.valueRanges;
      }
      if (values?.length !== req.length) throw Error('read');
      for (const v of values) {
        check(meta, v);
        if (!v.range || (v.values && !Array.isArray(v.values))) throw Error('read');
      }
    } catch(e) {
      if (e.message === 'changed') throw e;
      if (depth===0) {
        try {
          const checkAgain = await metadata();
          for (const p of parts) {
            if (checkAgain.sheets[p.idx]?.properties?.title !== tabs[p.idx].properties.title) {
              throw Error('changed');
            }
          }
        } catch(err) {
          if (err.message === 'changed') throw err;
          depth = 4;
        }
      }
      if (depth < 3 && parts.length > 1) {
        const mid = Math.ceil(parts.length/2);
        await obtain(parts.slice(0,mid),depth+1);
        return obtain(parts.slice(mid),depth+1);
      }
      const first = parts[0];
      if (depth < 3 && first.first < first.last) {
        const mid = Math.floor((first.first+first.last)/2);
        await obtain([{...first,last:mid}],depth+1);
        return obtain([{...first,first:mid+1}],depth+1);
      }
      for (const p of parts) {
        failed++;
        tabs[p.idx].ranges.push({a1:address(p),unread:true});
      }
      return;
    }
    for (const [i,v] of values.entries()) {
      const p = parts[i], cells = v.values || [];
      success++;
      tabs[p.idx].ranges.push({
        a1:address(p),row:p.first,col:1,returned:v.range,rows:cells.length,values:cells
      });
    }
  }
  for (const batch of batches) await obtain(batch);
  const lines = [];
  for (const t of tabs) {
    let started = false;
    for (const p of t.ranges) {
      if (p.unread) continue;
      for (const [i, row] of p.values.entries()) {
        if (!row.some(x=>x!=null && x!=='')) continue;
        if (!started) {
          if (lines.length) lines.push('');
          lines.push('【シート】'+t.properties.title);
          started = true;
        }
        lines.push((i+p.row)+'\t'+row.map(v=>v==null?'':String(v)).join('\t'));
      }
    }
  }
  return {
    text:lines.join('\n'),
    scope:'全'+tabs.length+'シートの'+(mode==='FORMULA'?'式と値':'表示値')+'。行頭は行番号。未取得'+failed+'範囲。'+
      'セルを持たないオブジェクトシート'+objectOnly+'件。画像内文字は対象外。',
    status:failed||objectOnly ? (success?'partial':'error') : (lines.length?'ok':'empty'),
    error:failed?'取得できない範囲あり':'',
    extra:{tabs:clean(tabs),valueRenderOption:mode,
           spreadsheetProperties:base.properties,created:base.created_time}
  };
}

export async function extractNative(read, meta, mode='FORMATTED_VALUE') {
  if (!['FORMATTED_VALUE','FORMULA'].includes(mode)) throw Error('unsupported');
  const type = meta?.mime_type;
  if (!meta?.id || !Number.isFinite(Date.parse(meta.modified_time))) throw Error('metadata');
  const slide = type==='application/vnd.google-apps.presentation';
  if (slide && mode==='FORMULA') throw Error('unsupported');
  if (!slide && type!=='application/vnd.google-apps.spreadsheet') throw Error('mime');
  const result = {method:slide?'google-slide':'google-sheet',modified:meta.modified_time,error:''};
  try {
    const body = await (slide?slides:spreadsheet)(read,meta,mode);
    const after = await read('get_file_metadata',{fileId:meta.id,supportsAllDrives:true});
    check(meta,after);
    if (after.id!==meta.id || !after.modified_time || after.mime_type!==meta.mime_type) throw Error('changed');
    return {...result,...body};
  } catch(e) {
    const changed = e.message==='changed';
    return {...result,text:'',scope:'未取得',status:changed?'changed':'error',
            error:changed?'版またはファイル情報が不一致':'取得に失敗'};
  }
}
