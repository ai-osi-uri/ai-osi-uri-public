# 見張る先と今の使い方

更新日：2026-12-14。対応で使い方が変わったら、ここも直す。

| 道具 | うちの今の使い方 | 見るファイル | 公式の更新情報の探し先 |
|---|---|---|---|
| GitHub | 会社の GitHub App（期限つきの鍵）で REST API。古い個人の鍵も移行中は動く | remote-mcp/src/credentials.ts, packages/deploy-tools/src/clients.js | GitHub の公式 Changelog（github.blog/changelog） |
| Vercel | 会社の Integration（1時間の鍵）。環境変数は移し替え中で、古い会社の鍵も併用。REST は /v2・/v9・/v10 | packages/deploy-tools/src/tools/vercel.js, packages/deploy-tools/src/clients.js | Vercel の公式 Changelog（vercel.com/changelog） |
| Supabase | 会社の OAuth App（期限つきの鍵）で Management API | packages/deploy-tools/src/clients.js | Supabase の公式 Changelog（supabase.com/changelog） |
| Google Cloud | Cloud Run・Cloud Build（remote-mcp のデプロイ）、BigQuery、Firebase | remote-mcp/cloudbuild.yaml | Google Cloud の公式リリースノート（cloud.google.com/release-notes） |
| Claude（Anthropic） | 既定は claude-opus-5-6（2026-12-22 から。料金表に一つ前の claude-opus-5-5）／claude-sonnet-5-5／claude-haiku-5-5。料金表に claude-fable-5-2（$8 / $40）と一つ前の claude-fable-5-1 | remote-mcp/src/prices.ts, portal/lib/costs/pricing.ts | Anthropic の公式のリリースノート・モデルの一覧 |
| OpenAI | レビュー（既定 gpt-6.3-astra・2026-12-14 から。料金表に一つ前の gpt-6.2-astra）、画像 | remote-mcp/src/products/review.ts, portal/lib/costs/pricing.ts | OpenAI の公式 Changelog |
| MCP / Claude のコネクタ | リモート MCP（OAuth でつなぐ） | remote-mcp/src/server.ts | Model Context Protocol の公式の仕様の変更点 |
| LINE | Messaging API（/v2/bot）、LINE ログイン | （LINE 秘書・個人 LINE の道具） | LINE Developers の公式ニュース |
| Stripe | 支払いリンク・商品・Webhook | remote-mcp の stripe の道具 | Stripe の公式 Changelog |
| Apple / Google Play | App Store Connect API・Xcode Cloud、Play Developer API | plugins/osi-mobile-deploy | 各社の公式の開発者ニュース |
