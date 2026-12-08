# 買取X 差額ランキング TOP100

買取X の差額ランキングを、チェックボックス付きで見られるページ。チェック状態はブラウザ（localStorage）に保存される。「共有リンク」ボタンで今のチェック状態入りのリンクを作れて、それを開くと相手のチェックが見える。

公開ページ: https://momokuomomo-crypto.github.io/kaitorix-ranking/

ABC判定ページ: https://momokuomomo-crypto.github.io/kaitorix-ranking/abc.html
（現金差額で再判定したまとめ。`python3 build_abc.py final-100-abc-YYYYMMDD.md ranking-100-YYYYMMDD.md` で作り直せる）

ABC判定（ランキング残り分＋新規入り）: https://momokuomomo-crypto.github.io/kaitorix-ranking/abc-rest.html
（`python3 build_abc.py final-rest-abc-20261207.md ranking-rest-20261207.md -o abc-rest.html`）

ABC判定（新規入り 12/8）: https://momokuomomo-crypto.github.io/kaitorix-ranking/abc-new-20261208.html
（`python3 build_abc.py final-new-abc-20261208.md ranking-new-20261208.md -o abc-new-20261208.html`）

ABC判定（新規入り 12/9）: https://momokuomomo-crypto.github.io/kaitorix-ranking/abc-new-20261209.html
（`python3 build_abc.py final-new-abc-20261209.md ranking-new-20261209.md -o abc-new-20261209.html`）

店舗仕入れ候補リスト: https://momokuomomo-crypto.github.io/kaitorix-ranking/store-research.html
（商品は `data/store-items.json` を書き換えるだけで追加・更新できる。コードの変更は不要。項目の説明はファイル先頭の `_説明` に書いてある。定価は買取Xの「買取率」（メーカー定価に対する割合）から 買取価格 ÷ 買取率 で逆算できる）

## 更新のしかた

```
python3 build.py ranking-YYYYMMDD.md --jan jan-100-YYYYMMDD.tsv  # JAN表は任意
git add . && git commit -m "ランキング更新" && git push
```

差額 = 買取価格 + 予想ポイント還元 − 販売価格（現金だけの差ではない）。
