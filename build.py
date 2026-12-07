#!/usr/bin/env python3
"""買取X 差額ランキングのmdから、GitHub Pages用の index.html を作る。

使い方:
    python3 build.py ranking-100-20261207.md            # → index.html
    python3 build.py ranking.md -o docs/index.html

mdの形式（買取Xからコピーしたもの）:
    取得日時: ... / 出典: ... の行と、
    | チェック | # | 商品 | 買取価格 | 最高値の買取店 | 販売元 | 差額 | の表
"""
import argparse
import json
import re
import sys
from pathlib import Path


def to_int(s):
    s = s.strip().replace(",", "").replace("+", "")
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


def parse(md_text):
    meta = {"fetched": "", "source": ""}
    rows = []
    for line in md_text.splitlines():
        m = re.match(r"\s*取得日時[:：]\s*(.+)", line)
        if m:
            meta["fetched"] = m.group(1).strip()
            continue
        m = re.match(r"\s*出典[:：]\s*(.+)", line)
        if m:
            meta["source"] = m.group(1).strip()
            continue
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7:
            continue
        rank = to_int(cells[1])
        if rank is None:  # ヘッダー行・区切り行
            continue
        rows.append({
            "rank": rank,
            "name": cells[2],
            "price": to_int(cells[3]),
            "shop": cells[4],
            "seller": cells[5],
            "diff": to_int(cells[6]),
        })
    return meta, rows


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>買取X 差額ランキング TOP100</title>
<style>
  :root {
    --bg: #f7f7f5; --card: #fff; --text: #1d1d1f; --muted: #6b6b70;
    --line: #e4e4e0; --accent: #0a7d4f; --checked: #eef6f1; --head: #fafaf8;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #151517; --card: #1e1e21; --text: #ececee; --muted: #9a9aa2;
      --line: #2e2e33; --accent: #3ccf8e; --checked: #1c2b24; --head: #232327;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Noto Sans JP", "Yu Gothic UI", sans-serif;
    font-size: 14px; line-height: 1.5;
  }
  .wrap { max-width: 1180px; margin: 0 auto; padding: 20px 16px 48px; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  .meta { color: var(--muted); font-size: 12px; margin: 0 0 4px; }
  .meta a { color: inherit; }
  .note { color: var(--muted); font-size: 12px; margin: 0 0 16px; }
  .toolbar {
    position: sticky; top: 0; z-index: 2; background: var(--bg);
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 8px 0 12px;
  }
  .toolbar input[type=search] {
    flex: 1 1 220px; min-width: 0; padding: 7px 10px; border: 1px solid var(--line);
    border-radius: 8px; background: var(--card); color: var(--text); font-size: 14px;
  }
  .toolbar label { display: inline-flex; align-items: center; gap: 4px; color: var(--muted); white-space: nowrap; }
  button {
    padding: 6px 10px; border: 1px solid var(--line); border-radius: 8px;
    background: var(--card); color: var(--text); font-size: 13px; cursor: pointer;
  }
  button:hover { border-color: var(--muted); }
  .count { font-variant-numeric: tabular-nums; color: var(--muted); white-space: nowrap; }
  .count b { color: var(--accent); }
  .table-wrap { background: var(--card); border: 1px solid var(--line); border-radius: 10px; overflow-x: auto; }
  table { border-collapse: collapse; width: 100%; min-width: 760px; }
  th, td { padding: 8px 10px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
  th { background: var(--head); font-size: 12px; color: var(--muted); font-weight: 600; white-space: nowrap; user-select: none; }
  th.sortable { cursor: pointer; }
  th.sortable::after { content: " ↕"; opacity: .35; }
  th.asc::after { content: " ↑"; opacity: 1; }
  th.desc::after { content: " ↓"; opacity: 1; }
  tr:last-child td { border-bottom: none; }
  td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.chk, th.chk { width: 40px; text-align: center; }
  td.chk input { width: 18px; height: 18px; cursor: pointer; accent-color: var(--accent); }
  td.diff { color: var(--accent); font-weight: 600; }
  td.empty { color: var(--muted); }
  tr.checked td { background: var(--checked); }
  tr.checked td.name { color: var(--muted); text-decoration: line-through; }
  td.name a { color: inherit; text-decoration: none; }
  td.name a:hover { text-decoration: underline; }
  .foot { color: var(--muted); font-size: 12px; margin-top: 12px; }
  @media (max-width: 640px) { h1 { font-size: 17px; } }
</style>
</head>
<body>
<div class="wrap">
  <h1>買取X 差額ランキング TOP100</h1>
  <p class="meta">取得日時: __FETCHED__　出典: <a href="__SOURCE_URL__" target="_blank" rel="noopener">__SOURCE_LABEL__</a></p>
  <p class="note">差額 = 買取価格 + 予想ポイント還元 − 販売価格（現金だけの差ではない）</p>

  <div class="toolbar">
    <input type="search" id="q" placeholder="商品名・買取店・販売元で絞り込み">
    <label><input type="checkbox" id="hideChecked"> チェック済みを隠す</label>
    <span class="count" id="count"></span>
    <button id="exportBtn" title="チェック状態をJSONで保存">書き出し</button>
    <button id="importBtn" title="書き出したJSONを読み込む">読み込み</button>
    <button id="resetBtn">全解除</button>
    <input type="file" id="importFile" accept="application/json,.json" hidden>
  </div>

  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th class="chk">✓</th>
          <th class="num sortable" data-key="rank">#</th>
          <th class="sortable" data-key="name">商品</th>
          <th class="num sortable" data-key="price">買取価格</th>
          <th class="sortable" data-key="shop">最高値の買取店</th>
          <th class="sortable" data-key="seller">販売元</th>
          <th class="num sortable" data-key="diff">差額</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
  <p class="foot">チェック状態はこのブラウザ（localStorage）に保存される。別の端末に移すときは「書き出し」→「読み込み」で。</p>
</div>

<script>
const DATA = __DATA__;
const STORAGE_KEY = "kaitorix-ranking-checks-v1";
const yen = n => (n == null ? "—" : n.toLocaleString("ja-JP"));
const searchUrl = name => "https://www.google.com/search?q=" + encodeURIComponent(name);

// 順位は日によって変わるので、商品名をキーにして保存する
function loadChecks() {
  try { return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]")); }
  catch (e) { return new Set(); }
}
function saveChecks() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify([...checks])); } catch (e) {}
}

