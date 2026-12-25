# Vercel デプロイパス (Phase 4-W-V)

> `create-app` オーケストレータが Web アプリ／LP を Vercel にデプロイする際の詳細手順。
> 本ファイルはリファレンスであり、スキル実行時に毎回参照される。

---

## 1. 実行手順

### Step 1: フロントエンド scaffold

| アプリ種別 | scaffold 内容 |
|---|---|
| Web アプリ（Next.js） | `npx create-next-app@latest` のデフォルト構成（App Router, TypeScript, Tailwind） |
| LP / 静的サイト | HTML + CSS + JS の最小構成。フレームワーク不要 |

- scaffold 後、ユーザー要件に応じてページ・コンポーネントを実装する。
- `package.json` の `name` はリポジトリ名と一致させる。
- **Next.js の版は記憶で書かず、着手時に `npm view next version` で、いちばん新しいメジャーの最新パッチを取って pin する。**（create-next-app@latest が作る版と同じメジャーにそろえる。古いメジャーにするのは理由を書いたときだけ）
  Vercel は CVE 対象の版を**ビルド成功後に**「Vulnerable version of Next.js detected」で拒否する。
  ローカルの `next build` は通るので、Vercel のログを見るまで気づけない（gotchas §11）。
- **push 前にサンドボックスで `next build` を1回通す。** route.ts の余分な export・型エラーは Vercel より手元で早く分かる。
  `/sessions` 側は満杯になりやすいので `npm_config_cache=/tmp/npmcache HOME=/tmp/h` を付けて `/tmp` 配下で実行する。

### Step 2: GitHub リポジトリ作成 & push

> **リモート経路**: `github_create_repo`（name = slug）→ `github_put_files`（scaffold したファイルを配列で 1 コミット）。以下のスキル呼び出しは読み飛ばす。

`gh-create-repo-and-push` スキルを呼び出す。

- `USE_ORG` 設定に従い `owner_override` を渡す（個人アカウント or 組織）。
- リポジトリ名はアプリのスラッグ（例: `acme-booking-app`）。
- visibility は原則 `private`。顧客が public を希望した場合のみ変更。

### Step 2.5: Supabase プロビジョニング

**静的サイト／LP の場合はこのステップをスキップする。**

DB・認証が必要なアプリのみ実行する。

```
1. supabase_list_projects  → 既存プロジェクトの重複確認
2. supabase_create_project  → 新規作成（リージョン: ap-northeast-1 既定）
3. ポーリング（10-15秒間隔）で provision 完了を待つ
   - supabase_get_project でステータスを確認
   - ACTIVE_HEALTHY になるまで繰り返す（最大5分）
4. プロジェクトの参照IDと、鍵の値を見せずに設定できる経路を確認
5. get_project_url → supabase_url を取得
6. 公開可能な設定だけ ENV_VARS_JSON に渡す
```

> **注意**: provision 完了前に env を渡して Vercel デプロイすると、初回ビルドで接続エラーになる。必ず完了を待つ。

### Step 3: Vercel 接続 & デプロイ

先に公開設定と現在のツールの引数・許可される種類を確かめる。非公開の案件は保護を維持する。指定できる場合は `disable_protection: false` を明示し、公開範囲を実際に確認する。社内・非公開の画面は匿名で画面やAPIのデータにアクセスできないことを確認する。新設時の設定は保護した状態で行う。
登録済みの鍵は値を出さずに使う。`from_extension`（中継は `ai_relay` / `mail_relay` など）や `from_supabase` は呼び出せる引数として提供される場合だけ使う。未対応なら権限のある管理者による設定画面や正式な連携へ案内し、その部分の有効化を保留。チャットに値を貼らせない。

> **リモート経路**: `vercel_create_project`（repo_name, env_vars）。clone / push は無い。返ってきた `deployment_id` を `vercel_get_deployment_status` で確認。

`vercel-connect-and-deploy` スキルを呼び出す。

- `ENV_VARS_JSON` を渡す（構築ルールは後述）。
- Framework Preset は自動検出に任せる（Next.js は自動認識される）。
- ビルド成功を確認し、production URL を取得する。

### Step 4: マイグレーション適用

**先にリポジトリの `supabase/migrations/` にマイグレーションのファイル（`<日時>_<内容>.sql`）として置き、そのファイルの中身を** `supabase_execute_sql` で実行する。
会話の中だけで書いた SQL を流して終わりにしない（データベースを消したあと、GitHub から作り直せなくなる。gotchas.md の 20）。

- テーブル作成、RLS ポリシー、インデックス、初期データを順に適用。
- 各 SQL 文は冪等に書く（`CREATE TABLE IF NOT EXISTS` / `DO $$ ... $$`）。
- 実行順序に依存関係がある場合は明示的に順番を守る。

