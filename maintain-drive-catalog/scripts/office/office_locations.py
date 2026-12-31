"""Navigation for text assembled by native.mjs and office_extract.py.

All starts and lengths refer to Python Unicode code points in the saved text.
Only structured entries are used, so a header copied into a cell or paragraph
does not introduce an additional location. No files or network are accessed.
"""
from __future__ import annotations

from collections import Counter
import math
import re

METHODS = frozenset(('google-sheet', 'google-slide', 'excel', 'word', 'ppt'))


def _accepted_ocr(extra):
    """Use only OCR blocks actually appended to the reading text."""
    for page in extra.get('supplementalOCR') or ():
        if page.get('status') == 'ocr' and page.get('text'):
            yield 'スライド '+str(page['slide'])+'・日本語OCR（未校正）', page
    data = extra.get('embeddedOCR') or {}
    first = {}
    for link in data.get('locations') or ():
        first.setdefault(link['object'], link['section'])
    for i, item in enumerate(data.get('result') or ()):
        if item.get('status') == 'ocr' and item.get('text') and i in first:
            yield first[i]+'・埋込画像の日本語OCR（未校正）', item


def _confidence(obj):
    n = obj.get('confidence')
    if type(n) in (int, float) and 0 <= n <= 100 and math.isfinite(n):
        return n
    return None


def ocr_score(obj):
    """Mean of available confidence scores, one vote per accepted page or image."""
    items = _accepted_ocr(obj.get('extra') or {})
    scores = [n for _, item in items if (n := _confidence(item)) is not None]
    return round(sum(scores)/len(scores), 1) if scores else None


def _ocr_entries(extra, text):
    cursor = 0
    for title, item in _accepted_ocr(extra):
        header = '【'+title+'】\n'
        start = text.find(header, cursor)
        if start < 0 or not text.startswith(item['text'], start+len(header)):
            continue
        cursor = start+len(header)+len(item['text'])
        yield title, 'image-ocr', start, cursor-start, _confidence(item), 'OCR'


def _sheet_label(i, title, chart=False):
    # Avoid multiline or bidirectional UI labels; exact names stay in metadata.
    clean = re.sub(r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]+', ' ', title)
    clean = ' '.join(clean.split())
    if len(clean) > 64:
        clean = clean[:63]+'…'
    return ('グラフシート ' if chart else 'シート ')+str(i)+(f'　{clean}' if clean else '')


def _has_rows(tab):
    return any(v is not None and v != ''
               for part in tab.get('ranges', ()) for row in part.get('values', ()) for v in row)


def _tab_end(tab, start):
    # Slow path only for ambiguous headers appearing in multiline cell values.
    end = start
    for part in tab.get('ranges', ()):
        for n, row in enumerate(part.get('values', ()), part.get('row', 1)):
            if not any(v is not None and v != '' for v in row):
                continue
            if end != start:
                end += 1
            end += len(str(n))+len(row)+sum(len(str(v)) for v in row if v is not None)
    return end


def _native_sheets(extra, text):
    tabs = extra.get('tabs') or ()
    blocks = []
    for chart in (False, True):
        for i, tab in enumerate(tabs, 1):
            title = tab.get('properties', {}).get('title', '')
            if chart:
                if not any(q.get('title') or q.get('subtitle') for q in tab.get('chartMeta', ())):
                    continue
                header = '【グラフシート】'+title+'\n'
            elif _has_rows(tab):
                header = '【シート】'+title+'\n'
            else:
                continue
            blocks.append((_sheet_label(i, title, chart), tab, header, chart))
    cursor = 0
    # A well-formed block starts at the beginning or after exactly two line breaks.
    ambiguous = text.count('【シート】')+text.count('【グラフシート】') != len(blocks)
    for j, (label, tab, header, chart) in enumerate(blocks):
        if text.startswith('\n\n', cursor):
            cursor += 2
        if not text.startswith(header, cursor):
            return
        if j+1 == len(blocks):
            end = len(text)
        else:
            marker = '\n\n'+blocks[j+1][2]
            if not ambiguous:
                end = text.find(marker, cursor+len(header))
            elif chart:
                labels = (s for q in tab['chartMeta'] for s in (q.get('title'), q.get('subtitle')) if s)
                end = cursor+len(header)+len('\n'.join(labels))
            else:
                end = _tab_end(tab, cursor+len(header))
            if end < 0 or not text.startswith(marker, end):
                return
        yield label, 'google-sheet', cursor, end-cursor, None, 'グラフシート' if chart else 'シート'
        cursor = end


def _runs(area):
    return ''.join((item.get('textRun') or item.get('autoText') or {}).get('content', '')
                   for item in (area or {}).get('textElements', ()))


