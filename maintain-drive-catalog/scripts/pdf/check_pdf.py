"""個人ファイルを使わない抽出動作テスト。OCRモデルがなくても実行できる。"""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from extract_pdf import Reader, pdf, digest, extract, publish, split_layers


class MockReader:
    engine, lang, psm = "mock", "test", 3

    def __call__(self, image):
        assert max(image.size) <= 1501
        return "SAMPLE\n\f\nPAGE", 80, []


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source = folder / "document.pdf"
        with pdf.open() as doc:
            page = doc.new_page()
            page.insert_text((72, 110), "Local test text for extraction", fontsize=21)
            pix = page.get_pixmap()
            for _ in range(2):
                page = doc.new_page()
                page.insert_image(page.rect, pixmap=pix)
            doc.new_page()
            doc.save(source)
        original_hash = digest(source)
        assert extract(source, mode="none", expected_size=-1)["status"] == "changed"
        a = extract(source, mode="none")
        assert a["status"] == "partial" and a["missing_pages"] == [2, 3, 4]
        b = extract(source, mode="first", reader=MockReader(), prior=a)
        assert b["ocr_pages"] == [2] and b["missing_pages"] == [3, 4]
        c = extract(source, mode="all", reader=MockReader(), prior=b)
        assert c["ocr_pages"] == [2, 3] and c["blank_pages"] == [4]
        assert c["method"] == "pdf-mixed" and c["status"] == "ok"
        assert len(split_layers(c)) == 3
        assert original_hash == digest(source) == c["sha256"]
        def broken_tsv(cmd, **kwargs):
            assert "tessedit_create_tsv=1" in cmd
            Path(cmd[2]).with_suffix(".txt").write_text("SAMPLE", encoding="utf-8")
            Path(cmd[2]).with_suffix(".tsv").write_text("SAMPLE", encoding="utf-8")

        with patch("subprocess.run", side_effect=broken_tsv):
            checked = extract(source, mode="first", reader=Reader("cli"))
            assert checked["unverified_tsv_pages"] == [2]
            assert not checked["confidence"]
            assert split_layers(checked)[2, "ocr"] == "SAMPLE"

        result = folder / "test.json"
        publish(result, c)
        assert json.loads(result.read_text(encoding="utf-8")) == c
        try:
            publish(result, a)
        except FileExistsError:
            pass
        else:
            raise AssertionError("既存の出力を再使用しました。")
    print("PDFの抽出、部分処理、再開、文字数、上書き防止を確認しました。")


if __name__ == "__main__":
    main()
