"""Unit tests for evidence-1.5 rule refinements and new v1.1 kinds."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import body_store as store
import evidence_v15 as ev
import inventory
import local_fields as fields


def _row(
    fmt="doc",
    extractor="google-docs",
    ext="",
    ocr_score=None,
    extraction_state="ok",
    initial_status="未分類",
    status="未分類",
    revision=0,
    data=None,
    modified="2027-01-01T00:00:00+00:00",
    sample_id=None,
):
    return {
        "file_key": 1,
        "format_code": fmt,
        "extension": ext,
        "extractor": extractor,
        "ocr_score": ocr_score,
        "extraction_state": extraction_state,
        "source_modified": modified,
        "modified_utc": modified,
        "initial_status": initial_status,
        "status": status,
        "revision": revision,
        "data": data,
        "sample_id": sample_id,
        "chars": 500,
    }


class EvidenceV15Tests(unittest.TestCase):
    def test_plan06_and_material02_guard(self):
        sched = "年間予定表・スケジュール表\n2027年1月〜3月の工程表\n担当者: A\n期限: 2027-02-10\n進捗: 完了\nマイルストーン1: 設計完了\n"
        marks, _, _ = ev.candidate(_row("doc", "google-docs"), sched)
        self.assertEqual([m["id"] for m in marks], ["plan06"])

        deck_sched = "第1回 進捗管理・スケジュール表\n【スライド1】担当者: B\nマイルストーンと締切一覧\n本日の目標: 作業項目の確認\n【スライド2】工程表\n"
        marks2, _, _ = ev.candidate(_row("slide", "google-slides"), deck_sched)
        self.assertNotIn("material02", [m["id"] for m in marks2])

        deck_course = "第1回 データ構造講義\n【スライド1】本日の目標: 木構造を理解する\n【スライド2】演習問題と提出課題\n"
        marks3, _, _ = ev.candidate(_row("slide", "google-slides"), deck_course)
        self.assertIn("material02", [m["id"] for m in marks3])

    def test_notice09_transaction12_note05_note06_dataset06(self):
        policy = "情報セキュリティ運用ガイドライン\n第1条 目的\n本規程は情報資産の保護を目的とする。\n第2条 適用範囲\n全構成員に適用する。\n遵守事項および禁止事項を定める。\n"
        marks, _, _ = ev.candidate(_row("pdf", "pdf-text", "pdf"), policy)
        self.assertEqual([m["id"] for m in marks], ["notice09"])

        booking = "ご予約確認書\n予約番号: AB123456\nホテルチェックイン: 2027-02-15\nチェックアウト: 2027-02-17\n宿泊プラン: シングル\n"
        marks, _, _ = ev.candidate(_row("pdf", "pdf-text", "pdf"), booking)
        self.assertEqual([m["id"] for m in marks], ["transaction12"])

        prompt = "System Prompt\nあなたは経験豊富なソフトウェアエンジニアです。以下の指示に従ってコードレビューを実施してください。\n出力形式: JSON\n制約条件: 根拠を必ず明記すること。対象範囲外の変更は提案しないこと。長文の解説は避けて箇条書きで簡潔に出力してください。\n"
        marks, _, _ = ev.candidate(_row("doc", "google-docs"), prompt)
        self.assertEqual([m["id"] for m in marks], ["note05"])

        memo = "# 調査メモ\n- 項目1: 背景を確認して整理する\n- 項目2: 次回打合せまでの論点を洗い出す\n- 項目3: 参考資料のリンクを追記して共有する\n- 項目4: 未解決の課題を列挙して優先順位を付ける\n" * 2
        marks, _, _ = ev.candidate(_row("text", "md", "md"), memo)
        self.assertEqual([m["id"] for m in marks], ["note06"])

        json_export = json.dumps({"items": [{"id": 1, "name": "alpha", "category": "x"}, {"id": 2, "name": "beta", "category": "y"}], "note": "export payload"}, ensure_ascii=False)
        marks, _, _ = ev.candidate(_row("data", "json", "json"), json_export)
        self.assertEqual([m["id"] for m in marks], ["dataset06"])

    def test_generated03_xml_refinement(self):
        prior = {"topic": "", "unit": "", "note": "", "reviewed": False, "kinds": [{"id": "generated03", "position": ""}], "roles": ["R14"], "tags": []}
        roles = {"generated03": "R14", "filepart05": "R13", "program02": "R14"}
        marks = [ev.signal("filepart05", "文字列リソースを定義するXML要素")]
        row = _row("code", "xml", "xml", initial_status="自動候補", status="自動候補")
        action, updated, status = ev.merge(row, prior, marks, ["basis.03"], "xml", roles)
        self.assertEqual(action, "種別を補足")
        self.assertEqual(status, "本文候補")
        self.assertEqual([k["id"] for k in updated["kinds"]], ["generated03", "filepart05"])
        self.assertIn("R13", updated["roles"])

    def test_clip01_suppresses_boilerplate_clip03(self):
        txt = (
            "この動画の要約\n対象会話範囲: 全体\n動画の再生時間 12:34\n"
            "00:00 導入\n03:15 背景の説明\n07:40 まとめと今後の展望\n"
            "以下は動画内容の概要と要点です。全体像を整理して保全しています。"
        )
        marks, _, _ = ev.candidate(_row("doc", "google-docs"), txt)
        ids = [m["id"] for m in marks]
        self.assertIn("clip01", ids)
        self.assertNotIn("clip03", ids)

    def test_transaction02_jdate_vs_mixed_voucher(self):
        plain_receipt = "領収書\n2027-01-05\n金額 5,500円\n消費税 500円\n上記正に領収いたしました。"
        marks, _, _ = ev.candidate(_row("pdf", "pdf-ocr", "pdf", ocr_score=85), plain_receipt)
        self.assertEqual([m["id"] for m in marks], ["transaction02"])
        self.assertEqual(ev.review_reason(_row("pdf", "pdf-ocr", "pdf", ocr_score=85), marks), "")

        mixed_receipt = "領収書 / 請求書\n2027-01-05\n金額 5,500円\n消費税 500円"
        marks2, _, _ = ev.candidate(_row("pdf", "pdf-ocr", "pdf", ocr_score=85), mixed_receipt)
        self.assertEqual([m["id"] for m in marks2], ["transaction02"])
        self.assertTrue(ev.review_reason(_row("pdf", "pdf-ocr", "pdf", ocr_score=85), marks2))

    def test_fallback_yields_to_prior_kind_and_tight_guards(self):
        prior = {"topic": "", "unit": "", "note": "", "reviewed": False, "kinds": [{"id": "log01", "position": ""}], "roles": ["R06"], "tags": []}
        roles = {"log01": "R06", "dataset06": "R06", "clip04": "R08", "note05": "R08", "note06": "R08", "plan06": "R05", "notice09": "R04"}
        for k in ("dataset06", "clip04", "note05", "note06", "plan06", "notice09"):
            action, upd, _ = ev.merge(_row("data", "json", "json", initial_status="自動候補", status="自動候補"), prior, [ev.signal(k, "test")], [], "test", roles)
            self.assertEqual(action, "確認範囲のみ", f"{k} should yield to prior log01")
            self.assertIsNone(upd)

        # Report TOC with 概要 should NOT trigger note06
        report_toc = "新製品レビュー解説\n目次\n概要\n1. はじめに\n2. 性能\n3. 考察\n参考文献\n- 項目1: 詳細説明その1\n- 項目2: 詳細説明その2\n- 項目3: 詳細説明その3\n" * 2
        marks, _, _ = ev.candidate(_row("doc", "google-docs"), report_toc)
        self.assertNotIn("note06", [m["id"] for m in marks])

        # Article *about* AI should NOT trigger note05
        ai_article = "生成AIモデルの大分類\n1. はじめに\n生成AIモデルはテキストや画像を生成する技術の総称である。本ドキュメントでは主要手法の概要とまとめを解説する。\n"
        marks2, _, _ = ev.candidate(_row("doc", "google-docs"), ai_article)
        self.assertNotIn("note05", [m["id"] for m in marks2])

        # pdf-mixed with ocr_score=0.0 must be held by review_reason
        self.assertTrue(ev.review_reason(_row("pdf", "pdf-mixed", "pdf", ocr_score=0.0), [ev.signal("clip04", "x", "", "複合")]))

    def test_end_to_end_assess_smoke(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "e2e.sqlite3"
            inventory.create(db)
            with closing(store.connect(db, readonly=False)) as con:
                con.execute(
                    "INSERT INTO folders VALUES('root',NULL,'マイドライブ','マイドライブ',0,0,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
                )
                con.execute(
                    """INSERT INTO files(file_key,drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,size_bytes,shared,initial_status,format_code,extension,find_unit)
                       VALUES(1,'f1','root','policy.pdf','マイドライブ','application/pdf','2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1000,0,'未分類','pdf','pdf','単体')"""
                )
                con.execute("INSERT INTO current(file_key,status,topic,search_text) VALUES(1,'未分類','','')")
                body = "情報セキュリティ運用ガイドライン\n第1条 目的\n本規程は情報資産の保護を目的とする。\n第2条 適用範囲\n全構成員に適用する。\n遵守事項および禁止事項を定める。\n"
                store.start_run(con, "R1", "test")
                store.ingest(con, "R1", {
                    "drive_file_id": "f1",
                    "modified": "2027-01-01T00:00:00+00:00",
                    "collected_at": "2027-01-01T00:00:00+00:00",
                    "method": "pdf-text",
                    "status": "ok",
                    "scope": "all",
                    "text": body,
                })
                con.commit()
                res = ev.assess(con, "EV15", preview=False)
                self.assertEqual(res["version"], "evidence-1.5")
                self.assertEqual(res["decisions"].get("種別を補足"), 1)
                self.assertEqual(con.execute("SELECT kind FROM active_kinds WHERE file_key=1").fetchone()[0], "notice09")


if __name__ == "__main__":
    unittest.main()
