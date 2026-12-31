"""Small semantic regression set, independent of the Drive account."""
import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evidence as e
from body_store import locations

def label(t,fmt='doc',method='google-docs',score=None,meta=None):
    row=dict(format_code=fmt,extractor=method,extraction_state='ok',ocr_score=score,
             source_modified='2025-01-01T01:00:00Z',modified_utc='2025-01-01T01:00:00Z')
    return e.candidate(row,t,meta)[0]

class Evidence(unittest.TestCase):
    def test_document_semantics(self):
        for text,expected in [
          ('動画の要約\n動画の概要、タイムライン','clip01'),
          ('記事の要約\nこの記事の内容についての要点と概要','clip02'),
          ('元の会話記録\nユーザー: 質問です\n回答者: 結論です\nユーザー: 続けてください','log01'),
          ('議事録\n議題と出席者','meeting01'),
          ('領 収 証\n小計 1230円\n金額¥1,230','transaction02'),
          ('見積書\n数量 1点 単価 1,500円 合計 1,500円','transaction11'),
          ('ご請求書\n金額 600円  支払期限は翌月 請求金額 600円','transaction03'),
          ('研究計画書\n研究課題・研究期間・研究目的','plan01')]:
            with self.subTest(label=expected):self.assertEqual(label(text)[0]['id'],expected)
    def test_avoid_unsupported_inferences(self):
        for t in ['参考文献\nキーワード\n概要\n考察','領収書の書き方を説明する。合計100円と記載。','申請書の記入例\n氏名欄の書き方',
                  '記事を要約してください。アクセスできませんでした。','扱いが未確定の画像','研究をするかどうか考える']:
            with self.subTest(text=t):self.assertEqual(label(t),[])
    def test_requests_and_code_examples_are_not_results(self):
        for t in ('この動画の要約を作成してください。','動画の内容を整理してください。動画のタイムラインもお願いします。','提供された動画の要約はできませんでした。'):
            self.assertEqual(label(t),[])
        self.assertEqual(label('debug example code\n'*8,'code','html'),[])
        self.assertEqual(label('debug example code\n'*8,'text','log')[0]['id'],'log04')
    def test_ocr_threshold_and_page_numbers(self):
        text='領収書\n合計999円\n税込価格が記録されています。'
        self.assertEqual(label(text,'pdf','pdf-ocr',25),[])
        hit=label(text,'pdf','pdf-ocr',90,{'locations':['6ページ']})
        self.assertEqual(hit[0]['position'],'6ページ')
    def test_numeric_data_does_not_contradict_research(self):
        body='\n'.join(['1,2.3,4.5']*9)
        marks=label(body,'data','csv')
        self.assertEqual(marks[0]['id'],'dataset03')
        row=dict(revision=0,data=None,initial_status='自動候補',status='自動候補',sample_id=None,
            extraction_state='ok',modified_utc='v',source_modified='v',extractor='csv')
        act,pro,status=e.merge(row,{'kinds':[{'id':'lab03'}],'tags':[]},marks,['surface.14'],'',{})
        self.assertNotEqual(act,'要照合')
        self.assertEqual(pro['kinds'][0]['id'],'lab03')
        self.assertEqual(pro['tags'][0]['opt'],'surface.14')
    def test_utf16_and_page_index(self):
        t='😀a\n資料名\n後続'
        obj={'method':'google-docs','raw':{'paragraphs':[{'number':2,'offset':4,'namedStyleType':'TITLE'}]}}
        self.assertEqual(list(locations(obj,t))[0][2:4],(3,3))
        pages={'page_map':[[3,'text',1],[7,'ocr',3]],'confidence':{'7':71}}
        info=list(locations(pages,'本\n\f\n二頁目'))
        self.assertEqual(info[1][:5],('7ページ','ocr',4,3,71))

if __name__=='__main__':unittest.main()
