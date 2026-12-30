#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Recount the published aggregate tables. No history, model, or network access."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parent.parent / "docs/data"
SIZE = {"80": 80, "24": 24, "contrast": 24, "focus": 72, "test": 24}
GROUPS = {"triage": ("focus",), "cross": ("80", "24", "contrast"), "tuned": tuple(SIZE)}


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(test, label):
    if not test:
        raise ValueError("集計の整合性を確認してください。" + label)


def initial():
    runs = rows("initial-runs")
    print("初回　Codex CLI 実例80件　誤候補 / 見送り（それぞれ3回）")
    for model in ("gpt-6-luna", "gpt-6.1-terra"):
        for effort in ("low", "medium", "high", "xhigh", "max"):
            key = model + "-" + effort
            matches = sorted(
                (r for r in runs if r["dataset"] == "80" and r["method"] == key),
                key=lambda r: r["trial"],
            )
            require([r["trial"] for r in matches] == list("123"), key)
            print(
                key,
                [int(r["false_archive"]) for r in matches],
                [int(r["missed"]) for r in matches],
            )
    print(
        "初回の集計表にある API 試行のみ USD",
        round(sum(float(r["USD"] or 0) for r in runs), 8),
    )


def mistakes(cells, positive="A"):
    false = sum(
        n for (ref, pred), n in cells.items() if ref != positive and pred == positive
    )
    missed = sum(
        n for (ref, pred), n in cells.items() if ref == positive and pred != positive
    )
    return false, missed


def decisions():
    data = rows("decisions")
    tokens = Counter()
    print("\nDecisions と対照手法　誤候補 / 見送り / 入力")
    for group in ("80", "24"):
        for method in ("lexical", "gate", "six", "two"):
            cells = Counter()
            total = 0
            for row in data:
                if (row["group"], row["method"]) != (group, method):
                    continue
                cells[row["ref"], row["pred"]] += int(row["count"])
                total += int(row["tokens"])
            require(cells.total() == SIZE[group], group + method)
            tokens[method] += total
            print(group, method, *mistakes(cells, "1"), total)
    contrast = rows("contrasts")
    require(len(contrast) == 24, "対照例の数")
    for a, b in zip(contrast[::2], contrast[1::2]):
        require(
            a["id"] == b["id"]
            and {a["fulfilled"], b["fulfilled"]} == {"1", "0"}
            and Counter(a["task"] + a["note"]) == Counter(b["task"] + b["note"]),
            "対照例の組",
        )
    for col in ("two_complete", "six_complete"):
        hits = [r["fulfilled"] == r[col] for r in contrast]
        print(
            "対照",
            col,
            "正答",
            sum(hits),
            "/ 24　両方正解",
            sum(a and b for a, b in zip(hits[::2], hits[1::2])),
            "/ 12",
        )
    repeats = rows("recheck")
    check = sum(int(r["requests"]) for r in repeats)
    require(check == 11 and all(r["conflict"] == "refusal" for r in repeats), "再照会")
    direct = sum(
        int(r["count"])
        for r in data
        if r["method"] in ("two", "six") and int(r["tokens"])
    )
    all_tokens = (
        tokens["six"]
        + tokens["two"]
        + sum(int(r["input"]) for r in repeats)
        + sum(int(r["two_tokens"]) + int(r["six_tokens"]) for r in contrast)
    )
    require(
        all_tokens == 218059 and direct + 2 * len(contrast) + check == 237,
        "Decisions 入力数・リクエスト数",
    )
    return all_tokens * 0.1 / 1e6


def usd(row):
    inp, read, short, long, out, reason = [
        int(row[k])
        for k in ("input", "read", "write30", "write12", "output", "reasoning")
    ]
    price, cached = {"gpt-6-luna": (0.1, 0.01), "gpt-6.1-terra": (1, 0.05)}[
        row["model"]
    ]
    normal = inp - read - short - long
    require(normal >= 0 and 0 <= reason <= out, "トークン内訳")
    return (
        (normal + short * 1.25 + long * 2.5 + 5 * out) * price + read * cached
    ) / 1e6


def responses():
    usage = rows("usage")
    require(sum(int(r["requests"]) for r in usage) == 162, "Responses リクエスト数")
    billed = {(r["experiment"], r["method"], int(r["rep"])): usd(r) for r in usage}
    require(len(usage) == len(billed), "利用量の重複")
    tables = defaultdict(Counter)
    for r in rows("labels"):
        key = (r["experiment"], r["method"], int(r["rep"]), r["group"])
        tables[key][r["ref"], r["pred"]] += int(r["count"])
    methods = {
        "agree": ("luna-low", "terra-low"),
        "recheck-A": ("luna-low", "recheck-A"),
        "recheck-Q": ("luna-low", "recheck-Q"),
        "recheck-AQ": ("luna-low", "recheck-A", "recheck-Q"),
    }
    print(
        "\nResponses　誤候補 / 見送り / 平均 USD　cross は実例80件を採点し、料金は全128件分"
    )
    for experiment, method in sorted({k[:2] for k in tables}):
        false, missed, price, matched = [], [], [], []
        for rep in range(1, 4):
            combined = Counter()
            for group in GROUPS[experiment]:
                cells = tables[experiment, method, rep, group]
                require(
                    cells.total() == SIZE[group], f"{experiment} {method} {rep} {group}"
                )
                if experiment != "cross" or group == "80":
                    combined.update(cells)
            errors, skipped = mistakes(combined)
            false.append(errors)
            missed.append(skipped)
            price.append(
                sum(billed[experiment, m, rep] for m in methods.get(method, (method,)))
            )
            if experiment == "triage":
                matched.append(
                    sum(n for (ref, pred), n in combined.items() if ref == pred)
                )
            if experiment == "tuned" and method == "terra-low":
                require(
                    sum(n for (ref, pred), n in combined.items() if ref == "A") == 107,
                    "候補の分母",
                )
                require(
                    sum(n for (ref, pred), n in combined.items() if pred == "veto")
                    == 30,
                    "事前保護の数",
                )
                require((errors, skipped) == (0, [1, 1, 2][rep - 1]), "Terra low 追試")
        print(
            experiment,
            method,
            false,
            missed,
            f"{mean(price):.6f}",
            "6分類の一致 " + str(matched) if matched else "",
        )
    # Share the first pass when evaluating several alternative routing rules.
    return sum(billed.values())


def main():
    synthetic = rows("synthetic")
    require(
        Counter(x["dataset"] for x in synthetic)
        == {k: n for k, n in SIZE.items() if k != "80"},
        "作例の件数",
    )
    initial()
    d = decisions()
    r = responses()
    print(f"\n追試 USD　Decisions {d:.8f} ＋ Responses {r:.8f} ＝ {d + r:.8f}")
    monthly = (503 * (8000 + 500 * 5) + 101 * (32000 + 1000 * 5)) / 1e6
    print(f"月額の例 USD　通常 {monthly:.4f} ／ 50% 換算 {monthly / 2:.5f}")


if __name__ == "__main__":
    main()
