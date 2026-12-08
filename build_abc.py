#!/usr/bin/env python3
"""ABC判定まとめのmdから abc.html を作る。

使い方:
    python3 build_abc.py final-100-abc-20261207.md ranking-100-20261207.md
    python3 build_abc.py final.md ranking.md -o abc.html

ランキングのmdは、C判定の一覧に商品名とランキング上の差額を付けるために使う。
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

from build import parse as parse_ranking

C_ITEM = re.compile(r"#(\d+)\(([-+][\d,]+)(?:\s*※([^)]*))?\)")


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    """**太字** だけ対応。"""
    out = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)


def is_num(s):
    return re.fullmatch(r"[-+]?[\d,]+", s.strip()) is not None


def render_table(lines):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    head, body = rows[0], [r for r in rows[2:]]
    def numeric(i):
        vals = [r[i] for r in body if i < len(r) and r[i]]
        return bool(vals) and sum(is_num(v) for v in vals) * 2 > len(vals)
    num_cols = {i for i in range(len(head)) if numeric(i)}
    th = "".join(f'<th class="sortable{" num" if i in num_cols else ""}" data-col="{i}">{esc(h)}</th>'
                 for i, h in enumerate(head))
    trs = []
    for r in body:
        tds = []
        for i, c in enumerate(r):
            cls = []
            if i in num_cols:
                cls.append("num")
                if c.startswith("+"):
                    cls.append("pos")
                elif c.startswith("-"):
                    cls.append("neg")
            tds.append(f'<td class="{" ".join(cls)}">{inline(c)}</td>')
        trs.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="table-wrap"><table class="stable"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def render_block(lines):
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            out.append(render_table(lines[i:j]))
            i = j
        elif l.strip().startswith("- "):
            j = i
            items = []
            while j < len(lines) and lines[j].strip().startswith("- "):
                items.append(f"<li>{inline(lines[j].strip()[2:])}</li>")
                j += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            i = j
        elif l.strip():
            out.append(f"<p>{inline(l.strip())}</p>")
            i += 1
        else:
            i += 1
    return "\n".join(out)


def parse_sections(md):
    title, meta, sections, cur = "", [], [], None
    for line in md.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            cur = {"h": line[3:].strip(), "lines": []}
            sections.append(cur)
        elif cur is None:
            if line.strip():
                meta.append(line.strip())
        else:
            cur["lines"].append(line)
    return title, meta, sections


def grade_counts(md):
    counts = {}
    for g in "ABC":
        m = re.search(rf"\*\*{g}[^：*\n]{{0,4}}：(\d+)件", md)
        if m:
            counts[g] = m.group(1)
    return counts


NAV = [('./', '差額ランキング TOP100'), ('abc.html', 'ABC判定 TOP100'), ('abc-rest.html', 'ABC判定 残り＋新規入り'), ('abc-new-20261208.html', '新規入り 12/8'), ('abc-new-20261209.html', '新規入り 12/9'), ('store-research.html', '店舗仕入れ候補')]


def nav_html(cur):
    return "<nav>" + "".join(
        f'<a{" class=\"cur\"" if h == cur else ""} href="{h}">{l}</a>' for h, l in NAV) + "</nav>"


def to_num(s):
    t = re.sub(r"[,+¥円\s]", "", s or "")
    t = t.replace("−", "-").replace("－", "-")
    return int(t) if re.fullmatch(r"-?\d+", t) else None


def store_kind(seller):
    s = seller or ""
    if re.search(r"Yahoo|ヤフー|イーベスト|ECJOY!$", s) and "楽天" not in s:
        return "Yahoo!"
    if "楽天" in s:
        return "楽天"
    if "Amazon" in s:
        return "Amazon"
    if re.search(r"Qoo10|Q10", s):
        return "Qoo10"
    return "その他"


def collect_items(sections, by_rank):
    """A表・B表・送料で消える表・保留表・C一覧から、1商品1件の一覧を作る。"""
    items, seen = [], set()

    def grade_of(h):
        if h.startswith("A判定"):
            return "A"
        if h.startswith("B判定"):
            return "B"
        if "送料で消える" in h:
            return "C"
        if h.startswith("判定保留"):
            return "保留"
        return None

    for sec in sections:
        g = grade_of(sec["h"])
        if not g:
            continue
        tl = [l for l in sec["lines"] if l.strip().startswith("|")]
        if len(tl) < 3:
            continue
        head = [c.strip() for c in tl[0].strip().strip("|").split("|")]

        def col(row, *names):
            for i, h in enumerate(head):
                if any(h.startswith(n) for n in names) and i < len(row):
                    return row[i]
            return ""

        for l in tl[2:]:
            row = [c.strip() for c in l.strip().strip("|").split("|")]
            rank = to_num(col(row, "#"))
            if rank is None or rank in seen:
                continue
            seen.add(rank)
            rr = by_rank.get(rank, {})
            buy, sale = to_num(col(row, "最高買取")), to_num(col(row, "販売価格"))
            cash = to_num(col(row, "現金差額"))
            if cash is None and buy is not None and sale is not None:
                cash = buy - sale
            pt = to_num(col(row, "ポイント"))
            ptdiff = to_num(col(row, "ポイント込差額"))
            if ptdiff is None and g == "B":
                m = re.search(r"([-+]?[\d,]+)$", col(row, "ポイント込差額"))
                ptdiff = to_num(m.group(1)) if m else None
            seller = col(row, "販売店") or rr.get("seller", "")
            note = col(row, "備考", "理由")
            items.append(dict(rank=rank, name=col(row, "商品") or rr.get("name", ""), grade=g,
                              buy=buy, sale=sale, pt=pt, cash=cash, ptdiff=ptdiff,
                              seller=seller, note=note, shipgone=("送料で消える" in sec["h"])))
    for sec in sections:
        if not sec["h"].startswith("C判定"):
            continue
        for line in sec["lines"]:
            for rank, diff, note in C_ITEM.findall(line):
                rank = int(rank)
                if rank in seen:
                    continue
                seen.add(rank)
                rr = by_rank.get(rank, {})
                m = re.search(r"ポイント込み?([-+][\d,]+)", note or "")
                items.append(dict(rank=rank, name=rr.get("name", ""), grade="C", buy=None, sale=None, pt=None,
                                  cash=int(diff.replace(",", "")), ptdiff=to_num(m.group(1)) if m else None,
                                  seller=rr.get("seller", ""), note=(note or "").strip(), shipgone=False))
    for it in items:
        it["store"] = store_kind(it["seller"])
        n = it["note"]
        b = []
        if it["grade"] == "A":
            b.append(("未確定", "a"))
        if it["grade"] == "B" and it["store"] == "Yahoo!":
            b.append(("Yahoo!還元頼み", "b"))
        if it["shipgone"] or re.search(r"送料.{0,8}(消え|マイナス|−)", n):
            b.append(("送料で消える", "w"))
        if re.search(r"突出|1社だけ", n):
            b.append(("買取1社・突出", "w"))
        if re.search(r"トントン", n):
            b.append(("実質トントン", "m"))
        if re.search(r"Amazon.{0,12}未確認|在庫未確認", n):
            b.append(("在庫未確認", "m"))
        if re.search(r"日前の価格", n):
            b.append(("古い高値あり", "m"))
        it["badges"] = b
        it["profit"] = it["ptdiff"] if it["ptdiff"] is not None else it["cash"]
    return items


LIST_HTML = """<section id="list" class="list">
  <h2>一覧</h2>
  <div class="tools">
    <div class="seg" id="sortSeg">
      <button data-sort="profit" class="on">ポイント込み利益順</button><button data-sort="cash">現金差額順</button><button data-sort="rank">ランキング順</button>
    </div>
    <div class="chips" id="gradeChips"><span class="lab">判定</span></div>
    <div class="chips" id="storeChips"><span class="lab">販売店</span></div>
    <input id="q" type="search" placeholder="商品名で絞り込み" autocomplete="off">
  </div>
  <p class="sub" id="lcount"></p>
  <ol class="rows" id="rows"></ol>
  <p class="sub">利益は「ポイント込み差額」（ポイントは買取Xの予想還元で未確認）。ポイント込みが出ていない商品は現金差額で並べている。詳しい表は下にそのまま残してある。</p>
