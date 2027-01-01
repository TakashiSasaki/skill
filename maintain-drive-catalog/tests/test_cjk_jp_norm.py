"""Unit tests for cjk_jp_norm (JIS X 0208 safety guard & SC->JP normalization)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import cjk_jp_norm as norm  # noqa: E402


class TestCjkJpNorm(unittest.TestCase):
    def test_map_safety_invariant(self) -> None:
        self.assertGreater(len(norm.SC_TO_JP_MAP), 200)
        for src, dst in norm.SC_TO_JP_MAP.items():
            self.assertEqual(len(src), 1)
            self.assertEqual(len(dst), 1)
            self.assertNotEqual(src, dst)
            self.assertFalse(norm.is_jis0208(src), f"source char {src!r} must NOT be in JIS X 0208")
            self.assertTrue(norm.is_jis0208(dst), f"target char {dst!r} MUST be in JIS X 0208")

    def test_standard_japanese_untouched(self) -> None:
        samples = [
            "机の上にある報告書を確認しました。",
            "株式会社と大学の共同研究",
            "愛媛大学・広島県・岡山県・徳島県",
            "領収書および納付受託証書は大切に保管してください。",
            "Pay-easy (ペイジー) ATM 2027年1月1日",
            "漢字の変換対象なし：徳・島・広・愛・経・済・別・値・間・書・銀",
        ]
        for s in samples:
            out, cnt = norm.normalize_sc_to_jp(s)
            self.assertEqual(cnt, 0, f"unexpected change in {s!r} -> {out!r}")
            self.assertEqual(out, s)

    def test_simplified_chinese_variants_normalized(self) -> None:
        cases = [
            # '广' (U+5E7F) IS in JIS X 0208 Level 2, so the hard guard intentionally keeps it unchanged.
            ("广岛県", "广島県", 1),
            ("爱媛大学", "愛媛大学", 1),
            ("经済", "経済", 1),
            ("领収济额", "領収済額", 3),
            ("时间与书银别值", "時間与書銀別値", 5),
        ]
        for src, expected, min_count in cases:
            out, cnt = norm.normalize_sc_to_jp(src)
            self.assertEqual(out, expected, f"{src!r} -> {out!r}, expected {expected!r}")
            self.assertGreaterEqual(cnt, min_count)

    def test_empty_string(self) -> None:
        self.assertEqual(norm.normalize_sc_to_jp(""), ("", 0))


if __name__ == "__main__":
    unittest.main()
