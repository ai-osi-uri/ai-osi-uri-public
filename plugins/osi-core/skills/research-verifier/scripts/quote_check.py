#!/usr/bin/env python3
"""書き写した一文（抜き書き）が、保存した原文の指定の行に一字一句あるかを照らす。

使い方:
  python3 quote_check.py check <claims.json> [--base <原文を置いたフォルダ>]
  python3 quote_check.py find  <原文.txt> "<書き写した一文>"

claims.json は次の形の配列（1件＝主張1つ）:
  [{"id": "C1", "file": "tanshin-2026q2.txt", "line": 120, "end": 121,
    "quote": "売上高は1,234百万円（前年同期比12.3％増）"}]

- file は --base からの相対パス。PDF は先に `pdftotext -layout x.pdf x.txt` で文字にしておく。
- line / end は 1 始まり。指定の行の前後 2 行までを照合の範囲にする（折り返しのずれを吸う）。
- 照合の前に両方を NFKC で揃え、空白と改行を全部取る（全角数字・全角括弧・改行の位置の違いを吸う）。
- 途中を省いたときは「…」で区切る。区切ったかたまりが、その順に範囲の中にあれば合格。
- 数字で終わる一文は、単位が抜けている恐れがあるので注意を出す（不合格にはしない）。
- 1 件でも合わなければ 0 以外で終わる。標準ライブラリだけで動く。
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

MARGIN = 2
SEP = "…"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("−", "-").replace("–", "-").replace("—", "-").replace("ー", "ー")
    return re.sub(r"\s+", "", s)


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").split("\n")


def page_of(lines: list[str], line_no: int) -> int | None:
    """pdftotext が頁の境に入れる改頁文字を数えて、何頁目かを返す（無ければ None）。"""
    if not any("\f" in ln for ln in lines):
        return None
    cur = lines[line_no - 1] if line_no <= len(lines) else ""
    lead = len(cur) - len(cur.lstrip("\f"))
    return sum(ln.count("\f") for ln in lines[: line_no - 1]) + lead + 1


def in_order(pieces: list[str], region: str) -> bool:
    at = 0
    for p in pieces:
        i = region.find(p, at)
        if i < 0:
            return False
        at = i + len(p)
    return True


def locate(lines: list[str], pieces: list[str], span: int = 2 * MARGIN + 1) -> list[tuple[int, int]]:
    """原文のどこにあるかを、いちばん短い行の範囲（1 始まりの 始め, 終わり）で返す。"""
    found: list[tuple[int, int]] = []
    for e in range(len(lines)):
        if not in_order(pieces, norm("".join(lines[max(0, e - span + 1) : e + 1]))):
            continue
        if e > 0 and in_order(pieces, norm("".join(lines[max(0, e - span + 1) : e]))):
            continue  # 1 行前で終わる範囲にすでにある
        st = e
        while not in_order(pieces, norm("".join(lines[st : e + 1]))):
            st -= 1
        found.append((st + 1, e + 1))
    return found


def check_one(base: Path, c: dict) -> tuple[bool, str]:
    cid = c.get("id", "?")
    quote = c.get("quote") or ""
    file = c.get("file")
    line = c.get("line")
    if not quote.strip():
        return False, f"{cid}: 書き写した一文（quote）が空です"
    if not file or not isinstance(line, int) or line < 1:
        return False, f"{cid}: 原文の場所（file と 1 以上の line）がありません"
    path = (base / file).resolve()
    if not path.is_file():
        return False, f"{cid}: 原文 {file} が見つかりません"
    lines = read_lines(path)
    end = c.get("end", line)
    if not isinstance(end, int) or end < line:
        return False, f"{cid}: end が line より前です"
    if line > len(lines):
        return False, f"{cid}: {file} は {len(lines)} 行しかありません（line={line}）"
    lo, hi = max(1, line - MARGIN), min(len(lines), end + MARGIN)
    region = norm("".join(lines[lo - 1 : hi]))
    pieces = [norm(p) for p in quote.split(SEP) if norm(p)]
    pg = page_of(lines, line)
    where = f"{file} {'p.' + str(pg) + ' ' if pg else ''}L{line}" + (f"-{end}" if end != line else "")
    note = ""
    if re.search(r"[0-9０-９]\s*$", quote):
        note = "（注意：数字で終わっています。単位まで書き写したか確かめてください）"
    if in_order(pieces, region):
        return True, f"{cid}: OK  {where}{note}"
    # 別の行にあるなら教える（場所の書き違いと、原文に無いことを分けるため）
    hits = locate(lines, pieces)
    if hits:
        s0, e0 = hits[0]
        return False, f"{cid}: NG  {where} には無く、L{s0}" + (f"-{e0}" if e0 != s0 else "") + " にあります（場所を直す）"
    return False, f"{cid}: NG  {where} にも原文のどこにも、この一文はありません{note}"


def cmd_check(args: list[str]) -> int:
    if not args:
        print(__doc__)
        return 2
    claims = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    base = Path(args[args.index("--base") + 1]) if "--base" in args else Path(args[0]).parent
    passed = 0
    for c in claims:
        ok, msg = check_one(base, c)
        passed += ok
        print(msg)
    print(f"\n{passed} / {len(claims)} 件が原文と一致")
    return 0 if passed == len(claims) else 1


def cmd_find(args: list[str]) -> int:
    if len(args) < 2:
        print(__doc__)
        return 2
    path, quote = Path(args[0]), args[1]
    lines = read_lines(path)
    pieces = [norm(p) for p in quote.split(SEP) if norm(p)]
    hits = locate(lines, pieces)
    for st, en in hits:
        pg = page_of(lines, st)
        rng = f"L{st}" + (f"-{en}" if en != st else "")
        print(f"{path.name} {'p.' + str(pg) + ' ' if pg else ''}{rng}: {lines[st - 1].strip()[:80]}")
    found = bool(hits)
    if not found:
        print("見つかりませんでした")
    return 0 if found else 1


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "find"):
        print(__doc__)
        return 2
    return cmd_check(sys.argv[2:]) if sys.argv[1] == "check" else cmd_find(sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
