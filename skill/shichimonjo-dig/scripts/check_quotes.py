#!/usr/bin/env python3
"""七文書 dig の引用の機械照合。

  python3 check_quotes.py --out <dig の出力 dir> <部>...          # quotes-<部>.tsv と <部>-notes.md
  python3 check_quotes.py --out <dig の出力 dir> --tsv spec-quotes.tsv   # 設計書が引く文だけ

tsv は 1 行 1 引用: file<TAB>line<TAB>quote (file は --data 相対、拡張子つき)。
ok = quote がその行に部分一致。既出 = 兄弟の dig (--prior-root の下、この dig は除く) の
quotes*.tsv / spec-quotes.tsv / kishutsu*.tsv と (file, line) が重なる行。
原典は読むだけ。何も書かない。ng・列数違い・既出・見出し欠けのどれかがあれば exit 1。
"""
import argparse, glob, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True, help="dig の出力 dir")
ap.add_argument("--data", default="/home/dev/MyDocuments/七文書", help="原典の根")
ap.add_argument("--prior-root", default=None, help="先行の dig が並ぶ dir (既定: --out の親)")
ap.add_argument("--tsv", action="append", default=[], help="--out 相対の tsv を名指しで照合 (notes は見ない・既出は数えるだけ)")
ap.add_argument("parts", nargs="*")
a = ap.parse_args()
OUT = os.path.realpath(a.out)
D = os.path.realpath(a.prior_root) if a.prior_root else os.path.dirname(OUT)

prior = set()
for pat in ("quotes*.tsv", "spec-quotes.tsv", "kishutsu*.tsv"):
    for p in glob.glob(os.path.join(D, "*", pat)):
        if os.path.realpath(os.path.dirname(p)) == OUT:
            continue
        for l in open(p, encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 2:
                prior.add((f[0], f[1]))

_cache = {}
def line_of(rel, n):
    if rel not in _cache:
        _cache[rel] = open(os.path.join(a.data, rel), encoding="utf-8").read().split("\n")
    return _cache[rel][n - 1]

def check(path):
    ok = ng = cols = dup = 0; bad = []
    for l in open(path, encoding="utf-8"):
        if not l.strip():
            continue
        f = l.rstrip("\n").split("\t")
        if len(f) != 3:
            cols += 1; continue
        try:
            n = int(f[1]); hit = n >= 1 and bool(f[2]) and f[2] in line_of(f[0], n)
        except Exception:
            hit = False
        ok += hit; ng += not hit
        if not hit: bad.append(f[:2])
        dup += (f[0], f[1]) in prior
    return ok, ng, cols, dup, bad

fail = False
if not a.parts and not a.tsv:
    ap.error("部 か --tsv を 1 つ以上")
for part in a.parts:
    ok, ng, cols, dup, bad = check(os.path.join(OUT, f"quotes-{part}.tsv"))
    try:
        notes = open(os.path.join(OUT, f"{part}-notes.md"), encoding="utf-8").read()
    except OSError:
        notes = None
    head = notes is not None and "## §検索ログ" in notes
    print(part, "ok", ok, "ng", ng, "列数違い", cols, "既出と重なり", dup,
          "検索ログ見出し", head, "notes字数", len(notes) if notes is not None else "notes無し", bad[:5])
    fail |= bool(ng or cols or dup or not head)
for name in a.tsv:
    ok, ng, cols, dup, bad = check(os.path.join(OUT, name))
    print(name, "ok", ok, "ng", ng, "列数違い", cols, "既出と重なり(参考)", dup, bad[:5])
    fail |= bool(ng or cols)
print("先行の (file, line)", len(prior), "件を", D, "から読んだ")
sys.exit(1 if fail else 0)
