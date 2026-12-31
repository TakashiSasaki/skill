"""Deterministic semantic & manual-edit protection tests for evidence-1.4."""
from __future__ import annotations
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS_DIR))

import evidence_v14 as e
import inventory
import local_fields as fields
from body_store import connect, dumps, hexdigest, locations, stamp, start_run, store_blocks


def label(t, fmt='doc', method='google-docs', score=None, meta=None):
    row = dict(
        format_code=fmt,
        extractor=method,
        extraction_state='ok',
        ocr_score=score,
        source_modified='2025-01-01T01:00:00Z',
        modified_utc='2025-01-01T01:00:00Z',
    )
    return e.candidate(row, t, meta)[0]


def assess_candidate(t, fmt='doc', method='google-docs', score=None, meta=None):
    row = dict(
        format_code=fmt,
        extractor=method,
        extraction_state='ok',
        ocr_score=score,
        source_modified='2025-01-01T01:00:00Z',
        modified_utc='2025-01-01T01:00:00Z',
    )
    return e.candidate(row, t, meta)


class EvidenceV14RegressionTests(unittest.TestCase):
    """All baseline test_evidence.py tests adapted for evidence-1.4."""

    def test_version(self):
        self.assertEqual(e.VERSION, 'evidence-1.4')

    def test_document_semantics(self):
        for text, expected in [
            ('動画の要約\n動画の概要、タイムライン', 'clip01'),
            ('記事の要約\nこの記事の内容についての要点と概要', 'clip02'),
            ('元の会話記録\nユーザー: 質問です\n回答者: 結論です\nユーザー: 続けてください', 'log01'),
            ('議事録\n議題と出席者', 'meeting01'),
            ('領 収 証\n小計 1230円\n金額¥1,230', 'transaction02'),
            ('見積書\n数量 1点 単価 1,500円 合計 1,500円', 'transaction11'),
            ('ご請求書\n金額 600円  支払期限は翌月 請求金額 600円', 'transaction03'),
            ('研究計画書\n研究課題・研究期間・研究目的', 'plan01'),
        ]:
            with self.subTest(label=expected):
                self.assertEqual(label(text)[0]['id'], expected)

    def test_avoid_unsupported_inferences(self):
        for t in [
            '参考文献\nキーワード\n概要\n考察',
            '領収書の書き方を説明する。合計100円と記載。',
            '申請書の記入例\n氏名欄の書き方',
            '記事を要約してください。アクセスできませんでした。',
            '扱いが未確定の画像',
            '研究をするかどうか考える',
        ]:
            with self.subTest(text=t):
                self.assertEqual(label(t), [])

    def test_requests_and_code_examples_are_not_results(self):
        for t in (
            'この動画の要約を作成してください。',
            '動画の内容を整理してください。動画のタイムラインもお願いします。',
            '提供された動画の要約はできませんでした。',
        ):
            self.assertEqual(label(t), [])
        self.assertEqual(label('debug example code\n' * 8, 'code', 'html'), [])
        self.assertEqual(label('debug example code\n' * 8, 'text', 'log')[0]['id'], 'log04')

    def test_ocr_threshold_and_page_numbers(self):
        text = '領収書\n合計999円\n税込価格が記録されています。'
        self.assertEqual(label(text, 'pdf', 'pdf-ocr', 25), [])
        hit = label(text, 'pdf', 'pdf-ocr', 90, {'locations': ['6ページ']})
        # Without \f, single-page locations is not bound unless \f is present; test paged \f explicitly too
        self.assertEqual(hit[0]['id'], 'transaction02')
        hit_paged = label(text + '\n\f\n二頁目', 'pdf', 'pdf-ocr', 90, {'locations': ['6ページ', '7ページ']})
        self.assertEqual(hit_paged[0]['position'], '6ページ')

    def test_numeric_data_does_not_contradict_research(self):
        body = '\n'.join(['1,2.3,4.5'] * 9)
        marks = label(body, 'data', 'csv')
        self.assertEqual(marks[0]['id'], 'dataset03')
        row = dict(
            revision=0, data=None, initial_status='自動候補', status='自動候補', sample_id=None,
            extraction_state='ok', modified_utc='v', source_modified='v', extractor='csv',
        )
        act, pro, status = e.merge(row, {'kinds': [{'id': 'lab03'}], 'roles': ['R06'], 'tags': []}, marks, ['surface.14'], '', {'dataset03': 'R09'})
        self.assertNotEqual(act, '要照合')
        self.assertEqual(pro['kinds'][0]['id'], 'lab03')
        self.assertEqual(pro['tags'][0]['opt'], 'surface.14')

    def test_utf16_and_page_index(self):
        t = '😀a\n資料名\n後続'
        obj = {'method': 'google-docs', 'raw': {'paragraphs': [{'number': 2, 'offset': 4, 'namedStyleType': 'TITLE'}]}}
        self.assertEqual(list(locations(obj, t))[0][2:4], (3, 3))
        pages = {'page_map': [[3, 'text', 1], [7, 'ocr', 3]], 'confidence': {'7': 71}}
        info = list(locations(pages, '本\n\f\n二頁目'))
        self.assertEqual(info[1][:5], ('7ページ', 'ocr', 4, 3, 71))


