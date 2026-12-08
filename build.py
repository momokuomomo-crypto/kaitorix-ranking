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
  nav { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 16px; padding: 4px;
    background: var(--card); border: 1px solid var(--line); border-radius: 10px; width: fit-content; max-width: 100%; }
  nav a { padding: 6px 14px; border-radius: 7px; font-size: 14px; color: var(--muted); text-decoration: none; }
  nav a:hover { color: var(--text); background: var(--bg); }
  nav a.cur { color: #fff; background: var(--accent); font-weight: 600; }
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
  table { border-collapse: collapse; width: 100%; min-width: 880px; }
  td.jan { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--muted); white-space: nowrap; user-select: all; }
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
  button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  .panel {
    background: var(--card); border: 1px solid var(--line); border-radius: 10px;
    padding: 12px; margin: 0 0 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
  }
  .panel[hidden] { display: none; }
  .panel input[type=text] {
    padding: 6px 10px; border: 1px solid var(--line); border-radius: 8px;
    background: var(--bg); color: var(--text); font-size: 14px;
  }
  .panel input#shareName { width: 9em; }
  .panel input#shareUrl { flex: 1 1 260px; min-width: 0; font-size: 12px; color: var(--muted); }
  .panel .hint { flex-basis: 100%; color: var(--muted); font-size: 12px; margin: 0; }
  a.btn {
    padding: 6px 10px; border-radius: 8px; font-size: 13px; text-decoration: none;
    background: #06c755; color: #fff; border: 1px solid #06c755;
  }
  .banner { border-color: var(--accent); }
  .banner .msg { flex: 1 1 260px; }
  .banner .msg b { color: var(--accent); }
  .banner .sub { color: var(--muted); font-size: 12px; }
  td.chk input:disabled { cursor: default; opacity: 1; }
  @media (max-width: 640px) { h1 { font-size: 17px; } }
