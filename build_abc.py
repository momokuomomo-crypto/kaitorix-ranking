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


NAV = [('./', '差額ランキング TOP100'), ('abc.html', 'ABC判定 TOP100'), ('abc-rest.html', 'ABC判定 残り＋新規入り'), ('abc-new-20261208.html', '新規入り 12/8'), ('store-research.html', '店舗仕入れ候補')]


def nav_html(cur):
    return "<nav>" + "".join(
        f'<a{" class=\"cur\"" if h == cur else ""} href="{h}">{l}</a>' for h, l in NAV) + "</nav>"


def build(md, ranking_rows, cur="abc.html"):
    title, meta, sections = parse_sections(md)
    by_rank = {r["rank"]: r for r in ranking_rows}
    counts = grade_counts(md)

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
</style>
</head>
<body>
<div class="wrap">
  __NAV__
  <h1>__TITLE__</h1>
  <div class="meta">__META__</div>
  <div class="cards">__CARDS__</div>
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
