# Toast Music Web

Toast Music（YouTube / YouTube Music 専用 Discord 音楽ボット）の静的サイト（React + Vite + SSG）です。

## コマンド

```bash
npm install
npm run dev       # 開発サーバー起動
npm run typecheck # 型チェック
npm run build     # クライアント + SSR ビルド + 静的 HTML プリレンダー (dist/)
npm run preview   # ビルド済み静的サイトのプレビュー
```

## Discord 招待リンクの設定

ビルド時に環境変数 `VITE_DISCORD_INVITE_URL` を設定すると、ヘッダーとヒーローのボタンがサーバー招待リンクとして動作します。

```bash
VITE_DISCORD_INVITE_URL="https://discord.com/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=3147776&scope=bot" npm run build
```
