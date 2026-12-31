"""Portable validation and search normalization shared with the local catalog."""
import json
import re
import os
import unicodedata
from collections import defaultdict
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

_LIMIT = 40
_SPECIAL = {"topic", "unit", "kind", "role", "format"}
_UNITS = {"", "単体", "一式内の資料", "一式の部品", "投稿・会話の添付", "一括保存・合冊", "保留"}
_UNIT_MAP = {"一括保存": "一括保存・合冊", "投稿の添付": "投稿・会話の添付"}


@contextmanager
def _transaction(con):
    # Works both with an autocommit connection and inside the caller's transaction.
    con.execute("SAVEPOINT catalog_request")
    try:
        yield
    except BaseException:
        con.execute("ROLLBACK TO catalog_request")
        raise
    finally:
        con.execute("RELEASE catalog_request")


def _normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def static_text(row):
    """The searchable metadata shared by the initial import and all later edits."""
    return "\n".join(row[k] or "" for k in
                     ("title", "path", "drive_file_id", "sample_id", "common_term"))


def _vocabulary(con):
    aliases = defaultdict(list)
    for kind, term in con.execute("SELECT kind,term FROM aliases ORDER BY rowid"):
        aliases[kind].append(term)
    kinds = []
    for row in con.execute("""
        SELECT kind AS id,family,name,meaning,boundary,default_role AS role
        FROM kinds ORDER BY rowid"""):
        kinds.append(dict(row, aliases=aliases[row["id"]]))
    roles = [dict(r) for r in con.execute(
        "SELECT role AS id,name,meaning FROM roles ORDER BY role")]
    options = defaultdict(list)
    for axis, opt, label in con.execute("SELECT axis,opt,label FROM options ORDER BY rowid"):
        options[axis].append({"id": opt, "name": label})
    axes = [dict(r, options=options[r["id"]]) for r in con.execute("""
        SELECT axis AS id,name,cardinality AS many,advice AS hint
        FROM axes ORDER BY rowid""") if r["id"] not in _SPECIAL]
    return {"kinds": kinds, "roles": roles, "axes": axes}


def load_tokens(con):
    """Load once per bulk import, never per file."""
    v = _vocabulary(con)
    return {
        "kinds": {k["id"]: "\n".join([k["name"], k["family"], *k["aliases"]])
                  for k in v["kinds"]},
        "roles": {r["id"]: r["name"] for r in v["roles"]},
        "axes": {a["id"]: a["name"] for a in v["axes"]},
        "options": {(a["id"], o["id"]): o["name"]
                    for a in v["axes"] for o in a["options"]},
    }


def build_text(static, data, tokens):
    parts = [static, data["topic"], data["unit"], data["note"]]
    for k in data["kinds"]:
        parts.extend((tokens["kinds"][k["id"]], k["position"]))
    parts.extend(tokens["roles"][r] for r in data["roles"])
    for t in data["tags"]:
        parts.extend((tokens["axes"][t["axis"]],
                      tokens["options"].get((t["axis"], t["opt"]), ""),
                      t["value"], t["position"]))
    return _normalize("\n".join(filter(None, parts)))


def _number(value, name, minimum=1):
    if isinstance(value, str) and len(value) <= 19 and value.isascii() and value.isdecimal():
        value = int(value)
    if type(value) is not int or not minimum <= value < 2**63 - 1:
        raise ValueError(f"{name}が不正です。")
    return value


def _string(value, limit, name):
    if not isinstance(value, str) or "\x00" in value or len(value) > limit:
        raise ValueError(f"{name}は{limit}文字以内の文字列で指定してください。")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{name}に読み取れない文字があります。") from None
    return value


def _unit(row):
    unit = row["find_unit"] or ""
    return _UNIT_MAP.get(unit, unit)


def original(con, row):
    """Only frozen tables contribute to the baseline, even after edits."""
    args = (row["file_key"],)
    kinds = [{"id": k, "position": p or ""} for k, p in con.execute("""
        SELECT kind,position FROM file_kinds WHERE file_key=?
        ORDER BY representative DESC,rowid""", args)]
    roles = list(dict.fromkeys(r[0] for r in con.execute(
        "SELECT role FROM file_roles WHERE file_key=? ORDER BY rowid", args)))
    tags = [{"axis": a, "opt": o or "", "value": v or "", "position": p or ""}
            for a, o, v, p in con.execute("""
                SELECT axis,opt,value,position FROM tags WHERE file_key=?
                ORDER BY tag_id""", args) if a not in _SPECIAL]
    return {"topic": row["topic"] or "", "unit": _unit(row), "note": "",
            "reviewed": False, "kinds": kinds, "roles": roles, "tags": tags}


def _require_fields(row, fields):
    if not isinstance(row, dict) or row.keys() != set(fields.split()):
        raise ValueError("保存内容の項目が正しくありません。画面を読み直してください。")


def _choice(value, choices, name):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{name}の選択肢を確認してください。")


def _validate(data, tokens):
    _require_fields(data, "topic unit note reviewed kinds roles tags")
    _string(data["topic"], 1000, "主題")
    _string(data["note"], 4000, "メモ")
    _choice(data["unit"], _UNITS, "探す単位")
    if not isinstance(data["reviewed"], bool):
        raise ValueError("確認状態が不正です。")
    for field, limit in (("kinds", 256), ("roles", len(tokens["roles"])), ("tags", 512)):
        if not isinstance(data[field], list) or len(data[field]) > limit:
            raise ValueError("分類の形式または件数が不正です。")
    kinds = set()
    for k in data["kinds"]:
        _require_fields(k, "id position")
        _choice(k["id"], tokens["kinds"], "資料の種類")
        pos = _string(k["position"], 500, "資料内の位置")
        pair = k["id"], pos
        if pair in kinds:
            raise ValueError("同じ位置に同じ資料の種類が重複しています。")
        kinds.add(pair)
    for role in data["roles"]:
        _choice(role, tokens["roles"], "役割")
    if len(set(data["roles"])) != len(data["roles"]):
        raise ValueError("同じ役割が重複しています。")
    tags = set()
    for t in data["tags"]:
        _require_fields(t, "axis opt value position")
        _choice(t["axis"], tokens["axes"], "分類軸")
        opt = _string(t["opt"], 100, "選択肢")
        val = _string(t["value"], 2000, "分類の記入値")
        pos = _string(t["position"], 500, "分類の位置")
        if opt and (t["axis"], opt) not in tokens["options"]:
            raise ValueError("選択肢が分類軸と一致しません。")
        if not opt and not val.strip():
            raise ValueError("分類を選択するか、値を記入してください。")
        key = t["axis"], opt, val, pos
        if key in tags:
            raise ValueError("同じ分類が重複しています。")
        tags.add(key)