def _elements(items):
    parts = []
    for element in items or ():
        if 'shape' in element:
            part = _runs(element['shape'].get('text'))
        elif 'table' in element:
            part = '\n'.join('\t'.join(_runs(c.get('text')).removesuffix('\n')
                                       for c in r.get('tableCells', ()))
                             for r in element['table'].get('tableRows', ()))
        elif 'elementGroup' in element:
            part = _elements(element['elementGroup'].get('children'))
        else:
            part = element.get('wordArt', {}).get('renderedText', '')
        if part and part.strip(' \t\n\r\v\f\ufeff').strip():
            parts.append(part)
    return '\n'.join(parts)


def _native_pages(extra, text):
    cursor = 0
    for i, page in enumerate(extra.get('pages') or (), 1):
        main = _elements(page.get('pageElements'))
        note_page = page.get('slideProperties', {}).get('notesPage', {})
        notes = _elements(note_page.get('pageElements'))
        if not main and not notes:
            continue
        if cursor:
            cursor += 2
        title = 'スライド '+str(i)
        section = '【'+title+'】\n'+main
        if not text.startswith(section, cursor):
            return
        yield title, 'google-slide', cursor, len(section), None, 'スライド'
        cursor += len(section)
        if notes:
            cursor += 1
            value = '【発表者ノート】\n'+notes
            if not text.startswith(value, cursor):
                return
            yield title+' 発表者ノート', 'google-slide', cursor, len(value), None, '発表者ノート'
            cursor += len(value)


def _span(part, size, base=0):
    pos, n = part.get('start'), part.get('length')
    if type(pos) is int and type(n) is int and type(base) is int and base >= 0 and pos >= 0 and n > 0:
        if base+pos+n <= size:
            return base+pos, base+pos+n
    return None


def _office_blocks(extra, text, method):
    for i, tab in enumerate(extra.get('tabs') or (), 1):
        span = _span(tab, len(text))
        title = tab.get('name', '')
        label = _sheet_label(i, title)
        if span:
            begin, end = span
            if text.startswith('\n\n', begin):
                begin += 2
            header = '【シート】'+title+'\n'
            if text.startswith(header, begin) and end >= begin+len(header):
                yield label, method, begin, end-begin, None, 'シート'
        for part in tab.get('objects') or ():
            span = _span(part, len(text), tab.get('objectsStart'))
            if span:
                yield _section(text, method, part, span, label+' ', '図形・セル注記')
    for part in extra.get('sections') or ():
        span = _span(part, len(text))
        if not span:
            continue
        label = part.get('label') or '本文'
        if method == 'ppt':
            category = '発表者ノート' if '発表者ノート' in label else '図表・注記' if '図表・注記' in label else 'スライド'
        else:
            category = '本文' if label == '本文' else '文書内の注記等'
        yield _section(text, method, part, span, '', category)
    for part in extra.get('additionalParts') or ():
        span = _span(part, len(text))
        if not span:
            continue
        begin, end = span
        start = text.rfind('【', max(0, begin-512), begin)
        category = 'コメント' if 'comment' in part.get('part', '').lower() else '図表内の文字'
        label = category
        if start >= 0 and text.endswith(category+'】\n', start, begin):
            label = text[start+1:begin-2]
            begin = start
        yield label, method, begin, end-begin, None, category
    if extra.get('format') in ('html', 'rtf'):
        yield '本文', method, 0, len(text), None, '本文'


def _section(text, method, item, span, prefix, category):
    begin, end = span
    label = item.get('label') or category
    header = '【'+label+'】\n'
    if begin >= len(header) and text.endswith(header, begin-len(header), begin):
        begin -= len(header)
    return prefix+label, method, begin, end-begin, None, category


def locations(obj, text):
    """Yield ordered (label, method, start, length, score, detail) rows for the body."""
    if not text:
        return
    extra = obj.get('extra') or {}
    method = obj.get('method')
    if method not in METHODS:
        return
    if method == 'google-sheet':
        yield from _native_sheets(extra, text)
        return
    if method == 'google-slide':
        rows = list(_native_pages(extra, text))
    else:
        rows = list(_office_blocks(extra, text, method))
    rows.extend(_ocr_entries(extra, text))
    # Repeated charts can share the same visible label.
    counts = Counter()
    previous = 0
    for label, kind, start, length, score, detail in sorted(rows, key=lambda item: item[2]):
        if start < previous or not 0 < length <= len(text)-start:
            continue
        counts[label] += 1
        suffix = '' if counts[label] == 1 else ' ('+str(counts[label])+')'
        yield label+suffix, kind, start, length, score, detail
        previous = start+length
