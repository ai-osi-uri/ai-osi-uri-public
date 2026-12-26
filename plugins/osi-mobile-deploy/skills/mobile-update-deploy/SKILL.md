---
name: mobile-update-deploy
description: |
  公開済みのスマホアプリの更新。既存のネイティブモバイルアプリを修正して再配信する（修正 → push → CI 監視 →
  TestFlight / Play Internal 到達確認）。「モバイルアプリの○○を直して」「iOS
  の文言を修正して再配信」「Android の crash を直して」
  「既存モバイルアプリに機能を足して」で発動する。新規作成は `deploy-mobile-app`、Web
  は `update-deploy`（osi-deploy）。
requires_connectors:
  - server: AI_OSI_URI_Deploy
    provision: mcpb
  - server: cowork
    provision: builtin
  - server: computer-use
    provision: builtin
# 手元が要る準備（get_skill が「手元の準備」の節を出す。導入手順は osi-core:local-setup）
local_setup: [computer, ext-deploy]
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: スマホアプリを直す
---

# mobile-update-deploy — 既存モバイルアプリを更新するオーケストレータ

> **Git の道（2026-10-16）**：Git の push・取り込みは**手元の Deploy 拡張の道具（`github_push`・`github_clone`・`github_pull` など）が基本**（差分だけを送るので大きなリポジトリでも軽い）。
> 入っていなければ、先に入れる（get_skill の頭の「手元の準備」→ `local_tools_status` → 本人が「インストール」を1回押す）。
> 入れられない・断られたとき（ブラウザ版の Claude など）や小さなアプリだけ、URL でつなぐコネクタの `github_upload_url` → `github_push_folder` ／ `github_download_folder` を予備に使う
> （毎回フォルダ全体を zip で送るので 1 回 200MB まで）。手順は references/git-via-url-connector.md。

Web 版 `update-deploy` と同じ思想。新規作成ではなく、既にある GitHub リポ + TestFlight /
Play Internal Track を、ローカル修正 → push → CI 自動修正ループ → 実配信確認まで貫通する。

## いつ発動するか

- 「モバイルの ○○ 直して」「iOS の文言修正して」「Android の crash を直して」
- 「TestFlight に新しいビルド上げて」「Play Internal に再配信」
- 既に公開済みのモバイルリポを編集したい全シナリオ

新規モバイルアプリを 0 から作る依頼は `deploy-mobile-app` を使うこと。

## ハーネス（必須）

`{OUTPUTS}/mobile-update-progress.md` を作成し、各フェーズの結果を evidence 付きで貼る。
DoD: TestFlight / Play Internal のビルド ID が processing 完了ステータスで取れるまで
「配信完了」と報告しない。

---

## 作業を絞る

共有の create-app から `references/development-flow.md` と `scripts/app_flow.py` 一式を取得する。既存の実行IDを引き継ぐか `app_flow.py start` で開始し、対象のOS・担当と配信結果を記録する。OS・SDK・依存・署名条件の変更時は再検証。配信先ごとのビルドID・版・実動を照合後に `plan confirm`、全件完了後に `finish --verified` を行う。

軽微な修正は変更した表示と周辺の実動だけに絞る。機能追加や不具合の修正は対象の業務と影響範囲を確認。試作・営業デモや本番新規は deploy-mobile-app に合わせる。既存の合意を再利用し、未依頼の配信や無関係な機能の追加をしない。接続・配信工程は対象OSと承認された経路に限る。

## Phase 0: 認証・接続の確認

Web 版 `update-deploy` と同じ:

1. `health_check` で `github.valid: true` / `firebase.valid: true`
2. `github_list_secrets` で配信のシークレット（`ASC_KEY_ID` / `ASC_ISSUER_ID` / `ASC_PRIVATE_KEY`、Android は `PLAY_SERVICE_ACCOUNT_JSON` とキーストア 4 点）が入っているか確認
3. 足りなければ `mobile-secrets-sync` で入れる（配信の鍵は `mobile_keys_to_github`。手元の Keychain は使わない）
4. 配信のワークフローが「手動だけ」（`workflow_dispatch` しか無い）古い形なら、push で動かないので本人に伝え、雛形の形（`mobile-app-scaffold` の「配信の仕組みの決まり」）に直すかを聞く。直すまでは修正を push したあと `github_run_workflow` で動かす

