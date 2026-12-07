# 買取X 差額ランキング TOP100

買取X の差額ランキングを、チェックボックス付きで見られるページ。チェック状態はブラウザ（localStorage）に保存される。「共有リンク」ボタンで今のチェック状態入りのリンクを作れて、それを開くと相手のチェックが見える。

公開ページ: https://momokuomomo-crypto.github.io/kaitorix-ranking/

ABC判定ページ: https://momokuomomo-crypto.github.io/kaitorix-ranking/abc.html
（現金差額で再判定したまとめ。`python3 build_abc.py final-100-abc-YYYYMMDD.md ranking-100-YYYYMMDD.md` で作り直せる）

## 更新のしかた

```
python3 build.py ranking-YYYYMMDD.md
git add . && git commit -m "ランキング更新" && git push
```

差額 = 買取価格 + 予想ポイント還元 − 販売価格（現金だけの差ではない）。