class EvidenceV14UpgradeTests(unittest.TestCase):
    """Tests for evidence-1.4 deterministic upgrades."""

    def test_multi_facet_coassignment_and_compatible_merge(self):
        # Dialogue log + summary co-assignment
        text = (
            '元の会話記録と会話の要約\n'
            'ユーザー: 調査の要点をまとめてください\n'
            '回答者: 以下に概要を整理します。\n'
            'ユーザー: 追加で確認したい点があります\n'
            '回答者: 補足回答です。\n'
        )
        marks = label(text)
        ids = [m['id'] for m in marks]
        self.assertIn('log01', ids)
        self.assertIn('clip03', ids)
        self.assertEqual({m['id']: m['position'] for m in marks}['clip03'], '要約部分')

        # Article summary with an explicit fact-check section in body -> co-assign clip02 + report01
        fc_text = (
            '記事の要約\n'
            'この記事の内容についての要点と概要を整理します。\n'
            '## ファクトチェックと主張の検証\n'
            '一次資料をもとに主張の検証・判定を行いました。検証結果として誤情報と根拠の裏付けを示します。\n'
        )
        fc_ids = [m['id'] for m in label(fc_text)]
        self.assertIn('clip02', fc_ids)
        self.assertIn('report01', fc_ids)

        # Plain video summary should NOT attach weak report06
        plain_video = (
            '動画の要約\n動画の概要とタイムライン\n0:00 導入\n1:30 本題\n5:00 まとめ\n'
            + ('背景と経緯についての説明が続きます。今後の課題と関連情報も触れています。\n' * 15)
        )
        self.assertEqual([m['id'] for m in label(plain_video)], ['clip01'])

        # Compatible merge preserves prior labels without discarding
        row = dict(
            revision=0, data=None, initial_status='自動候補', status='自動候補', sample_id=None,
            extraction_state='ok', modified_utc='v', source_modified='v', extractor='google-docs',
        )
        prior = {'kinds': [{'id': 'report06', 'position': ''}], 'roles': ['R10'], 'tags': []}
        act, pro, st = e.merge(row, prior, [e.signal('clip01', '動画要約')], ['basis.03'], '動画要約', {'clip01': 'R08'})
        self.assertEqual(act, '併記候補')
        self.assertIsNone(pro)
        self.assertEqual(st, '自動候補')

    def test_drive_mcp_text_without_formfeed(self):
        preamble = ('ご案内文書ヘッダー情報および社名・所在地案内ブロック\n' * 22)  # > 550 chars
        invoice = (
            preamble
            + '\n請求書\n請求番号: INV-2025-001\n発行日: 2025年3月15日\n'
            + '登録番号: T1234567890123\n御中\n請求金額 合計 11,000円（消費税10% 1,000円）\n支払期限: 2025年4月30日\n'
        )
        self.assertNotIn('\f', invoice)
        marks, tags, _ = assess_candidate(invoice, fmt='pdf', method='drive-mcp-text')
        self.assertEqual(marks[0]['id'], 'transaction03')
        self.assertIn('basis.03', tags)
        self.assertIn('date.04', tags)
        self.assertIn('party.01', tags)
        # Never fabricate payment/settlement status
        self.assertFalse(any(t.startswith(('action.', 'progress.')) for t in tags))

        # Second voucher in segmented window (> 2,250 chars) without \f
        two_docs = invoice + ('明細行の説明テキストです。\n' * 140) + '\n領収書\n取引日: 2025年3月20日\n領収金額 5,500円\n消費税 500円\n'
        marks2, tags2, _ = assess_candidate(two_docs, fmt='pdf', method='drive-mcp-text')
        ids2 = {m['id'] for m in marks2}
        self.assertIn('transaction03', ids2)
        self.assertIn('transaction02', ids2)

    def test_invoice_reg_and_english_vouchers_and_ocr_receipt_promotion(self):
        # T\d{13} Japanese receipt on OCR score >= 70 promotes cleanly
        jp_receipt = (
            '株式会社テスト商事\n領収書\n発行日: 2025/05/01\n登録番号 T9876543210123\n'
            '金額 ¥4,400（内消費税10% 400円）\n店舗名 テストショップ\n'
        )
        marks, tags, _ = assess_candidate(jp_receipt, fmt='pdf', method='pdf-ocr', score=82)
        self.assertEqual(marks[0]['id'], 'transaction02')
        self.assertTrue(marks[0].get('strong_receipt'))
        self.assertIn('party.01', tags)
        self.assertIn('party.06', tags)
        self.assertIn('date.04', tags)
        row_ok = dict(extractor='pdf-ocr', ocr_score=82)
        self.assertEqual(e.review_reason(row_ok, marks), '')
        row_low = dict(extractor='pdf-ocr', ocr_score=55)
        self.assertNotEqual(e.review_reason(row_low, marks), '')

        # English Invoice
        en_inv = 'TAX INVOICE\nInvoice No: 10042\nInvoice Date: March 10, 2025\nBill To: Example Corp.\nSubtotal: USD 200.00\nAmount Due: USD 220.00\n'
        m_inv, t_inv, _ = assess_candidate(en_inv, fmt='pdf', method='drive-mcp-text')
        self.assertEqual(m_inv[0]['id'], 'transaction03')
        self.assertIn('date.04', t_inv)
        self.assertIn('party.01', t_inv)
        self.assertFalse(any(t.startswith(('action.', 'progress.')) for t in t_inv))

        # English Receipt
        en_rcpt = 'Payment Receipt\nReceipt #: R-881\nPayment Date: 2025-04-12\nAmount Paid: $48.50\nPayment Method: Card\n'
        m_rcpt, t_rcpt, _ = assess_candidate(en_rcpt, fmt='pdf', method='pdf-text')
        self.assertEqual(m_rcpt[0]['id'], 'transaction02')
        self.assertIn('date.03', t_rcpt)
        self.assertFalse(any(t.startswith(('action.', 'progress.')) for t in t_rcpt))

        # English Billing Statement
        en_stmt = 'Billing Statement\nStatement Date: 2025-06-01\nStatement Period: May 1 - May 31\nPrevious Balance: $10.00\nTotal Charges: $99.00\nSubscription: Cloud Plan\n'
        m_stmt, t_stmt, _ = assess_candidate(en_stmt, fmt='pdf', method='drive-mcp-text')
        self.assertEqual(m_stmt[0]['id'], 'transaction04')
        self.assertIn('party.12', t_stmt)

        # English Quotation
        en_quote = 'Quotation\nQuote #: Q-55\nValid Until: 2025-07-01\nQty: 2  Unit Price: EUR 250.00\nSubtotal: EUR 500.00\n'
        m_quote, _, _ = assess_candidate(en_quote, fmt='pdf', method='pdf-text')
        self.assertEqual(m_quote[0]['id'], 'transaction11')

    def test_arxiv_paper_stage_and_self07(self):
        arxiv_pdf = (
            'arXiv:2405.01234v2 [cs.CL] 12 May 2024\n'
            'A Deterministic Rule Framework for Document Cataloging\n'
            'Abstract\nWe propose a deterministic method.\n'
            '1. Introduction\n2. Related Work\n3. Experiments\n4. Conclusion\nReferences\n'
        )
        marks, tags, _ = assess_candidate(arxiv_pdf, fmt='pdf', method='drive-mcp-text', meta={'has_tex_sibling': False})
        self.assertEqual(marks[0]['id'], 'paper01')
        self.assertIn('stage.08', tags)
        self.assertIn('self.07', tags)
        self.assertIn('area.01', tags)

        # With .tex sibling in same folder -> NO self.07!
        _, tags_tex, _ = assess_candidate(arxiv_pdf, fmt='pdf', method='drive-mcp-text', meta={'has_tex_sibling': True})
        self.assertIn('stage.08', tags_tex)
        self.assertNotIn('self.07', tags_tex)

        # Draft paper -> stage.04, NO self.07, NEVER self.01
        draft_doc = '【草稿】\nAbstract\n1. Introduction\nMethods\nReferences\n'
        _, tags_draft, _ = assess_candidate(draft_doc, fmt='doc', method='google-docs')
        self.assertIn('stage.04', tags_draft)
        self.assertNotIn('stage.08', tags_draft)
        self.assertFalse(any(t.startswith('self.') for t in tags_draft))

        # Obsolete doc -> stage.09
        _, tags_obs, _ = assess_candidate('【旧版】\n手順書\nステップ1 起動します\n', fmt='doc', method='google-docs')
        self.assertIn('stage.09', tags_obs)

    def test_brochure_flyer_catalog_and_doc_guard(self):
        # pub01: conference booklet
        booklet = (
            '第12回シンポジウム プログラム\n主催: テスト学会\n会場案内・フロアマップ\n'
            '10:00 開会・基調講演\n11:30 ポスター発表・セッションA\n14:00 特別講演\n16:00 企業展示案内・協賛一覧\n'
            + ('講演発表一覧および各セッションの詳細案内・登壇者プロフィール・会場アクセス情報です。\n' * 8)
        )
        m1, t1, _ = assess_candidate(booklet, fmt='pdf', method='drive-mcp-text')
        self.assertEqual(m1[0]['id'], 'pub01')
        self.assertIn('party.08', t1)

        # pub02: promotional flyer
        flyer = (
            '春の入会キャンペーン\n期間限定 20%OFF 割引クーポン\n無料体験実施中！\n'
            '特別価格 3,000円\n先着50名様特典プレゼント\n営業時間 10:00-19:00\n'
            'TEL: 03-0000-0000\nアクセス: 徒歩5分\nhttps://example.invalid/promo\n'
        )
        self.assertEqual(label(flyer, fmt='pdf', method='pdf-text')[0]['id'], 'pub02')

        # pub03: brochure (must work on PDF, must NOT hijack google-docs!)
        brochure = (
            '施設概要とサービス案内\nご挨拶・沿革のご案内\n特長とご利用案内について詳しく紹介します。\n'
            '入館料のご案内・各種コース紹介と館内設備の説明\n営業時間 9:00-17:00（定休日: 月曜）\n'
            'アクセス: 最寄り駅から徒歩3分、駐車場完備\n'
            'お問い合わせ先・受付窓口\nTEL 03-1111-2222\nhttps://example.invalid/\n'
        )
        self.assertEqual(label(brochure, fmt='pdf', method='drive-mcp-text')[0]['id'], 'pub03')
        self.assertEqual(label(brochure, fmt='doc', method='google-docs'), [])

        # pub06: product catalog
        catalog = (
            '新製品ラインナップ\n型番: AB-100 規格: 100mm 定価 5,000円\n'
            '型番: AB-200 規格: 200mm 標準価格 8,000円\n'
            '品番: CD-300 寸法: 300mm 税込価格 12,000円\n'
            '型番: CD-400 重量: 500g 本体価格 15,000円\n'
        )
        self.assertEqual(label(catalog, fmt='pdf', method='pdf-text')[0]['id'], 'pub06')

    def test_report08_detection_and_promotion(self):
        note = (
            '調査メモ・収集資料の整理記録\n'
            + ('調査対象と収集資料の確認範囲・取得結果・出典および未確認事項を整理した記録です。\n' * 16)
            + '参考文献・情報源一覧\n未確認項目あり\n'
        )
        marks, tags, reason = assess_candidate(note, fmt='doc', method='google-docs')
        self.assertEqual(marks[0]['id'], 'report08')
        row = dict(
            revision=0, data=None, initial_status='未分類', status='未分類', sample_id=None,
            extraction_state='ok', modified_utc='v', source_modified='v', extractor='google-docs', ocr_score=None,
        )
        self.assertEqual(e.review_reason(row, marks), '')
        act, pro, st = e.merge(row, {'kinds': [], 'roles': [], 'tags': []}, marks, tags, reason, {'report08': 'R08'})
        self.assertEqual(act, '種別を補足')
        self.assertEqual(st, '本文候補')
        self.assertEqual(pro['kinds'][0]['id'], 'report08')

    def test_xml_config_disambiguation(self):
        android_manifest = '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.example.app"><uses-permission android:name="android.permission.INTERNET"/><application android:label="App"/></manifest>'
        self.assertEqual(label(android_manifest, fmt='data', method='xml')[0]['id'], 'config03')

        maven_pom = '<project><groupId>com.example</groupId><artifactId>demo</artifactId><dependencies><dependency><groupId>junit</groupId></dependency></dependencies></project>'
        self.assertEqual(label(maven_pom, fmt='data', method='xml')[0]['id'], 'config01')

    def test_deterministic_tags_date_sensitive_and_no_pii_values(self):
        # EXIF date on image-ocr -> date.07
        _, tags_img, _ = assess_candidate(
            '画面のテキスト情報です。十分な文字数があります。',
            fmt='image', method='image-ocr', score=88,
            meta={'extra': {'image': {'date': '2024:08:15 12:34:56'}}},
        )
        self.assertIn('date.07', tags_img)

        # Sensitive reason codes (private key, mynumber, medical, NDA, restricted)
        pem = '-----BEGIN RSA PRIVATE KEY-----\nMIIEFAKEKEYDATA\n-----END RSA PRIVATE KEY-----\n'
        _, tags_pem, _ = assess_candidate(pem, fmt='text', method='plain')
        self.assertIn('sensitive.09', tags_pem)

        # Suppressed on code examples
        _, tags_code, _ = assess_candidate('example placeholder\n' + pem, fmt='code', method='plain')
        self.assertNotIn('sensitive.09', tags_code)

        med_nda = '【社外秘】【関係者限り】\n健康診断結果および処方箋の記録\nマイナンバー記載あり\n口座番号 1234567\n'
        _, tags_s, _ = assess_candidate(med_nda, fmt='pdf', method='pdf-text')
        for code in ('sensitive.03', 'sensitive.04', 'sensitive.05', 'sensitive.08', 'sensitive.11'):
            self.assertIn(code, tags_s)

        # Verify merge() always stores empty value='' (no raw sensitive content leaked)
        row = dict(
            revision=0, data=None, initial_status='未分類', status='未分類', sample_id=None,
            extraction_state='ok', modified_utc='v', source_modified='v', extractor='pdf-text', ocr_score=None,
        )
        _, pro, _ = e.merge(row, {'kinds': [], 'roles': [], 'tags': []}, [], tags_s, '', {})
        for t in pro['tags']:
            self.assertEqual(t['value'], '')
            self.assertNotEqual(t['opt'], 'party.02')