---

## Phase 1: 対象リポ特定

自由文から:

| 項目 | 抽出例 |
|---|---|
| `repo_owner` | `ai-osi-uri` |
| `repo_name` | `sampleapp-native` |
| `platform` | iOS / Android / both |
| `bundle_id` / `package_name` | ローカル repo の `project.yml` / `build.gradle.kts` から抽出 |

ローカルに clone があるか確認（既定: `~/projects/{repo_name}`）。無ければ Web 版と同じ手順で
ユーザーのターミナルに `gh repo clone` を投入 → `mcp__cowork__request_cowork_directory` で
フォルダをマウント。

---

## Phase 2: pull で最新化

Web 版と同じ Claude のサンドボックスの制約に注意:

- サンドボックスから `git fetch/pull/clone` は認証で必ず落ちる
- ユーザーのターミナルで `gh` を実行してもらう（コマンドは `write_clipboard` で投入）
- `github_push` は拡張の PAT で通る

Step 2-1〜2-3 は Web 版 SKILL の相当節と同じロジック（remote 再追加、`--ff-only` pull、
dirty check）を踏襲する。

---

## Phase 3: 修正対象の特定と編集

### 不具合タイプの推定（モバイル特有）

| タイプ | 典型シグナル | 探索ヒント |
|---|---|---|
| 文言・翻訳 | 「タイトル変更」「日本語ミス」 | `Localizable.strings` / `strings.xml` / Swift ソース内の String literal |
| クラッシュ | 「起動しない」「落ちる」 | まず `mobile-crash-triage` を呼んで原因特定してから |
| UI 微調整 | 「色変えて」「パディング直して」 | `AppColors.swift` / `AppSpacing.swift` / `themes.xml` |
| Firebase 設定 | 「plist 差し替え」「app id 変えて」 | `Resources/GoogleService-Info-Dev.plist` を `mobile-firebase-setup` で再生成 |
| deps 追加 | 「Google Sign-In 入れて」 | `project.yml` (SPM) / `libs.versions.toml` (Gradle) |
| CI/CD 修正 | 「fastlane で失敗する」 | `.github/workflows/*.yml` / `fastlane/Fastfile` |

### 修正適用

Edit ツールで局所修正。原則:

- 1 ファイル 1 関数の最小変更
- クラッシュ修正の場合は `mobile-crash-triage` の提案通りに直す
- 変更が複数ファイルにまたがるなら diff サマリを `mobile-update-progress.md` に書く

### 公開前の検証

実在するscheme・flavor・ビルド手順を確認し、変更したOSのビルド・関連テスト・設定名と権限の検査、[実操作の確認](../mobile-app-smoke-test/references/acceptance.md)を配信開始前に行う。設定一覧の出力だけでビルド成功としない。失敗や未確認があれば自動配信されるpushを保留し、解消後に確認し直す。公開しない場合はローカルで検証結果を記録して終了。

## Phase 4: push → CI 自動デプロイ

### Step 4-0: pre-push hygiene（Web 版と同じ）

統合担当が基準版と検証済み差分を確認。実行中のGit操作やロック・他の作業があるときは退避や削除をせず、別の作業場所に分ける。変更がないときは送らない。詳細は
`osi-deploy/skills/update-deploy/SKILL.md` の Phase 4-0 参照（同じロジック）。

### Step 4-1: github_push

```
mcp__AI_OSI_URI_Deploy__github_push:
  work_dir: {local_clone_dir}
  repo_owner: {repo_owner}
  repo_name: {repo_name}
  commit_message: "fix: <要約> (mobile-update-deploy)"
```

### Step 4-2: CI 監視 + 自動修正ループ

`deploy-mobile-app` の Phase 6-7 と同じロジックを再利用。iOS/Android どちらか（or 両方）の
workflow を `github_workflow_runs` で監視し、失敗したら `deploy-mobile-app/references/ci-failure-patterns.md` と
照合して auto-fix push。最大 3 回。「鍵待ち」と出たら直すのではなく鍵を入れる（`mobile-secrets-sync`）。

