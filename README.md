# テキスト＆VCレベルBot

## コマンド
- `/ランク [ユーザー]` … アイコン・名前・テキストLv・VCLv・発言数・通話時間をカード画像で表示
- `/テキストランキング` … テキストレベルの上位10人
- `/vcランキング` … VCレベルの上位10人
- `/デザイン` … ランクカードのデザインを選ぶ（選んだデザインは保存され、`/ランク` で使われる。見本は自分にだけ表示）
  - デザイン: ゆめかわ / シンプル / かわいい / クール / ネオン / ダーク / 和風 / 自然 / レモン / サンセット / ブラックゴールド / ネイビー

## XPのしくみ
- テキスト: `3 + 文字数÷5` XP（1メッセージ上限30）。連投もOK
- VC: 1分ごとに8XP。1人きり・スピーカーミュート・AFKチャンネルはカウントしない
- 数値は bot.py 上の「バランス調整」で変更できる

## レベル
- 次のレベルに必要なXP: `5×Lv² + 30×Lv + 15`（序盤はすぐ上がる）（上がるほど増える）
- 最大レベルなし

## ファイル構成
```
bot.py
card.py          ← ランクカードの画像を作る
assets/cards/*.jpg  ← デザインの背景（simple, cute, cool, neon, dark, japanese, nature）
requirements.txt
Procfile
fonts/NotoSansJP-Bold.otf   ← 日本語フォント（これがないとカードが作れない）
```

## セットアップ
1. Discord Developer Portal → Bot → **MESSAGE CONTENT INTENT をON**
2. 招待URLのスコープ: `bot` と `applications.commands`
   権限: メッセージを送信 / 埋め込みリンク / チャンネルを見る
3. 環境変数 `DISCORD_BOT_TOKEN` を設定
4. `pip install -r requirements.txt` → `python bot.py`

## Railwayで動かすとき
1. New Project → Deploy from GitHub repo → このリポジトリを選ぶ
2. Variables に `DISCORD_BOT_TOKEN` を追加
3. **Volume を追加して、マウント先を `/app/data` にする**
   （レベルのデータ `data/levels.db` がここに保存される。Volumeがないと再デプロイのたびにレベルが消える）
4. 起動コマンドは Procfile（`worker: python bot.py`）で自動設定

![デザイン一覧](docs/themes_preview.jpg)