</section>"""


def build(md, ranking_rows, cur="abc.html"):
    title, meta, sections = parse_sections(md)
    by_rank = {r["rank"]: r for r in ranking_rows}
    counts = grade_counts(md)
    items = collect_items(sections, by_rank)

    body = []
    c_rows = []
    for sec in sections:
        text = "\n".join(sec["lines"])
        h = sec["h"]
        if h.startswith("C判定") and C_ITEM.search(text):
            for line in sec["lines"]:
                group = "選ばれた26件" if "選ばれた" in line else ("残り74件" if "残り" in line else "")
                for rank, diff, note in C_ITEM.findall(line):
                    r = by_rank.get(int(rank), {})
                    c_rows.append({
                        "rank": int(rank),
                        "name": r.get("name", ""),
                        "cash": int(diff.replace(",", "")),
                        "rdiff": r.get("diff"),
                        "note": (note or "").strip(),
                        "group": group,
                    })
            foot = [l for l in sec["lines"] if l.strip() and not C_ITEM.search(l)]
            body.append(f'<section id="c"><h2>{esc(h)}</h2>'
                        f'<p class="sub">{len(c_rows)}件。列見出しで並べ替えできる。「ランキング差額」は買取Xのポイント込み差額、「現金差額」は今回の調査結果。</p>'
                        f'<div class="table-wrap"><table id="ctable"><thead><tr>'
                        f'<th class="num sortable" data-key="rank">#</th><th class="sortable" data-key="name">商品</th>'
                        f'<th class="num sortable" data-key="rdiff">ランキング差額</th><th class="num sortable" data-key="cash">現金差額</th>'
                        f'<th>備考</th></tr></thead><tbody id="cbody"></tbody></table></div>'
                        + render_block(foot) + "</section>")
            continue
        cls = ""
        if h.startswith("A判定"):
            cls = "grade-a"
        elif h.startswith("B判定"):
            cls = "grade-b"
        elif h.startswith("結論"):
            cls = "conclusion"
        elif h.startswith("追記"):
            cls = "addendum"
        hint = '<p class="sub">列見出しを押すと並べ替えできる（数字の列は1回目が大きい順）。</p>' if "|" in text else ""
        body.append(f'<section class="{cls}"><h2>{esc(h)}</h2>{hint}{render_block(sec["lines"])}</section>')

    cards = "".join(
        f'<a class="card g{g.lower()}" href="#{ {"A": "a", "B": "b", "C": "c"}[g] }"><span class="g">{g}</span><span class="n">{counts.get(g, "?")}</span><span class="u">件</span></a>'
        for g in "ABC"
    )
    # A/B のセクションにアンカーを付ける
    page_body = "\n".join(body)
    page_body = page_body.replace('<section class="grade-a">', '<section class="grade-a" id="a">', 1)
    page_body = page_body.replace('<section class="grade-b">', '<section class="grade-b" id="b">', 1)

    return (TEMPLATE
            .replace("__NAV__", nav_html(cur))
            .replace("__TITLE__", esc(title or "ABC判定"))
            .replace("__META__", "".join(f"<p>{inline(m)}</p>" for m in meta))
            .replace("__CARDS__", cards)
            .replace("__LIST__", LIST_HTML)
            .replace("__LDATA__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__BODY__", page_body)
            .replace("__CDATA__", json.dumps(c_rows, ensure_ascii=False).replace("</", "<\\/")))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #f7f7f5; --card: #fff; --text: #1d1d1f; --muted: #6b6b70; --line: #e4e4e0;
    --accent: #0a7d4f; --head: #fafaf8; --neg: #b3261e;
    --a: #0a7d4f; --a-bg: #e8f5ee; --b: #9a6700; --b-bg: #fdf4dc; --c: #6b6b70; --c-bg: #efefec;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #151517; --card: #1e1e21; --text: #ececee; --muted: #9a9aa2; --line: #2e2e33;
      --accent: #3ccf8e; --head: #232327; --neg: #ff8a80;
      --a: #3ccf8e; --a-bg: #1c2b24; --b: #e3b341; --b-bg: #2d2615; --c: #9a9aa2; --c-bg: #26262a;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Noto Sans JP", "Yu Gothic UI", sans-serif;
    font-size: 14px; line-height: 1.6; }
  .wrap { max-width: 1100px; margin: 0 auto; padding: 20px 16px 48px; }
  nav { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 16px; padding: 4px;
    background: var(--card); border: 1px solid var(--line); border-radius: 10px; width: fit-content; max-width: 100%; }
  nav a { padding: 6px 14px; border-radius: 7px; font-size: 14px; color: var(--muted); text-decoration: none; }
  nav a:hover { color: var(--text); background: var(--bg); }
  nav a.cur { color: #fff; background: var(--accent); font-weight: 600; }
  h1 { font-size: 20px; margin: 0 0 6px; }
  .meta p { margin: 0; color: var(--muted); font-size: 12px; }
  .cards { display: flex; gap: 10px; margin: 16px 0 8px; flex-wrap: wrap; }
  .card { flex: 1 1 120px; display: flex; align-items: baseline; gap: 8px; padding: 12px 16px;
    border-radius: 10px; text-decoration: none; color: inherit; border: 1px solid var(--line); background: var(--card); }
  .card .g { font-weight: 700; font-size: 16px; width: 1.6em; height: 1.6em; border-radius: 6px;
    display: inline-flex; align-items: center; justify-content: center; }
  .card .n { font-size: 28px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .card .u { color: var(--muted); }
  .ga .g { background: var(--a-bg); color: var(--a); }
  .gb .g { background: var(--b-bg); color: var(--b); }
  .gc .g { background: var(--c-bg); color: var(--c); }
  section { margin-top: 28px; }
  h2 { font-size: 16px; margin: 0 0 8px; padding-left: 10px; border-left: 4px solid var(--line); }
  .grade-a h2 { border-color: var(--a); }
  .grade-b h2 { border-color: var(--b); }
  #c h2 { border-color: var(--c); }
  .conclusion { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
  .conclusion h2 { border: none; padding: 0; }
  .addendum { background: var(--b-bg); border-radius: 10px; padding: 14px 16px; }
  .addendum h2 { border: none; padding: 0; }
  ul { margin: 0; padding-left: 1.3em; }
  li { margin: 2px 0; }
  p { margin: 6px 0; }
  .sub { color: var(--muted); font-size: 12px; }
  .table-wrap { background: var(--card); border: 1px solid var(--line); border-radius: 10px; overflow-x: auto; margin: 8px 0; }
  table { border-collapse: collapse; width: 100%; min-width: 640px; }
  th, td { padding: 7px 10px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
  th { background: var(--head); font-size: 12px; color: var(--muted); font-weight: 600; white-space: nowrap; }
  tr:last-child td { border-bottom: none; }
  .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.pos { color: var(--accent); font-weight: 600; }
  td.neg { color: var(--neg); }
  th.sortable { cursor: pointer; user-select: none; }
  th.sortable::after { content: " ↕"; opacity: .35; }
  th.asc::after { content: " ↑"; opacity: 1; }
  th.desc::after { content: " ↓"; opacity: 1; }
  td.note { color: var(--muted); font-size: 12px; }
  td.name a { color: inherit; text-decoration: none; }
  td.name a:hover { text-decoration: underline; }
  /* 一覧 */
  .list .tools { display: flex; flex-direction: column; gap: 10px; background: var(--card); border: 1px solid var(--line);
    border-radius: 12px; padding: 12px; }
  .seg { display: inline-flex; flex-wrap: wrap; gap: 4px; padding: 3px; background: var(--bg); border: 1px solid var(--line);
    border-radius: 14px; width: fit-content; max-width: 100%; }
  .seg button { border: 0; background: transparent; color: var(--muted); font: inherit; font-size: 13px;
    padding: 6px 14px; border-radius: 999px; cursor: pointer; }
  .seg button.on { background: var(--accent); color: #fff; font-weight: 600; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .chips .lab { font-size: 12px; color: var(--muted); margin-right: 2px; min-width: 3.5em; }
  .chips button { border: 1px solid var(--line); background: var(--card); color: var(--text); font: inherit; font-size: 13px;
    padding: 4px 12px; border-radius: 999px; cursor: pointer; }
  .chips button.on { border-color: var(--accent); background: var(--a-bg); color: var(--accent); font-weight: 600; }
  .chips button .c { color: var(--muted); font-size: 11px; margin-left: 4px; }
  #q { font: inherit; font-size: 14px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 8px;
    background: var(--bg); color: var(--text); max-width: 360px; }
  ol.rows { list-style: none; margin: 8px 0; padding: 0; background: var(--card); border: 1px solid var(--line); border-radius: 12px; }
  ol.rows li { display: grid; grid-template-columns: 2.4em 1fr auto; gap: 10px; align-items: center;
    padding: 10px 14px; border-bottom: 1px solid var(--line); margin: 0; }
  ol.rows li:last-child { border-bottom: none; }
  .pos-n { width: 1.9em; height: 1.9em; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: var(--muted); background: var(--bg); }
  li:nth-child(-n+3) .pos-n { background: var(--accent); color: #fff; }
  .mid { min-width: 0; }
  .mid .nm { font-weight: 600; font-size: 14px; color: inherit; text-decoration: none; display: block;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .mid .nm:hover { text-decoration: underline; }
  .mid .meta2 { font-size: 12px; color: var(--muted); margin-top: 2px; display: flex; flex-wrap: wrap; gap: 4px 8px; align-items: center; }
  .bd { font-size: 11px; padding: 1px 8px; border-radius: 4px; font-weight: 600; white-space: nowrap; }
  .bd.ga { background: var(--a-bg); color: var(--a); } .bd.gb { background: var(--b-bg); color: var(--b); }
  .bd.gc, .bd.m { background: var(--c-bg); color: var(--c); } .bd.g保留 { background: var(--c-bg); color: var(--c); }
  .bd.b { background: var(--b-bg); color: var(--b); } .bd.a { background: var(--a-bg); color: var(--a); }
  .bd.w { background: color-mix(in srgb, var(--neg) 12%, transparent); color: var(--neg); }
  .mid details { margin-top: 3px; font-size: 12px; color: var(--muted); }
  .mid details summary { cursor: pointer; width: fit-content; }
  .rt { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .rt .big { font-size: 18px; font-weight: 700; }
  .rt .big.pos { color: var(--accent); } .rt .big.neg { color: var(--neg); }
  .rt .lbl { font-size: 11px; color: var(--muted); display: block; }
  .rt .sm { font-size: 12px; color: var(--muted); }
  .rt .sm.neg { color: var(--neg); }
  @media (max-width: 560px) {
    ol.rows li { grid-template-columns: 2em 1fr; }
    .rt { grid-column: 2; text-align: left; display: flex; gap: 10px; align-items: baseline; }
    .rt .lbl { display: inline; }
    .mid .nm { white-space: normal; }
  }
</style>
</head>
<body>
<div class="wrap">
  __NAV__
  <h1>__TITLE__</h1>
  <div class="meta">__META__</div>
  <div class="cards">__CARDS__</div>
  __LIST__
  __BODY__
</div>
<script>
const C = __CDATA__;
const yen = n => (n == null ? "—" : (n > 0 ? "+" : "") + n.toLocaleString("ja-JP"));
let key = "rank", dir = 1;
function render() {
  const rows = [...C].sort((a, b) => {
    const x = a[key], y = b[key];
    if (x == null) return 1; if (y == null) return -1;
    return (typeof x === "number" ? x - y : x.localeCompare(y, "ja")) * dir || a.rank - b.rank;
  });
  document.getElementById("cbody").replaceChildren(...rows.map(r => {
    const tr = document.createElement("tr");
    const td = (t, c) => { const e = document.createElement("td"); e.className = c || ""; e.textContent = t; return e; };
    const n = document.createElement("td"); n.className = "name";
    const a = document.createElement("a");
    a.href = "https://www.google.com/search?q=" + encodeURIComponent(r.name);
    a.target = "_blank"; a.rel = "noopener"; a.textContent = r.name || "（ランキングに該当なし）";
    n.appendChild(a);
    tr.append(td(r.rank, "num"), n, td(yen(r.rdiff), "num pos"), td(yen(r.cash), "num " + (r.cash < 0 ? "neg" : "pos")), td(r.note, "note"));
    return tr;
  }));
}
document.querySelectorAll("#ctable th.sortable").forEach(th => th.addEventListener("click", () => {
  const k = th.dataset.key;
  if (k === key) dir = -dir; else { key = k; dir = (k === "cash" || k === "rdiff") ? -1 : 1; }
  document.querySelectorAll("#ctable th.sortable").forEach(h => h.classList.remove("asc", "desc"));
  th.classList.add(dir === 1 ? "asc" : "desc");
  render();
}));
document.querySelector('#ctable th[data-key="rank"]').classList.add("asc");
render();

// A表・B表などの静的な表：見出しを押すと並べ替え（数字の列は1回目が大きい順）
const numOf = s => { const t = s.replace(/[,+¥円\s]/g, ""); return /^-?\d+(\.\d+)?$/.test(t) ? parseFloat(t) : null; };
document.querySelectorAll("table.stable").forEach(table => {
  const tbody = table.tBodies[0];
  const orig = [...tbody.rows];
  let col = null, sdir = 1;
  table.querySelectorAll("th.sortable").forEach(th => th.addEventListener("click", () => {
    const c = +th.dataset.col;
    if (c === col) sdir = -sdir; else { col = c; sdir = th.classList.contains("num") ? -1 : 1; }
    table.querySelectorAll("th.sortable").forEach(h => h.classList.remove("asc", "desc"));
    th.classList.add(sdir === 1 ? "asc" : "desc");
    const rows = [...orig].sort((a, b) => {
      const x = a.cells[c] ? a.cells[c].textContent.trim() : "", y = b.cells[c] ? b.cells[c].textContent.trim() : "";
      const nx = numOf(x), ny = numOf(y);
      if (nx !== null && ny !== null) return (nx - ny) * sdir || orig.indexOf(a) - orig.indexOf(b);
      if (nx === null && ny !== null) return 1;
      if (ny === null && nx !== null) return -1;
      return x.localeCompare(y, "ja") * sdir || orig.indexOf(a) - orig.indexOf(b);
    });
    tbody.replaceChildren(...rows);
  }));
});

// ---- 一覧（並べ替え・絞り込み） ----
const L = __LDATA__;
const st = { sort: "profit", grade: "すべて", store: "すべて", q: "" };
try { const sv = JSON.parse(localStorage.getItem("abc-list-" + location.pathname) || "{}"); Object.assign(st, sv, { q: "" }); } catch (e) {}
function mkChips(id, key, vals) {
  const box = document.getElementById(id);
  ["すべて", ...vals].forEach(v => {
    const b = document.createElement("button");
    const n = v === "すべて" ? L.length : L.filter(x => x[key] === v).length;
    b.innerHTML = ""; b.append(v); const c = document.createElement("span"); c.className = "c"; c.textContent = n; b.append(c);
    b.dataset.v = v;
    b.addEventListener("click", () => { st[key] = v; save(); drawList(); });
    box.append(b);
  });
}
const grades = ["A", "B", "C", "保留"].filter(g => L.some(x => x.grade === g));
const stores = ["Yahoo!", "楽天", "Amazon", "Qoo10", "その他"].filter(s => L.some(x => x.store === s));
if (!grades.includes(st.grade)) st.grade = "すべて";
if (!stores.includes(st.store)) st.store = "すべて";
mkChips("gradeChips", "grade", grades);
mkChips("storeChips", "store", stores);
function save() { try { localStorage.setItem("abc-list-" + location.pathname, JSON.stringify({ sort: st.sort, grade: st.grade, store: st.store })); } catch (e) {} }
document.querySelectorAll("#sortSeg button").forEach(b => b.addEventListener("click", () => { st.sort = b.dataset.sort; save(); drawList(); }));
document.getElementById("q").addEventListener("input", e => { st.q = e.target.value.trim().toLowerCase(); drawList(); });
function drawList() {
  document.querySelectorAll("#sortSeg button").forEach(b => b.classList.toggle("on", b.dataset.sort === st.sort));
  document.querySelectorAll("#gradeChips button").forEach(b => b.classList.toggle("on", b.dataset.v === st.grade));
  document.querySelectorAll("#storeChips button").forEach(b => b.classList.toggle("on", b.dataset.v === st.store));
  let rows = L.filter(x => (st.grade === "すべて" || x.grade === st.grade) && (st.store === "すべて" || x.store === st.store)
    && (!st.q || (x.name + " " + x.seller).toLowerCase().includes(st.q)));
  const k = st.sort;
  rows.sort((a, b) => k === "rank" ? a.rank - b.rank
    : ((b[k] ?? -1e12) - (a[k] ?? -1e12)) || a.rank - b.rank);
  document.getElementById("lcount").textContent = rows.length + "件表示（全" + L.length + "件）";
  document.getElementById("rows").replaceChildren(...rows.map((x, i) => {
    const li = document.createElement("li");
    const el = (t, c, txt) => { const e = document.createElement(t); if (c) e.className = c; if (txt != null) e.textContent = txt; return e; };
    li.append(el("span", "pos-n", String(i + 1)));
    const mid = el("div", "mid");
    const a = el("a", "nm", x.name || "（ランキングに該当なし）");
    a.href = "https://www.google.com/search?q=" + encodeURIComponent(x.name); a.target = "_blank"; a.rel = "noopener";
    mid.append(a);
    const m2 = el("div", "meta2");
    m2.append(el("span", "bd g" + x.grade.toLowerCase(), x.grade === "A" ? "A候補" : x.grade));
    x.badges.forEach(([t, c]) => m2.append(el("span", "bd " + c, t)));
    m2.append(el("span", "", "#" + x.rank + "・" + (x.seller || "販売店不明")));
    if (x.buy != null && x.sale != null) m2.append(el("span", "", "買取 ¥" + x.buy.toLocaleString("ja-JP") + "／販売 ¥" + x.sale.toLocaleString("ja-JP")));
    mid.append(m2);
    if (x.note) { const d = el("details"); d.append(el("summary", "", "備考"), el("div", "", x.note)); mid.append(d); }
    li.append(mid);
    const rt = el("div", "rt");
    const useCash = st.sort === "cash" || x.ptdiff == null;
    const main = useCash ? x.cash : x.ptdiff;
    rt.append(el("span", "lbl", useCash ? "現金差額" : "ポイント込み"));
    rt.append(el("span", "big " + (main > 0 ? "pos" : "neg"), yen(main)));
    if (useCash && x.ptdiff != null) rt.append(el("span", "sm" + (x.ptdiff < 0 ? " neg" : ""), " ポイント込み " + yen(x.ptdiff)));
    if (!useCash && x.cash != null) rt.append(el("span", "sm" + (x.cash < 0 ? " neg" : ""), " 現金 " + yen(x.cash)));
    li.append(rt);
    return li;
  }));
}
drawList();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("abc_md", help="ABC判定まとめのmd")
    ap.add_argument("ranking_md", help="ランキングのmd（商品名の補完用）")
    ap.add_argument("-o", "--out", default="abc.html")
    args = ap.parse_args()
    _, rows = parse_ranking(Path(args.ranking_md).read_text(encoding="utf-8"))
    out = build(Path(args.abc_md).read_text(encoding="utf-8"), rows, cur=Path(args.out).name)
    Path(args.out).write_text(out, encoding="utf-8")
    print(f"{args.out} を作成")


if __name__ == "__main__":
    main()
