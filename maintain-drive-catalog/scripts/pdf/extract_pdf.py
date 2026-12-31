#!/usr/bin/env python3
"""ローカルPDFをページ順に読み取り、新規のJSONファイルへ出力する。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

os.environ.update(OMP_THREAD_LIMIT="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
try:
    import pymupdf as pdf
except ImportError:
    import fitz as pdf
from PIL import Image

pdf.TOOLS.mupdf_display_errors(False)
pdf.TOOLS.mupdf_display_warnings(False)

SEPARATOR = "\n\f\n"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _utf8_value(value):
    """Preserve unpaired surrogate code points as printable escapes."""
    if isinstance(value, str):
        return value.encode("utf-8", errors="backslashreplace").decode("utf-8")
    if isinstance(value, (list, tuple)):
        return [_utf8_value(v) for v in value]
    if isinstance(value, dict):
        return {k: _utf8_value(v) for k, v in value.items()}
    return value


def publish(destination, data):
    """同じディレクトリ内で完了済みデータを公開する。既存ファイルは上書きしない。"""
    destination = Path(destination)
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".part-",
                                     delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        with pending.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        # The destination appears only after writing is complete. EEXIST is an error.
        os.link(pending, destination)
    finally:
        pending.unlink(missing_ok=True)


def split_layers(data):
    """文字数で分解する。本文に区切り文字が含まれてもページを復元できる。"""
    plain = data["text"]
    chunks, cursor = {}, 0
    for number, layer, length in data["page_map"]:
        if chunks:
            if plain[cursor:cursor + len(SEPARATOR)] != SEPARATOR:
                raise ValueError("区切りの不一致")
            cursor += len(SEPARATOR)
        if (type(number) is not int or not 1 <= number <= data["pages"]
                or layer not in {"text", "ocr"} or (number, layer) in chunks
                or type(length) is not int or length <= 0):
            raise ValueError("位置情報が不正")
        chunks[number, layer] = plain[cursor:cursor + length]
        cursor += length
    if cursor != len(plain) or len(plain) != data["chars"]:
        raise ValueError("文字数の不一致")
    return chunks


def render(page, longest):
    rect = page.rect
    length = max(rect.width, rect.height)
    if not math.isfinite(length) or length <= 0:
        raise ValueError("ページ寸法が不正")
    scale = longest / length
    pix = page.get_pixmap(matrix=pdf.Matrix(scale, scale), colorspace=pdf.csGRAY,
                          alpha=False)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


class Reader:
    def __init__(self, engine="cli", lang="jpn", tessdata=None, psm=1):
        self.engine, self.lang, self.psm = engine, lang, psm
        self.tessdata = str(tessdata) if tessdata else None
        self.api = None

    def close(self):
        if self.api is not None:
            self.api.End()
            self.api = None

    def __call__(self, image):
        if self.engine == "api":
            return self._api(image)
        return self._cli(image)

    def _api(self, image):
        import tesserocr

        if self.api is None:
            opts = {"path": self.tessdata} if self.tessdata else {}
            self.api = tesserocr.PyTessBaseAPI(lang=self.lang, psm=self.psm, **opts)
            self.api.SetVariable("preserve_interword_spaces", "1")
        try:
            self.api.SetImage(image)
            self.api.SetSourceResolution(180)
            self.api.Recognize()
            text, score = self.api.GetUTF8Text(), self.api.MeanTextConf()
            lines = []
            it = self.api.GetIterator()
            level = tesserocr.RIL.TEXTLINE
            if it:
                for line in tesserocr.iterate_level(it, level):
                    box = line.BoundingBox(level)
                    if box:
                        lines.append([*box, int(line.Confidence(level))])
            return text, score, lines
        finally:
            self.api.Clear()
            self.api.ClearAdaptiveClassifier()

    def _cli(self, image):
        # The subprocess receives only paths to private temporary files.
        with tempfile.TemporaryDirectory() as tmp:
            source, result = Path(tmp) / "page.png", Path(tmp) / "out"
            image.save(source, compress_level=1)
            cmd = ["tesseract", str(source), str(result), "-l", self.lang,
                   "--psm", str(self.psm), "--dpi", "180"]
            if self.tessdata:
                cmd.extend(["--tessdata-dir", self.tessdata])
            cmd.extend(["-c", "tessedit_create_txt=1", "-c", "tessedit_create_tsv=1"])
            subprocess.run(cmd, check=True, timeout=120, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            text = result.with_suffix(".txt").read_text(encoding="utf-8", errors="replace")
            scores = []
            tsv_path = result.with_suffix(".tsv")
            rows = (tsv_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
                    if tsv_path.is_file() else [])
            header = "level page_num block_num par_num line_num word_num left top width height conf text"
            if not rows or rows[0].split("\t") != header.split():
                # A missing TSV configuration can silently produce plain text.
                # Preserve the independent TXT result without inventing a score.
                return text, None, []
            for row in rows[1:]:
                fields = row.split("\t", 11)
                if len(fields) == 12 and fields[11].strip():
                    try:
                        score = float(fields[10])
                    except ValueError:
                        continue
                    if math.isfinite(score) and score >= 0:
                        scores.append(score)
            return text, round(sum(scores) / max(1, len(scores)), 2), []


def extract(path, *, mode="first", reader=None, prior=None, expected_size=None,
            expected_sha=None, longest=1500, key=None, modified=""):
    """事前の認証と配布元の照合は呼び出し側で行う。原本の内容は書き換えない。"""
    if mode not in {"none", "first", "all"} or not 640 <= longest <= 3200:
        raise ValueError("モードまたは解像度が不正")
    path = Path(path)
    size = path.stat().st_size
    rec = dict(method="pdf-text", status="error", scope="本文未取得", error="",
               text="", chars=0, pages=0, page_map=[], modified=modified,
               size_bytes=size, sha256=digest(path))
    if key is not None:
        rec["key"] = key
    if ((expected_size is not None and size != expected_size)
            or (expected_sha and rec["sha256"] != expected_sha.lower())):
        rec.update(status="changed", error="台帳のサイズまたはハッシュ値と不一致")
        return rec
    try:
        doc = pdf.open(str(path))
    except Exception:
        rec["error"] = "PDFを開けません"
        return rec
    with doc:
        if doc.needs_pass:
            rec["error"] = "パスワードが必要なPDF"
            return rec
        if not doc.is_pdf or len(doc) < 1:
            rec["error"] = "PDFの構造またはページを認識できません"
            return rec
        rec["pages"] = len(doc)
        try:
            rec["metadata"] = _utf8_value({k: v for k, v in (doc.metadata or {}).items() if v})
        except Exception:
            rec["metadata_unavailable"] = True
        try:
            rec["outline"] = _utf8_value(doc.get_toc(simple=True))
        except Exception:
            rec["outline_unavailable"] = True
        prior = prior or {}
        old = {}
        if prior:
            if prior.get("sha256") != rec["sha256"] or prior.get("pages") != len(doc):
                raise ValueError("前回結果と原本が不一致")
            old = split_layers(prior)

        own_reader = reader is None
        reader = reader or Reader()
        layers, ocr, pending, blank, errors = {}, set(), set(), set(), set()
        confidence, layout, engines = {}, {}, {}
        tried = False
        try:
            for i in range(len(doc)):
                n, label = i + 1, str(i + 1)
                try:
                    page = doc[i]
                    try:
                        text = page.get_text("text", sort=False).replace("\x00", "").strip()
                    except Exception:
                        text = ""
                    if text:
                        layers[n, "text"] = _utf8_value(text)
                    if (n, "ocr") in old:
                        layers[n, "ocr"] = old[n, "ocr"]
                        ocr.add(n)
                        for field, mapping in (("confidence", confidence),
                                               ("layout", layout), ("ocr_engine", engines)):
                            if label in prior.get(field, {}):
                                mapping[label] = prior[field][label]
                        continue
                    if len(text) > 15 and text.count("\ufffd") < 0.35 * len(text):
                        continue
                    if text and not page.get_images():
                        continue
                    if mode == "none" or (mode == "first" and tried):
                        pending.add(n)
                        continue
                    image = render(page, longest)
                    if sum(image.histogram()[:180]) < max(25, image.width * image.height * .00005):
                        blank.add(n)
                        continue
                    tried = True
                    out, score, lines = reader(image)
                    out = out.replace("\x00", "").strip()
                    if out:
                        layers[n, "ocr"] = out
                    ocr.add(n)
                    layout[label] = {"size": list(image.size), "lines": lines}
                    if score is not None:
                        confidence[label] = score
                    else:
                        rec.setdefault("unverified_tsv_pages", []).append(n)
                    engines[label] = f"tesseract-{reader.engine}-{reader.lang}-psm{reader.psm}"
                except Exception:
                    errors.add(n)
                    pending.add(n)
        finally:
            if own_reader:
                reader.close()

    chunks = sorted(layers.items(), key=lambda e: (e[0][0], e[0][1] == "ocr"))
    text = SEPARATOR.join(s for _, s in chunks)
    native = sorted(n for n, layer in layers if layer == "text")
    method = "pdf-mixed" if native and ocr else ("pdf-ocr" if ocr else "pdf-text")
    status = "partial" if pending else "ok"
    if not text and errors:
        status = "error"
    elif not text and not pending:
        status = "empty"
    rec.update(method=method, status=status, text=text, chars=len(text),
               page_map=[[n, layer, len(s)] for (n, layer), s in chunks],
               text_pages=native, ocr_pages=sorted(ocr), blank_pages=sorted(blank),
               missing_pages=sorted(pending), failed_pages=sorted(errors),
               confidence=confidence, layout=layout, ocr_engine=engines,
               error="一部のページを処理できません" if errors else "",
               scope=(f"全{rec['pages']}頁、文字層{len(native)}頁、OCR処理{len(ocr)}頁、"
                      f"白紙候補{len(blank)}頁、未処理{len(pending)}頁"))
    if confidence:
        rec["ocr_confidence"] = round(sum(confidence.values()) / len(confidence), 1)
    split_layers(rec)
    return rec


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--ocr", choices=("none", "first", "all"), default="first")
    parser.add_argument("--engine", choices=("cli", "api"), default="cli")
    parser.add_argument("--lang", default="jpn")
    parser.add_argument("--psm", type=int, choices=(1, 3, 6, 11), default=1)
    parser.add_argument("--tessdata", type=Path)
    parser.add_argument("--longest", type=int, default=1500)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--size", type=int)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.destination.exists():
        raise SystemExit("出力先が既にあります。新しい出力先を指定してください。")
    reader = Reader(args.engine, args.lang, args.tessdata, args.psm)
    try:
        prior = json.loads(args.prior.read_text(encoding="utf-8")) if args.prior else None
        record = extract(args.source, mode=args.ocr, reader=reader, prior=prior,
                         expected_size=args.size, expected_sha=args.sha256, longest=args.longest)
        publish(args.destination, record)
        print(record["status"], record["scope"], record["chars"], "文字")
    except Exception:
        raise SystemExit("入力、前回結果、依存関係または出力先を確認してください。") from None
    finally:
        reader.close()
    if record["status"] in {"changed", "error"}:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