### Step 5: Auth URL 設定

`supabase-set-auth-url` スキルを呼び出す。

- Vercel の production URL を Supabase Auth の Site URL / Redirect URLs に設定する。
- これを忘れると OAuth コールバックやメールリンクが機能しない。

### Step 6: Stripe 設定

Deploy 拡張の Stripe ツールを使用する（詳細は後述）。

```
1. stripe_create_product_and_price → Product + Price を作成
2. stripe_create_payment_link    → Payment Link を生成
3. stripe_create_webhook         → Webhook endpoint を登録
   - endpoint URL: {production_url}/api/webhook/stripe
   - events: checkout.session.completed, invoice.paid 等
```

- **mode は `"test"` が既定**。本番切替は別途 `switch-to-live-mode` で行う。
- Price ID / Webhook Secret を env に追加して Vercel を再デプロイする。

### Step 7: スモークテスト

`app-smoke-test` スキルを呼び出す。

- Production URL に対して HTTP レベルの動作確認を実施。
- チェック項目例:

| パス | メソッド | 期待ステータス | 備考 |
|---|---|---|---|
| `/` | GET | 200 | トップページ表示 |
| `/api/health` | GET | 200 | ヘルスチェック（実装時） |
| `/api/webhook/stripe` | POST | 400 | Stripe Webhook の署名検証エラー（正常） |

---

## 2. 冪等デプロイ原則

| 原則 | 説明 |
|---|---|
| **正本は GitHub リモート** | ローカルの outputs/ は作業領域。デプロイ後のコード正本は GitHub リポジトリ |
| **Vercel プロジェクトは 1 リポにつき 1 つ** | `vercel_create_project_and_deploy` は 1 リポに対して一度だけ呼ぶ。二度目以降は git push による自動デプロイ |
| **provision → env 収集 → 単一 create** | Supabase / Stripe 等の外部サービスを先にプロビジョニングし、全ての env を揃えてから Vercel プロジェクトを作成する。env 不足での再作成を防ぐ |
| **本番 URL は production alias** | Vercel の production deployment に自動付与される URL（カスタムドメイン設定前は `*.vercel.app`）を本番 URL として扱う |
| **ローカルクローン確立** | デプロイ完了後、`~/projects/<repo-name>` にクローンを配置する。以後の修正は `update-deploy` スキルでこのクローンを起点に行う |

---

## 3. ENV_VARS_JSON 構築ルール

アプリの構成要素に応じて、段階的に env を積み上げる。

### 基本パターン

| 構成 | 環境変数 |
|---|---|
| 静的 HTML | (空 `{}`) |
| Next.js のみ | `NEXT_PUBLIC_APP_URL` |
| + Supabase | `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` |
| + Anthropic (Claude API) | `ANTHROPIC_API_KEY` |
| + OpenAI (ChatGPT API) | `OPENAI_API_KEY` |
| + 判定（Jev） | `TYPESAFE_API_KEY` |
| + Stripe | `STRIPE_SECRET_KEY`, `NEXT_PUBLIC_STRIPE_PRICE_ID`, `STRIPE_WEBHOOK_SECRET` |

### AI の鍵をアプリに入れる（値は Claude を通さない）

`ANTHROPIC_API_KEY`・`OPENAI_API_KEY`・`TYPESAFE_API_KEY` は、env_vars に値を書かない。プロジェクトを作ったあと、
`vercel_set_env` の `from_extension`（`anthropic` / `openai` / `typesafe`）で、預けてある鍵をそのまま入れる。

- URL のコネクタでは、ポータルの「鍵設定」に預けた鍵（本人 → 会社の順）が入る。共用の鍵は入らない。
- 手元の拡張では、拡張設定に保存した鍵が入る。
- 鍵が無いと「まだ預けられていません」と返る。そのときは `own-keys-setup`（鍵設定の Anthropic・OpenAI・TypeSafe）に渡し、預けてもらってから入れ直す。
- お客様に納めるアプリは、お客様の鍵設定（お客様の会社）に預けた鍵を使う。当社の鍵を入れたまま納めない。
- 入れたあとは `vercel_redeploy` で反映する。

### Supabase の鍵をアプリに入れる（値は Claude を通さない・2026-12-15）

`SUPABASE_SERVICE_ROLE_KEY`（全データを読み書きできる管理者の鍵）は、会話にもコードにも書かない。`supabase_get_api_keys` は値を返さない。
`vercel_set_env` の `from_supabase`（`{ project_ref, key: "service_role" }`）で、サーバーの中で取り出して入れる。
`NEXT_PUBLIC_SUPABASE_ANON_KEY` も同じく `from_supabase`（`key: "anon"`）で入れてよい（公開してよい鍵なので、値を書いてもよい）。
管理用の鍵を組み立て例や env_vars に含めない。

