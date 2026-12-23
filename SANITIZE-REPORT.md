# サニタイズ要確認レポート

対象プラグイン: osi-creative, osi-sales, osi-docs, osi-deploy, osi-mobile-deploy, osi-knowledge, osi-finance, osi-core, osi-backoffice, osi-secretary, osi-marketing, osi-line, osi-note

以下の 111 箇所に要注意語が残っています。publish 前に人手で確認してください（自動削除は文書を壊すため行いません）。

| ファイル | 行 | 語 | 抜粋 |
|---|---|---|---|
| plugins/osi-creative/skills/ai-video-production/references/hook-insight.md | 57 | CAIO | この一言だと、B4（会社にひとりAIの意思決定者を置く＝CAIO）がそのまま答えになる。 |
| plugins/osi-creative/skills/vp-corporate-card/SKILL.md | 8 | Plaud | connector_prose_ok:  # Plaud は「音声の入手経路の例」。このスキルが呼ぶわけではない |
| plugins/osi-creative/skills/vp-corporate-card/SKILL.md | 40 | Plaud | \| **A. 音声1本**（既定） \| 社長・担当が60〜90秒喋った音声／Plaud文字起こし \| 材料を集める時間がないとき。「1分喋ってください」で済む \| |
| plugins/osi-backoffice/skills/contract-send/_旧版_S3方式_20260817/docusign-and-s3.md | 30 | 共有ドライブ | - **file tools（Mac）**：outputs と共有ドライブのみ書ける。 |
| plugins/osi-backoffice/skills/contract-send/references/storage-and-naming.md | 3 | 共有ドライブ | 契約の正本は Drive の**契約書フォルダ**（`{契約書ルート}`）。マウント済み共有ドライブに書くと Drive に同期される。 |
| plugins/osi-deploy/skills/create-app/references/screen-structure.md | 38 | Notion | Salesforce・Notion・Linear など、業務アプリの定番はみなこの作りになっている。 |
| plugins/osi-deploy/skills/create-app/references/aws-app-gotchas.md | 54 | 共有ドライブ | 初回 apply 前に **`tf-state-backend` スキル**を呼ぶ（state基盤の作成＋backend.tf差し込み）。既存のローカルstateアプリは同スキルの migrate-existing（`aws_terrafo |
| plugins/osi-deploy/skills/create-app/references/drive-record.md | 21 | Notion | Notion のリード一覧に案件が登録されていれば、対応する Drive 案件フォルダが存在する。 |
| plugins/osi-deploy/skills/create-app/references/drive-record.md | 66 | Notion | \| 案件 \| （Notion リード ID / 案件名 / なし） \| |
| plugins/osi-deploy/skills/aws-static-deploy/SKILL.md | 41 | 共有ドライブ | 共有ドライブの `.deploy-credentials/.env` は **任意フォールバック**としてのみ参照する。 |
| plugins/osi-deploy/skills/update-deploy/SKILL.md | 110 | GITHUB_ORG | \| `repo_owner` \| `ai-osi-uri` または個人 username \| 既定は GITHUB_ORG / GITHUB_USERNAME \| |
| plugins/osi-deploy/skills/tf-state-backend/SKILL.md | 76 | 共有ドライブ | 6. コード一式＋HANDOFF を共有ドライブへ退避（揮発対策） |
| plugins/osi-deploy/skills/tf-state-backend/SKILL.md | 161 | 共有ドライブ | 復旧時にバケット/キーが分からなくなる**。コード一式を共有ドライブの案件フォルダへ退避する。 |
| plugins/osi-deploy/skills/credential-handoff/SKILL.md | 128 | 共有ドライブ | \| Google Cloud サービスアカウント \| 鍵を作っただけでは Drive のファイルを読めない \| 対象ファイル／共有ドライブをサービスアカウントのメールに閲覧共有し、Drive API を有効化する \| |
| plugins/osi-deploy/skills/setup-deploy-environment/SKILL.md | 4 | 共有ドライブ | デプロイを使えるようにする初回セットアップ。**共有ドライブの .env は使わず**、 |
| plugins/osi-deploy/skills/setup-deploy-environment/SKILL.md | 24 | 共有ドライブ | > 旧版は `.deploy-credentials/.env` にトークンを書き込んでいたが、平文・共有ドライブ同期・ |
| plugins/osi-deploy/skills/setup-deploy-environment/SKILL.md | 30 | 共有ドライブ | （社内手順：共有ドライブ「環境構築キット」参照） |
| plugins/osi-sales/config/osi-sales-settings.example.md | 12 | Notion | 案件情報の**正本**。Notion のリード一覧は 2026-07 に、Google スプレッドシート版は |
| plugins/osi-sales/config/osi-sales-settings.example.md | 98 | Notion | - 旧NotionのIDと現在のフォルダ番号は途中から乖離している。 |
| plugins/osi-sales/skills/proposal-package/SKILL.md | 65 | Plaud | \| Plaud \| デモ後の文字起こしは貼り付けで受ける \| |
| plugins/osi-sales/skills/proposal-package/SKILL.md | 108 | 共有ドライブ | - 台帳・案件フォルダ・共有ドライブ（下の表） |
| plugins/osi-sales/skills/proposal-package/SKILL.md | 626 | Plaud | デモ後に Plaud 文字起こしが渡されたら： |
| plugins/osi-sales/skills/new-lead-registration/scripts/ledger.py | 77 | 共有ドライブ | os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*/共有ドライブ/*/osi-profile.md"), |
| plugins/osi-sales/skills/session-review/SKILL.md | 58 | Plaud | - **必須**: 伴走セッションの文字起こし（Plaud 等。話者ラベル付き／なしの両対応）。 |
| plugins/osi-sales/skills/session-review/SKILL.md | 59 | Plaud | - **取得はまず Plaud MCP から**：コネクタ（`list_files` / `get_transcript` 等）が |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 4 | Plaud | 商談議事録を文字起こし（会社の議事録DB＝秘書の置き場、または Plaud）から自動生成し、Drive の `03_制作・成果物/` に docx として格納したうえで、議事録から営業状況（ステータス・確度・次アクション・期日・金額・窓口・ |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 34 | Plaud | AS-IS では、Plaud で録音した文字起こしを主担当が手で読み込み、 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 46 | Plaud | Plaud MCP から文字起こしを直接取得して全自動化する（貼り付けも従来どおり可）。営業状況は AI が判断して |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 95 | Plaud | \| 会社の議事録DB（`secretary.project_ref` が無い／`supabase_execute_sql` が無い） \| Step 2-A を飛ばし、Plaud MCP（Step 2-B）から取る \| |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 96 | Plaud | \| Plaud（`connectors.plaud: false` またはツールが無い） \| 議事録DBがあればそこから取る（Step 2-A）。無ければ文字起こしは貼り付け・ファイル（txt/docx）で受ける（Step 2-C） \| |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 113 | Plaud | - 議事録DB・Plaud MCP から取得した（または貼り付けられた）文字起こしを読み、 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 125 | Plaud | 2. 文字起こしを取得（会社の議事録DB（秘書の置き場）→ Plaud MCP の順に直接取得が基本／貼り付け・Gmail転送・Drive はフォールバック） |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 176 | Plaud | （Plaud の自動転送メール・Gemini のメモ・議事録パートナーの文字起こし）。Plaud につながっていなくても、 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 184 | Plaud | - 0 件 → 2-B へ（録音が終わってから届くまで数分かかる。Plaud 側にはすぐある） |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 185 | Plaud | 2. **本文を取る**：`id` で `body` を取る（話者ラベル付きの全文。Plaud の文字起こしと同じもの）。 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 190 | Plaud | ### 2-B: Plaud MCP で直接取得（秘書が無い会社ではプライマリ） |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 192 | Plaud | Plaud MCP コネクタ（ツール名に `plaud` を含む `list_files` / `get_file` / |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 203 | Plaud | 3. `get_note`（Plaud の AI 要約）は **参考情報に留める**。サマリ・次アクションの構造化は |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 204 | Plaud | Step 3 で Claude 自身が全文から行う（Plaud 要約の転記で済ませない）。 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 208 | Plaud | ### 2-C: フォールバック（議事録DB・Plaud のどちらにも無い／道具が無い場合） |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 211 | Plaud | 1. **チャットへの貼り付け**：従来どおり Plaud アプリからのコピペを受け付ける |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 212 | Plaud | 2. **Gmail 転送メール**：Plaud から Gmail に自動転送されている場合、Gmail 検索 |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 216 | Plaud | どれも無ければ `AskUserQuestion` で「Plaud の文字起こしを貼り付けてください |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 477 | Plaud | - **議事録DBに該当が無い（届くまでの時間差・秘書に流れていない録音）** → 2-B の Plaud MCP へ。両方に無ければ 2-C |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 479 | Plaud | - **Plaud MCP が 401 / 未認証** → `login` ツールでサインインを促して再試行。直らなければ 2-C へフォールバック |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 480 | Plaud | - **Plaud に該当録音が無い** → 条件を緩めて再検索 → 無ければ貼り付け / Gmail / Drive へフォールバック |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 491 | Plaud | - `references/transcript-parsing.md` — 【共通・正本】文字起こしの取得（議事録DB / Plaud MCP / フォールバック）・特徴対処・話者推定（session-review / shodan-pr |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 503 | Plaud | - 「今日の○○社の録音を議事録にして」（← 議事録DB／Plaud MCP で直接取得） |
| plugins/osi-sales/skills/meeting-minutes/SKILL.md | 505 | Plaud | - 「Plaud の文字起こしを議事録にして」 |
| plugins/osi-sales/skills/meeting-minutes/evals/evals.json | 11 | Plaud | "Step 2-A: 会社の議事録DB（秘書の置き場）から文字起こしを取る。無ければ Plaud・貼り付け", |
| plugins/osi-sales/skills/meeting-minutes/evals/evals.json | 19 | Plaud | "prompt": "Plaudの文字起こしを議事録に", |
| plugins/osi-sales/skills/meeting-minutes/evals/evals.json | 22 | Plaud | "Step 2-B: Plaud から文字起こしを取る", |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 15 | Plaud | 秘書の置き場には、会社に届いた議事録が **全員分** たまっている（Plaud の自動転送メール・ |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 16 | Plaud | Gemini のメモ・議事録パートナーの文字起こし）。Plaud につながっていなくても、 |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 29 | Plaud | \| `kind` \| `plaud`（Plaud の転送メール）/ `gemini`（Gemini のメモ）/ `partner`（議事録パートナー） \| |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 31 | Plaud | \| `subject` \| 件名（Plaud の録音名が入る。`[Plaud-AutoFlow] MM-DD ミーティング：…` の形） \| |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 34 | Plaud | \| `body` \| 話者ラベル付きの全文（`[Speaker 1] …` の形。Plaud の文字起こしと同じもの） \| |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 56 | Plaud | 4. `partner_todos`・Plaud の要約部分は **参考情報に留める**（構造化は必ず全文から）。 |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 57 | Plaud | 5. **届くまでの時間差**：録音が終わってから届くまで数分かかる。候補に無ければ ② Plaud MCP を見る |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 58 | Plaud | （Plaud 側にはすぐある）。両方に無ければ ③ 以降へ。 |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 64 | Plaud | ### ② Plaud MCP（秘書が無い会社ではプライマリ） |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 66 | Plaud | Plaud MCP コネクタが接続されていれば、ユーザーに貼り付けさせずに直接取得する。 |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 74 | Plaud | \| `get_note` \| Plaud の AI 要約・アクションアイテム — **参考情報に留める**（構造化は必ず全文から） \| |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 85 | Plaud | 従来の Plaud アプリからのコピペ。テキストがそのまま会話に貼られていれば最優先でそれを使う |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 90 | Plaud | Plaud → Gmail の自動転送を設定している運用向け。Gmail 検索（`search_threads`）で |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 100 | Plaud | `AskUserQuestion` で「Plaud の文字起こしを貼り付けてください（または録音名・日付を |
| plugins/osi-sales/skills/meeting-minutes/references/transcript-parsing.md | 105 | Plaud | ## 2. 文字起こしの特徴と対処（Plaud 由来・議事録DB由来とも共通） |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 6 | Plaud | Plaud の文字起こしから「初回で握れた／失敗した項目」を抽出し、初回チェックリスト（references/ |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 9 | Plaud | 「Plaud文字起こしから握れた/失敗を抽出して」など、商談の事前準備・初回チェックリストの作成や |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 42 | Plaud | 商談 後 ──▶ EXTRACT モード：Plaud文字起こし → 握れた/失敗を採点 → チェックリストを育てる |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 177 | Plaud | **まず Plaud MCP で直接取得**：コネクタ（`list_files` / `get_transcript` 等）が利用可能なら、 |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 249 | Plaud | - `references/extraction-guide.md` — Plaud 文字起こしの採点基準とチェックリスト更新の型。 |
| plugins/osi-sales/skills/shodan-prep/SKILL.md | 258 | Plaud | - 「◯◯社の Plaud 文字起こし、握れた/失敗を抽出して」 |
| plugins/osi-sales/skills/shodan-prep/evals/evals.json | 37 | Plaud | "prompt": "Plaudの文字起こしから、初回で握れたことと失敗したこと抜き出してチェックリスト育てて", |
| plugins/osi-sales/skills/shodan-prep/references/initial-checklist.md | 4 | Plaud | 商談 **後** は Plaud 文字起こしから「握れた / 失敗した」を判定する採点軸として使う。 |
| plugins/osi-sales/skills/shodan-prep/references/initial-checklist.md | 8 | Plaud | > 高契約率の成功パターン）から組んでいる。代表 3〜5 件の Plaud 文字起こしを投入するたびに、 |
| plugins/osi-sales/skills/shodan-prep/references/extraction-guide.md | 1 | Plaud | # 抽出ガイド：Plaud 文字起こし → 握れた/失敗の採点とチェックリスト更新 |
| plugins/osi-sales/skills/shodan-prep/references/extraction-guide.md | 22 | Plaud | - Plaud 特有のクセ（句読点が少ない・話者ラベルが曖昧・聞き間違い）に注意。数字や固有名は怪しければ |
| plugins/osi-sales/skills/meeting-ready-check/SKILL.md | 51 | Plaud | - 議事録はツールポータルを先に見る。それで終わらせず、録音（Plaud など）・メール・これまでに作った資料やアプリ |
| plugins/osi-mobile-deploy/skills/deploy-mobile-app/SKILL.md | 169 | GITHUB_ORG | \| GITHUB_ORG \| `ai-osi-uri` / `personal` \| `create-app` の `USE_ORG` 判定に準拠 \| |
| plugins/osi-docs/skills/business-flow-asis-tobe/references/data-schema.md | 135 | 共有ドライブ | { "name": "Excel管理簿", "where": "営業共有ドライブ" } |
| plugins/osi-docs/skills/business-flow-asis-tobe/references/data-schema.md | 167 | Notion | \| `name`    \| yes  \| ドキュメント名（例：「契約書ドラフト Word」「Notion 商談 DB」） \| |
| plugins/osi-finance/README.md | 199 | 共有ドライブ | 顧客が決めるのは「OSI Finance ルートをどこに置くか」1問だけ（**共有ドライブ推奨**）、配下は規定ツリーで固定 |
| plugins/osi-finance/config/osi-finance-settings.example.md | 272 | 共有ドライブ | 共有ドライブに1つ作り、配下は規定ツリー（00.契約書／01.受領請求書／02.送付請求書／03.経費管理）で固定。 |
| plugins/osi-finance/config/osi-finance-settings.example.md | 277 | 共有ドライブ | \| OSI Finance ルートの場所 \| {{DRIVE_ROOT_LOCATION 例: 共有ドライブ「経理」直下／マイドライブ（要・経理チーム共有）}} \| |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 60 | Plaud | - 予備：`mail_*` が使えない環境だけ、既存下書きへの添付に Claude in Chrome（ブラウザ操作の `file_upload`）、本文パーソナライズに Obsidian（`obsidian-knowledge-consu |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 218 | CAIO | - **グループが複数の対象月にまたがる場合は、対象月を摘要・明細名に必ず残す**（例「CAIO業務 2026年4〜6月分」）。 |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 319 | 共有ドライブ | `02.送付請求書/YYYY-MM/` は**台帳フォルダ（ルート）からの相対パス**であって、共有ドライブ直下からの |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 325 | 共有ドライブ | これらのツールは「台帳フォルダ」を知らないので、相対パスのまま渡すと**共有ドライブ直下**に |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 331 | 共有ドライブ | - 保存後に **(a) `{ledger_dir}/02.送付請求書/YYYY-MM/` に実ファイルがあること、(b) 共有ドライブ直下や |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 338 | 共有ドライブ | > 共有ドライブ直下の `02.送付請求書/2026-09/` に置かれた（正しくは `{{paths.finance}}/02.送付請求書/2026-09/`）。 |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 339 | 共有ドライブ | > 相対パス `02.送付請求書/…` を、台帳フォルダではなく共有ドライブのルートを起点に解決したのが原因。 |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 374 | Plaud | - 当月ご一緒した取り組みを **Obsidian（`30_Projects/_Active/{社名}/議事録`、`obsidian-knowledge-consult` 経由）→ Plaud → Drive** の順で拾い、お礼文に1段落 |
| plugins/osi-finance/skills/osi-finance-invoice/SKILL.md | 472 | 共有ドライブ | - **共有ドライブ直下に `02.送付請求書` ができている**：保存先を台帳フォルダ起点で解決していない（手順4-2）。中身は `{ledger_dir}/02.送付請求書/_ドライブ直下から移動_YYYYMMDD/` へ退避し、正しい |
| plugins/osi-finance/skills/osi-finance-plan/SKILL.md | 46 | CAIO | 実績は勘定科目、計画は計画自身の切り方（CAIO契約売上、コンサル外注、通信費の内訳…）で、 |
| plugins/osi-finance/skills/osi-finance-setup/SKILL.md | 124 | 共有ドライブ | OSI Finance/                 ← 顧客が決めるのはこの置き場所だけ（共有ドライブ推奨） |
| plugins/osi-finance/skills/osi-finance-ar-sync/SKILL.md | 87 | CAIO | `INV-2026-07-016` は 対象月 2026-06 の行（CAIO 550,000）と 2026-07 の行（準備金 1,375,000 / 2,200,000）が |
| plugins/osi-finance/docs/導入マニュアル.md | 47 | 共有ドライブ | \| Google Workspace（**共有ドライブ**）＋ デスクトップアプリ \| 必須 \| 台帳・契約書・証憑の保管 \| |
| plugins/osi-finance/docs/導入手順書.md | 35 | 共有ドライブ | \| Google Workspace（共有ドライブ推奨） \| 必須 \| 台帳・契約書・証憑の保管 \| |
| plugins/osi-core/skills/transcript-router/SKILL.md | 36 | Plaud | - **テキストが貼られていなくても**、「今日の○○の録音を」「さっきの Plaud を」のように |
| plugins/osi-core/skills/transcript-router/SKILL.md | 37 | Plaud | Plaud 録音を指す一言が来ている（→ 下の「Plaud MCP からの取得」で先に本文を確保してから判定） |
| plugins/osi-core/skills/transcript-router/SKILL.md | 39 | Plaud | ## Plaud MCP からの取得（貼り付け不要の入口） |
| plugins/osi-core/skills/transcript-router/SKILL.md | 40 | Plaud | Plaud MCP コネクタ（`list_files` / `get_transcript` 等）が利用可能なら、文字起こしの |
| plugins/osi-core/skills/transcript-router/evals/evals.json | 17 | Plaud | "prompt": "さっきのPlaudの録音、次に何を話すか論点出して", |
| plugins/osi-core/skills/transcript-router/evals/evals.json | 20 | Plaud | "Plaud の list_files / get_transcript で文字起こしを先に取る", |
| plugins/osi-core/skills/getting-started/SKILL.md | 88 | Plaud | 3. 見えているツール名から、繋がっているコネクタを列挙する（AI OSI URI（マネージドのカスタムコネクタ。`health_check` / `whoami` / `list_projects` と Deploy の道具が見える）/  |
| plugins/osi-core/skills/getting-started/SKILL.md | 142 | Plaud | \| MoneyForward / DocuSign / Plaud / Obsidian \| 軽い読み取り 1 回 \| 同上 \| |
| plugins/osi-core/skills/getting-started/references/tiers.md | 93 | Plaud | \| osi-sales \| `meeting-minutes` \| slack, box, plaud \| ○ \| 商談議事録を文字起こし（会社の議事録DB＝秘書の置き場、または Plaud）から自動生成し、Drive の `03_制作・成 |
| plugins/osi-core/workflows/README.md | 8 | Plaud | \| 1 \| [商談録音 → 提案書](01-shodan-to-proposal.md) \| 「○○社の録音、提案まで持っていって」 \| 1（議事録に Plaud/Drive）→ 0 \| 60〜90 分 \| |
| plugins/osi-core/workflows/01-shodan-to-proposal.md | 7 | Plaud | - 文字起こし（Plaud / 会議ツール / 手書きメモ） |
| plugins/osi-secretary/skills/secretary-flow/SKILL.md | 5 | Notion | Slack・Notion・添付ファイル）から作り直す・足すスキル。今の業務定義との違い（足す行・変わる行・やめる行）を見せ、会話で直してから書き込む。 |
