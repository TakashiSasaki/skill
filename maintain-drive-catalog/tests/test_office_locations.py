"""Synthetic tests. Run with python -B -m unittest test_office_locations."""
import unittest

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from office.office_locations import locations, ocr_score


def sheet(name, values):
    return {'properties': {'title': name}, 'ranges': [{'row': 1, 'values': values}]}


def runs(value):
    return {'textElements': [{'textRun': {'content': value}}]}


def shape(value):
    return {'shape': {'text': runs(value)}}


class TestLocations(unittest.TestCase):
    def check_parts(self, obj, text, parts):
        result = list(locations(obj, text))
        self.assertEqual(len(result), len(parts))
        cursor = 0
        for loc, part in zip(result, parts):
            label, method, start, n, score, detail = loc
            self.assertTrue(label and method)
            self.assertTrue(detail is None or isinstance(detail, str))
            self.assertGreater(n, 0)
            self.assertGreaterEqual(start, cursor)
            self.assertFalse(text[cursor:start].strip())
            self.assertEqual(text[start:start+n], part)
            self.assertEqual(n, len(part))
            self.assertTrue(score is None or 0 <= score <= 100)
            cursor = start+n
        self.assertFalse(text[cursor:].strip())
        return result

    def test_sheets_keep_original_numbers_and_ignore_lookalike_headers_in_cells(self):
        value = '𠮷\n\n【シート】別表\n2\t紛らわしい表記'
        first = sheet('例', [[value, 0, False]])
        empty = sheet('空欄', [[None, '']])
        chart = {'properties': {'title': 'グラフ'}, 'chartMeta': [{'title': '見出し'}]}
        last = sheet('別表', [[], [None, '🍏']])
        obj = {'method': 'google-sheet', 'extra': {'tabs': [first, empty, chart, last]}}
        parts = ['【シート】例\n1\t'+value+'\t0\tfalse',
                 '【シート】別表\n2\t\t🍏', '【グラフシート】グラフ\n見出し']
        records = self.check_parts(obj, '\n\n'.join(parts), parts)
        self.assertEqual([r[0] for r in records], ['シート 1　例', 'シート 4　別表', 'グラフシート 3　グラフ'])
        self.assertEqual(records[1][2], len(parts[0])+2)

    def test_slides_and_notes_preserve_groups_and_code_points(self):
        fake = '🚀\n\n【スライド 2】\n本文中の表記'
        table = {'table': {'tableRows': [{'tableCells': [{'text': runs('甲\n')}, {'text': runs('乙\n')}]}]}}
        group = {'elementGroup': {'children': [shape(fake), table]}}
        page = {'pageElements': [group, {'wordArt': {'renderedText': '図'}}],
                'slideProperties': {'notesPage': {'pageElements': [shape('補足')]}}}
        obj = {'method': 'google-slide', 'extra': {'pages': [page, {}, {'pageElements': [shape('結論')]}]}}
        sections = ['【スライド 1】\n'+fake+'\n甲\t乙\n図', '【発表者ノート】\n補足', '【スライド 3】\n結論']
        records = self.check_parts(obj, sections[0]+'\n'+sections[1]+'\n\n'+sections[2], sections)
        self.assertEqual([row[5] for row in records], ['スライド', '発表者ノート', 'スライド'])
        self.assertEqual(records[-1][0], 'スライド 3')
        self.assertIsNone(ocr_score(obj))

    def test_excel_objects_and_chart_offsets(self):
        parts = ['【シート】甲\n1\t𠮷', '【図形・セル注記】\n形', '【シート】乙\n1\tい', '【シート1 図表内の文字】\n図']
        text = '\n\n'.join(parts)
        base = text.index(parts[1])
        a = dict(name='甲', start=0, length=len(parts[0]), objectsStart=base,
                 objects=[{'start': len(parts[1])-1, 'length': 1, 'label': '図形・セル注記'}])
        b = dict(name='乙', start=text.index(parts[2])-2, length=len(parts[2])+2)
        empty = dict(name='空', length=0, start=text.index(parts[2])-2)
        doc = {'method': 'excel', 'extra': {'tabs': [a, empty, b],
                'additionalParts': [{'part': 'xl/charts/chart1.xml', 'start': len(text)-1, 'length': 1}]}}
        rows = self.check_parts(doc, text, parts)
        self.assertEqual(rows[2][0], 'シート 3　乙')
        self.assertEqual(rows[3][5], '図表内の文字')

    def test_word_and_ppt_sections_use_verified_extents(self):
        for method, title in [('word', '本文'), ('ppt', 'スライド 7')]:
            with self.subTest(method=method):
                value = '案内🍏\n\n【本文】\n文中の表示'
                text = '【'+title+'】\n'+value
                items = [dict(start=text.index(value), length=len(value), label=title),
                         dict(start=-2, length=2), dict(length=0),
                         dict(start=1, length=50), dict(start=2, length=1)]
                doc = {'method': method, 'extra': {'sections': items}}
                rows = self.check_parts(doc, text, [text])
                self.assertEqual(rows[0][0], title)

    def test_ocr_keeps_only_accepted_blocks(self):
        items = [dict(slide=1, status='uniform'),
                 dict(slide=2, status='ocr', confidence=80, text='例🍏'),
                 dict(slide=3, status='failed', confidence=100),
                 dict(slide=4, status='indeterminate', confidence=20, text='文字'),
                 dict(slide=5, status='ocr', confidence=95, text='例2')]
        doc = {'method': 'google-slide', 'extra': {'supplementalOCR': items}}
        parts = ['【スライド 2・日本語OCR（未校正）】\n例🍏', '【スライド 5・日本語OCR（未校正）】\n例2']
        records = self.check_parts(doc, '\n\n'.join(parts), parts)
        self.assertEqual([r[4] for r in records], [80, 95])
        self.assertEqual(ocr_score(doc), 87.5)

    def test_reused_embedded_image_is_not_counted_twice(self):
        items = [dict(status='ocr', confidence=85.5, text='例'),
                 dict(status='failed'), dict(status='indeterminate', confidence=44, text='保留')]
        refs = [{'object': 0, 'section': '本文'}, {'object': 0, 'section': '脚注'}]
        doc = {'method': 'word', 'extra': {'embeddedOCR': {'result': items, 'locations': refs}}}
        text = '【本文・埋込画像の日本語OCR（未校正）】\n例'
        self.check_parts(doc, text, [text])
        self.assertEqual(ocr_score(doc), 85.5)
        items[0]['confidence'] = 101
        self.assertIsNone(ocr_score(doc))

    def test_empty_and_unstructured(self):
        self.assertEqual(list(locations({'method': 'excel'}, '')), [])
        self.assertEqual(list(locations({'method': 'other'}, 'abc')), [])
        self.assertIsNone(ocr_score({'method': 'word'}))
        self.check_parts({'method': 'word', 'extra': {'format': 'rtf'}}, '🚀', ['🚀'])


if __name__ == '__main__':
    unittest.main()