### 組み立て例

```json
{
  "NEXT_PUBLIC_APP_URL": "https://acme-app.vercel.app",
  "NEXT_PUBLIC_SUPABASE_URL": "https://xxxx.supabase.co",
  "NEXT_PUBLIC_SUPABASE_ANON_KEY": "eyJ...",
  "NEXT_PUBLIC_STRIPE_PRICE_ID": "price_..."
}
```

> **注意**: `NEXT_PUBLIC_` プレフィックスの変数はクライアントに露出する。シークレットキーには絶対に付けない。

> **`vercel_create_project_and_deploy` に渡すときの形**: `env_vars` は `[{key, value, target, type}]` の配列。
> **`type` は必須**（公開値は `"plain"`、秘密は `"encrypted"`）。無いと HTTP 400 `A type for "..." is required`。
> `repo_owner` も必須（省略すると個人アカウントを探しに行き repo_not_found）。

---

## 4. アプリ特性に応じた追加設定判定表

| 特性 | 追加設定 | 詳細 |
|---|---|---|
| **PDF / Excel 出力** | `vercel.json` に `outputFileTracingIncludes` + `maxDuration` | Serverless Function のファイルトレーシングに `node_modules/**/*.wasm` 等を含め、タイムアウトを延長（30-60秒） |
| **Claude / OpenAI API 呼び出し** | env_vars に API キー追加 + `maxDuration` 延長 | LLM 応答は遅延しやすいため `maxDuration: 60` 以上を推奨 |
| **マルチテナント SaaS** | `supabase-multitenant-rls` スキルを呼び出す | organization_id ベースの RLS ポリシーを全テーブルに適用 |
| **ファイルアップロード** | Supabase Storage バケット作成 + RLS | `supabase_execute_sql` でバケット作成 & アップロード/ダウンロードの RLS ポリシーを設定 |
| **react-konva 等 peer 制約あり** | `installCommand` に `--legacy-peer-deps` | `vercel.json` の `installCommand` を `npm install --legacy-peer-deps` に設定 |

### vercel.json 設定例（PDF 出力 + タイムアウト延長）

```json
{
  "functions": {
    "app/api/**/*.ts": {
      "maxDuration": 60
    }
  },
  "outputFileTracing": true
}
```

### vercel.json 設定例（legacy-peer-deps）

```json
{
  "installCommand": "npm install --legacy-peer-deps"
}
```

---

## 5. Stripe は Deploy 拡張経由

| ルール | 説明 |
|---|---|
| **Deploy 拡張のツールを使う** | `stripe_create_product_and_price`, `stripe_create_payment_link`, `stripe_create_webhook` は全て AI OSI URI Deploy コネクタ経由で呼ぶ |
| **mode:"test" が既定** | 初回デプロイ時は常にテストモードで作成する |
| **Live 切替は明示的** | 本番切替は `switch-to-live-mode` スキルで `confirm_live: true` を渡して実行する。誤切替を防止するため、ユーザーの明示的な確認を必須とする |
| **旧 standalone Stripe MCP は使わない** | 別途接続された Stripe MCP サーバがあっても、デプロイフローでは Deploy 拡張内蔵のツールを使用する。二重管理を避けるため |

---

## 6. 完了レポートテンプレ

デプロイ完了時に以下のフォーマットで報告する。

```
## デプロイ完了レポート

### 基本情報
- アプリ名: {app_name}
- リポジトリ: https://github.com/{owner}/{repo}
- 本番 URL: {production_url}
- ローカルクローン: ~/projects/{repo}

### 外部サービス
- Supabase: {supabase_project_url} ({status})
- Stripe: {mode} モード ({product_name} / {price})

### 環境変数
| 変数名 | 設定済み |
|---|---|
| NEXT_PUBLIC_APP_URL | Yes |
| NEXT_PUBLIC_SUPABASE_URL | Yes |
| NEXT_PUBLIC_SUPABASE_ANON_KEY | Yes |
| SUPABASE_SERVICE_ROLE_KEY | Yes |
| STRIPE_SECRET_KEY | Yes |
| NEXT_PUBLIC_STRIPE_PRICE_ID | Yes |
| STRIPE_WEBHOOK_SECRET | Yes |

### スモークテスト結果
| パス | ステータス | 結果 |
|---|---|---|
| / | 200 | OK |
| /api/health | 200 | OK |
| /api/webhook/stripe | 400 | OK (署名検証) |

### 次のステップ
- [ ] カスタムドメイン設定（必要な場合）
- [ ] Stripe Live モード切替（本番運用開始時）
- [ ] 初期データ投入（必要な場合）
```

> **注意**: レポートにシークレットキーの値そのものを含めない。設定済みかどうか（Yes/No）のみ記載する。