let checks = loadChecks();
let sortKey = "rank", sortDir = 1;

const tbody = document.getElementById("tbody");
const q = document.getElementById("q");
const hideChecked = document.getElementById("hideChecked");
const countEl = document.getElementById("count");

function cell(text, cls) {
  const td = document.createElement("td");
  if (cls) td.className = cls;
  td.textContent = text;
  return td;
}

function render() {
  const term = q.value.trim().toLowerCase();
  const rows = DATA
    .filter(r => !term || [r.name, r.shop, r.seller].join(" ").toLowerCase().includes(term))
    .filter(r => !(hideChecked.checked && checks.has(r.name)))
    .sort((a, b) => {
      const x = a[sortKey], y = b[sortKey];
      if (x == null && y == null) return a.rank - b.rank;
      if (x == null || x === "") return 1;   // 空欄は常に下へ
      if (y == null || y === "") return -1;
      if (typeof x === "number") return (x - y) * sortDir || a.rank - b.rank;
      return x.localeCompare(y, "ja") * sortDir || a.rank - b.rank;
    });

  tbody.replaceChildren(...rows.map(r => {
    const tr = document.createElement("tr");
    if (checks.has(r.name)) tr.classList.add("checked");

    const tdChk = document.createElement("td");
    tdChk.className = "chk";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = checks.has(r.name);
    cb.setAttribute("aria-label", r.name);
    cb.addEventListener("change", () => {
      cb.checked ? checks.add(r.name) : checks.delete(r.name);
      saveChecks();
      if (hideChecked.checked) render();
      else { tr.classList.toggle("checked", cb.checked); updateCount(); }
    });
    tdChk.appendChild(cb);

    const tdName = document.createElement("td");
    tdName.className = "name";
    const a = document.createElement("a");
    a.href = searchUrl(r.name); a.target = "_blank"; a.rel = "noopener";
    a.textContent = r.name;
    tdName.appendChild(a);

    tr.append(
      tdChk,
      cell(r.rank, "num"),
      tdName,
      cell(yen(r.price), "num" + (r.price == null ? " empty" : "")),
      cell(r.shop || "—", r.shop ? "" : "empty"),
      cell(r.seller || "—", r.seller ? "" : "empty"),
      cell(r.diff == null ? "—" : "+" + yen(r.diff), "num diff"),
    );
    return tr;
  }));
  updateCount(rows.length);
}