### Step 4-3: TestFlight / Play Internal Track 到達確認

CI green だけでは不十分。実配信が完了したかを別途確認する:

```
# iOS: App Store Connect API から build を pull
ios_get_status({
  bundle_id: "{bundle_id}",
  limit: 3
})
  → 直近ビルドの processing_state が "PROCESSING" or "VALID" になっているか
  → head_sha に紐づくビルドか確認（build number で照合）

# Android: Play Publisher API から version_code を pull
android_get_status({
  package_name: "{package_name}",
  track: "internal"
})
  → 最新の version_code が push 後のものか確認
```

**processing 完了まで通常 10〜30 分**。5分ごとにポーリング、30分でタイムアウト。
タイムアウトしたら `未検証（processing 中）` として正直に報告する。

---

## Phase 5: 検証（DoD ゲート）

| 検証項目 | 方法 | 合格条件 |
|---|---|---|
| コミット一致 | `git rev-parse HEAD` ↔ CI run の `head_sha` | 完全一致 |
| CI green | GitHub Actions API | conclusion=success |
| TestFlight 到達 | `ios_get_status` | 該当ビルドが VALID |
| Play Internal 到達 | `android_get_status` | 該当 version_code が internal track に存在 |
| smoke test | `mobile-app-smoke-test` | crash なしで launch |

対象のOS・配布先に限り、版の照合と主要操作の evidence を全て `mobile-update-progress.md` に貼ってから完了報告。

---

## Phase 6: 完了報告

```
✓ mobile-update-deploy 完了

リポ: https://github.com/{repo_owner}/{repo_name}
コミット: {short_sha} "{commit_message}"
プラットフォーム: {ios / android / both}

変更ファイル: {N} 件
  - apps/ios/{APP_NAME}/Features/HomeView.swift（コピー修正）
  - apps/android/app/src/main/res/values/strings.xml（同期修正）

配信状況:
  📱 TestFlight ビルド {build_number}: VALID
  🤖 Play Internal Track version_code {code}: available

検証:
  - コミット一致: ✓
  - CI green: ✓ (workflow_run {run_id})
  - smoke test: ✓ (crash なし)

次のアクション:
  TestFlight でテスターに配布 or Play Console で内部テスターに配布
```

---

## エラーハンドリング

| Phase | 失敗 | 対応 |
|---|---|---|
| 0 | 配信の鍵が GitHub に無い | `mobile-secrets-sync`（`mobile_keys_to_github`）で入れる |
| 1 | repo 特定できない | ユーザーに repo URL を直接聞く |
| 2 | clone が dirty | `--force` しない、確認 |
| 3 | 該当箇所が複数 | 全箇所を提示し選んでもらう |
| 4 | index.lock | Web 版 Phase 4-0 と同じ hygiene |
| 4 | CI が 3 回失敗 | 最後のログを提示、halt |
| 4-3 | 30 分待っても processing 完了せず | 「未検証」と正直に報告、Apple 側の delay の可能性を案内 |
| 5 | smoke test 失敗 | `mobile-crash-triage` を呼ぶ |

---

## やってはいけないこと

- **既存 TestFlight ビルドを force-upload しない**（build number 衝突で App Store Connect が拒否する）。fastlane が build number を自動 increment する仕組みに任せる。
- **CI green で「配信完了」と言わない**。TestFlight processing が終わるまで待つ。processing 中はビルドがまだ配布不可。
- **Play の production track に勝手に promote しない**。本番昇格は `android_promote` MCP で明示的に指示された時だけ。
- **リポの Bundle ID / Package Name を局所修正で変えない**。変えたい場合は Apple Developer / Firebase 側の再登録が必要 → `deploy-mobile-app` で新規リポを立てるほうが安全。

---

## 関連スキル

- `deploy-mobile-app` — 新規モバイルアプリ作成（既存リポなしならこちら）
- `mobile-app-scaffold` — 新規リポ作成 atomic
- `mobile-crash-triage` — Phase 3 の前に crash 原因を特定する
- `mobile-app-smoke-test` — Phase 5 で呼ばれる
- `ios-testflight-deploy` — Apple 側の詳細ノウハウ
- `android-play-deploy` — Google 側の詳細ノウハウ