</style>
</head>
<body>
<div class="wrap">
  <nav><a class="cur" href="./">差額ランキング TOP100</a><a href="abc.html">ABC判定 TOP100</a><a href="abc-rest.html">ABC判定 残り＋新規入り</a><a href="abc-new-20261208.html">新規入り 12/8</a><a href="abc-new-20261209.html">新規入り 12/9</a><a href="store-research.html">店舗仕入れ候補</a></nav>
  <h1>買取X 差額ランキング TOP100</h1>
  <p class="meta">取得日時: __FETCHED__　出典: <a href="__SOURCE_URL__" target="_blank" rel="noopener">__SOURCE_LABEL__</a></p>
  <p class="note">差額 = 買取価格 + 予想ポイント還元 − 販売価格（現金だけの差ではない）</p>

  <div class="panel banner" id="banner" hidden>
    <div class="msg">
      <div><b id="bannerFrom"></b> のチェックを表示中（見るだけ・自分のチェックは変わらない）</div>
      <div class="sub" id="bannerSub"></div>
    </div>
    <button id="mergeBtn" title="相手のチェックを自分のチェックに追加する">自分のチェックに取り込む</button>
    <button id="backBtn" class="primary">自分のチェックに戻る</button>
  </div>

  <div class="panel" id="sharePanel" hidden>
    <input type="text" id="shareName" placeholder="名前（任意）" maxlength="20">
    <input type="text" id="shareUrl" readonly>
    <button id="copyBtn" class="primary">コピー</button>
    <a class="btn" id="lineBtn" href="#" target="_blank" rel="noopener">LINEで送る</a>
    <p class="hint">このリンクを開くと、今のチェック状態がそのまま見える。チェックを変えたらリンクを作り直して送ってね。</p>
  </div>

  <div class="toolbar">
    <input type="search" id="q" placeholder="商品名・JAN・買取店・販売元で絞り込み">
    <label><input type="checkbox" id="hideChecked"> チェック済みを隠す</label>
    <span class="count" id="count"></span>
    <button id="shareBtn" class="primary" title="自分のチェック状態を送るためのリンクを作る">共有リンク</button>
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
          <th class="sortable" data-key="jan">JAN</th>
          <th class="num sortable" data-key="price">買取価格</th>
          <th class="sortable" data-key="shop">最高値の買取店</th>
          <th class="sortable" data-key="seller">販売元</th>
          <th class="num sortable" data-key="diff">差額</th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
  <p class="foot">チェック状態はこのブラウザ（localStorage）に保存される。人に見せるときは「共有リンク」を作って送ってね。</p>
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
let shared = null;  // 共有リンクで開いたとき: { from, at, set, missing }
const active = () => (shared ? shared.set : checks);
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
    .filter(r => !term || [r.name, r.jan || "", r.shop, r.seller].join(" ").toLowerCase().includes(term))
    .filter(r => !(hideChecked.checked && active().has(r.name)))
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
    if (active().has(r.name)) tr.classList.add("checked");

    const tdChk = document.createElement("td");
    tdChk.className = "chk";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = active().has(r.name);
    cb.disabled = !!shared;
    cb.setAttribute("aria-label", r.name);
    cb.addEventListener("change", () => {
      if (shared) return;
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
      cell(r.jan || "—", "jan" + (r.jan ? "" : " empty")),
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
  const done = DATA.filter(r => active().has(r.name)).length;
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
  if (shared) leaveShared();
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


// ---- 共有リンク ----
// 商品名を短いハッシュにしてURLの # 以降に入れる（サーバーには送られない）
function h(name) {
  let x = 0x811c9dc5;
  for (const ch of name) { x ^= ch.codePointAt(0); x = Math.imul(x, 0x01000193) >>> 0; }
  return x.toString(36);
}
const byHash = new Map(DATA.map(r => [h(r.name), r.name]));
const NAME_KEY = "kaitorix-ranking-sharename";

function buildShareUrl() {
  const p = new URLSearchParams();
  const name = shareName.value.trim();
  if (name) p.set("from", name);
  p.set("at", new Date().toISOString().slice(0, 16));
  p.set("c", DATA.filter(r => checks.has(r.name)).map(r => h(r.name)).join("."));
  return location.origin + location.pathname + "#" + p.toString();
}

function fmtAt(s) {
  const d = new Date(s + (s && s.length === 16 ? ":00Z" : ""));
  if (isNaN(d)) return "";
  return d.toLocaleString("ja-JP", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (!p.has("c")) { shared = null; banner.hidden = true; return; }
  const hs = p.get("c").split(".").filter(Boolean);
  const set = new Set();
  let missing = 0;
  hs.forEach(x => { const n = byHash.get(x); n ? set.add(n) : missing++; });
  shared = { from: p.get("from") || "相手", at: p.get("at") || "", set, missing };
  document.getElementById("bannerFrom").textContent = shared.from;
  const parts = [];
  const at = fmtAt(shared.at);
  if (at) parts.push(at + " 時点");
  parts.push(`チェック ${set.size} 件`);
  if (missing) parts.push(`今のランキングにない商品 ${missing} 件は表示されない`);
  document.getElementById("bannerSub").textContent = parts.join("・");
  banner.hidden = false;
  sharePanel.hidden = true;
  window.scrollTo(0, 0);
}

function leaveShared() {
  history.replaceState(null, "", location.pathname + location.search);
  shared = null; banner.hidden = true; render();
}

const banner = document.getElementById("banner");
const sharePanel = document.getElementById("sharePanel");
const shareName = document.getElementById("shareName");
const shareUrl = document.getElementById("shareUrl");
const lineBtn = document.getElementById("lineBtn");
try { shareName.value = localStorage.getItem(NAME_KEY) || ""; } catch (e) {}

function refreshShare() {
  const url = buildShareUrl();
  shareUrl.value = url;
  const text = `買取X 差額ランキングのチェック（${checks.size}件）\n${url}`;
  lineBtn.href = "https://line.me/R/share?text=" + encodeURIComponent(text);
}

document.getElementById("shareBtn").addEventListener("click", () => {
  if (shared) leaveShared();
  sharePanel.hidden = !sharePanel.hidden;
  if (!sharePanel.hidden) refreshShare();
});
shareName.addEventListener("input", () => {
  try { localStorage.setItem(NAME_KEY, shareName.value.trim()); } catch (e) {}
  refreshShare();
});
document.getElementById("copyBtn").addEventListener("click", async () => {
  const btn = document.getElementById("copyBtn");
  try { await navigator.clipboard.writeText(shareUrl.value); }
  catch (e) { shareUrl.select(); document.execCommand("copy"); }
  btn.textContent = "コピーした！";
  setTimeout(() => (btn.textContent = "コピー"), 1500);
});
document.getElementById("backBtn").addEventListener("click", leaveShared);
document.getElementById("mergeBtn").addEventListener("click", () => {
  if (!shared) return;
  const before = checks.size;
  shared.set.forEach(n => checks.add(n));
  saveChecks();
  const added = checks.size - before;
  leaveShared();
  countEl.insertAdjacentHTML("beforeend", `　<span>（${added}件取り込んだ）</span>`);
});
window.addEventListener("hashchange", () => { readHash(); render(); });
readHash();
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
    ap.add_argument("--jan", help="順位とJANの対応表（TSV: rank<TAB>jan）。あればJAN列に表示")
    args = ap.parse_args()

    meta, rows = parse(Path(args.md).read_text(encoding="utf-8"))
    if args.jan:
        jm = {}
        for line in Path(args.jan).read_text(encoding="utf-8").splitlines()[1:]:
            if "\t" in line:
                k, v = line.split("\t")[:2]
                jm[int(k)] = v.strip()
        for r in rows:
            r["jan"] = jm.get(r["rank"], "")
    if not rows:
        sys.exit("表の行が見つからなかった。mdの形式を確認して。")
    Path(args.out).write_text(build(meta, rows), encoding="utf-8")
    print(f"{args.out} を作成（{len(rows)}件）")


if __name__ == "__main__":
    main()