class ManualEditProtectionRegressionTest(unittest.TestCase):
    """End-to-end SQLite regression test proving revision > 0 / data IS NOT NULL are NEVER overwritten."""

    def test_manual_edits_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'test_v14.sqlite3'
            inventory.create(db_path)
            db = connect(db_path)
            try:
                tokens = fields.load_tokens(db)
                run_seed = 'seed-run-01'
                start_run(db, run_seed, 'Synthetic seed')
                now = '2025-06-01T00:00:00Z'
                db.execute(
                    '''INSERT INTO folders(folder_id,parent_id,title,path,shared,depth,modified_utc,created_utc,pages,indexed_children)
                       VALUES('root-folder',NULL,'root','/root',0,0,?,?,1,3)''',
                    (now, now),
                )

                def add_file(drive_id, title, body_text, manual_rev=0, manual_data=None, manual_status='未分類'):
                    fk = db.execute(
                        '''INSERT INTO files(drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,
                           day,shared,size_bytes,extension,format_code,format,initial_status,summary)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'未分類','seed')''',
                        (drive_id, 'root-folder', title, '/root', 'application/vnd.google-apps.document',
                         now, now, '2025-06-01', 0, len(body_text), '', 'doc', 'Googleドキュメント'),
                    ).lastrowid
                    db.execute("INSERT INTO inventory_status VALUES(?,?,'listed','')", (fk, run_seed))
                    if manual_data is not None:
                        db.execute(
                            'INSERT INTO current(file_key,revision,status,topic,data,search_text) VALUES(?,?,?,?,?,?)',
                            (fk, manual_rev, manual_status, manual_data['topic'], dumps(manual_data), 'manual-search'),
                        )
                        for k in manual_data['kinds']:
                            db.execute('INSERT INTO active_kinds VALUES(?,?,?)', (fk, k['id'], k['position']))
                        for r in manual_data['roles']:
                            db.execute('INSERT INTO active_roles VALUES(?,?)', (fk, r))
                        for t in manual_data['tags']:
                            db.execute('INSERT INTO active_tags VALUES(?,?,?,?,?)',
                                       (fk, t['axis'], t['opt'] or None, t['value'] or None, t['position']))
                    else:
                        db.execute(
                            'INSERT INTO current(file_key,revision,status,topic,data,search_text) VALUES(?,0,?,?,NULL,?)',
                            (fk, manual_status, '', 'initial-search'),
                        )
                    rec_id = db.execute(
                        '''INSERT INTO content_records(run_id,file_key,source_modified,collected_at,sha256,extractor,
                           extraction_state,scope,error,page_total,ocr_score,chars,source_chars,meta_chars,
                           text_sha256,payload_sha256,origin)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                        (run_seed, fk, now, now, hexdigest(body_text), 'google-docs', 'ok', 'body', None,
                         None, None, len(body_text), 0, 0, hexdigest(body_text), hexdigest(drive_id + body_text), 'test'),
                    ).lastrowid
                    store_blocks(db, rec_id, 'body', body_text)
                    db.execute('INSERT INTO content_sources VALUES(?,?)', (fk, rec_id))
                    return fk

                report08_body = (
                    '調査メモ・収集資料の整理記録\n'
                    + ('調査対象と収集資料の確認範囲・取得結果・出典および未確認事項を整理した記録です。\n' * 16)
                    + '参考文献・情報源一覧\n'
                )
                manual_payload_1 = {
                    'topic': '手動確定トピックA',
                    'unit': '単体',
                    'note': '手動メモ保護テスト1',
                    'reviewed': True,
                    'kinds': [{'id': 'plan01', 'position': ''}],
                    'roles': ['R05'],
                    'tags': [{'axis': 'purpose', 'opt': 'purpose.01', 'value': '', 'position': ''}],
                }
                manual_payload_2 = {
                    'topic': '手動確定トピックB',
                    'unit': '単体',
                    'note': '手動メモ保護テスト2',
                    'reviewed': True,
                    'kinds': [{'id': 'meeting01', 'position': ''}],
                    'roles': ['R06'],
                    'tags': [],
                }
                fields._validate(manual_payload_1, tokens)
                fields._validate(manual_payload_2, tokens)

                # Case 1: revision > 0 AND data IS NOT NULL
                fk_manual_rev = add_file('drive-manual-rev1', 'manual1', report08_body, manual_rev=1, manual_data=manual_payload_1, manual_status='確認済')
                # Case 2: revision == 0 AND data IS NOT NULL
                fk_manual_data = add_file('drive-manual-data', 'manual2', report08_body, manual_rev=0, manual_data=manual_payload_2, manual_status='確認済')
                # Case 3: untouched automatic file (control)
                fk_auto = add_file('drive-auto-ctrl', 'auto1', report08_body, manual_rev=0, manual_data=None, manual_status='未分類')
                db.commit()

                def snapshot(fk):
                    cur = dict(db.execute('SELECT * FROM current WHERE file_key=?', (fk,)).fetchone())
                    kinds = db.execute('SELECT * FROM active_kinds WHERE file_key=? ORDER BY kind, position', (fk,)).fetchall()
                    roles = db.execute('SELECT * FROM active_roles WHERE file_key=? ORDER BY role', (fk,)).fetchall()
                    tags = db.execute('SELECT * FROM active_tags WHERE file_key=? ORDER BY axis, opt', (fk,)).fetchall()
                    return (cur, [tuple(x) for x in kinds], [tuple(x) for x in roles], [tuple(x) for x in tags])

                before_1 = snapshot(fk_manual_rev)
                before_2 = snapshot(fk_manual_data)

                res = e.assess(db, 'v4-classify-1.4-test', preview=False)
                self.assertTrue(res['committed'])
                self.assertEqual(res['version'], 'evidence-1.4')
                self.assertEqual(res['decisions'].get('本人編集を保護'), 2)
                self.assertEqual(res['decisions'].get('種別を補足'), 1)

                # Assert 100% byte-for-byte immutability for both manual-edit cases
                self.assertEqual(snapshot(fk_manual_rev), before_1)
                self.assertEqual(snapshot(fk_manual_data), before_2)
                self.assertEqual(db.execute('SELECT count(*) FROM new_baselines WHERE file_key IN (?,?)', (fk_manual_rev, fk_manual_data)).fetchone()[0], 0)
                for fk in (fk_manual_rev, fk_manual_data):
                    act = db.execute('SELECT action FROM classification_latest WHERE file_key=?', (fk,)).fetchone()[0]
                    self.assertEqual(act, '本人編集を保護')

                # Assert control file WAS updated cleanly with report08
                auto_kinds = [r[0] for r in db.execute('SELECT kind FROM active_kinds WHERE file_key=?', (fk_auto,))]
                self.assertEqual(auto_kinds, ['report08'])
                auto_status = db.execute('SELECT status FROM current WHERE file_key=?', (fk_auto,)).fetchone()[0]
                self.assertEqual(auto_status, '本文候補')
                self.assertIsNone(db.execute('PRAGMA foreign_key_check').fetchone())
            finally:
                db.close()


if __name__ == '__main__':
    unittest.main()