function updateCount(shown) {
  const done = DATA.filter(r => checks.has(r.name)).length;
  const s = shown == null ? tbody.children.length : shown;
  countEl.innerHTML = `チェック <b>${done}</b> / ${DATA.length}　表示 ${s}件`;
}

document.querySelectorAll("th.sortable").forEach(th => {
  th.addEventListener("click", () => {
    const key = th.dataset.key;
    if (sortKey === key) sortDir = -sortDir;
    else { sortKey = key; sortDir = (key === "diff" || key === "price") ? -1 : 1; }
    document.querySelectorAll("th.sortable").forEach(h => h.classList.remove("asc", "desc"));
    th.classList.add(sortDir === 1 ? "asc" : "desc");
    render();
  });
});
q.addEventListener("input", render);
hideChecked.addEventListener("change", render);

document.getElementById("resetBtn").addEventListener("click", () => {
  if (!checks.size) return;
  if (!confirm(`チェック ${checks.size} 件を全部外す？`)) return;
  checks.clear(); saveChecks(); render();
});

document.getElementById("exportBtn").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify({ key: STORAGE_KEY, checks: [...checks] }, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "kaitorix-checks.json";
  a.click();
  URL.revokeObjectURL(a.href);
});

const importFile = document.getElementById("importFile");
document.getElementById("importBtn").addEventListener("click", () => importFile.click());
importFile.addEventListener("change", async () => {
  const f = importFile.files[0];
  if (!f) return;
  try {
    const obj = JSON.parse(await f.text());
    const list = Array.isArray(obj) ? obj : obj.checks;
    if (!Array.isArray(list)) throw new Error("形式が違う");
    list.forEach(n => checks.add(String(n)));
    saveChecks(); render();
  } catch (e) {
    alert("読み込めなかった: " + e.message);
  }
  importFile.value = "";
});

document.querySelector('th[data-key="rank"]').classList.add("asc");
render();
</script>
</body>
</html>
"""


def build(meta, rows):
    src = meta.get("source", "")
    m = re.search(r"https?://\S+", src)
    url = m.group(0) if m else "https://kaitorix.app/ranking/profit"
    label = (src[: m.start()].strip() if m else src) or "買取X 差額ランキング"

    def esc(s):
        return (s.replace("&", "&amp;").replace("<", "&lt;")
                 .replace(">", "&gt;").replace('"', "&quot;"))

    data_json = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    return (TEMPLATE
            .replace("__FETCHED__", esc(meta.get("fetched", "")))
            .replace("__SOURCE_URL__", esc(url))
            .replace("__SOURCE_LABEL__", esc(label))
            .replace("__DATA__", data_json))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("md", help="ランキングのmdファイル")
    ap.add_argument("-o", "--out", default="index.html", help="出力先（既定: index.html）")
    args = ap.parse_args()

    meta, rows = parse(Path(args.md).read_text(encoding="utf-8"))
    if not rows:
        sys.exit("表の行が見つからなかった。mdの形式を確認して。")
    Path(args.out).write_text(build(meta, rows), encoding="utf-8")
    print(f"{args.out} を作成（{len(rows)}件）")


if __name__ == "__main__":
    main()
