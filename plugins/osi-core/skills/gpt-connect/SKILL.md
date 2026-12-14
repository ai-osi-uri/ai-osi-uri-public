---
name: gpt-connect
description: >
  GPT（OpenAI の API）を、固定の API キーを作らずに IDフェデレーション（Workload identity federation）でつなぐスキル。
  本人が Claude に一言送るだけで、Claude が道具 `gpt_connect` で入れる値を受け取り、Claude in Chrome で OpenAI Platform の画面を進め、
  出てきた 2 つの ID を預けて、1 回呼んで通るかを確かめるところまで行う。本人がやるのはログインと「作成」の確認だけ。
  「GPT をつないで」「ChatGPT を鍵なしでつないで」「OpenAI をフェデレーションでつないで」「API キーを作らずに GPT を使いたい」
  「アプリのレビュー（ChatGPT）が出ない」「OpenAI の鍵が無いと言われた」で発動。API キー（sk-…）を作らせる案内はしない。
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: GPTをつなぐ(鍵なし)
---

# GPT をつなぐ（gpt-connect）

Claude をつなぐスキル（claude-connect）と同じ考え方で、相手が OpenAI になったもの。

## 原則

- **API キーを作らせない。** 漏れたら困る固定の鍵を作って貼る手順は使わない。代わりに、道具のサーバーが使うたびに短い時間（最長 1 時間）で切れるトークンを
  OpenAI から出してもらう形（IDフェデレーション）でつなぐ。料金は本人（または会社）の OpenAI Platform の組織に請求される。
- **手順は Claude が進める。本人に読ませない。** 本人が押すのは、OpenAI Platform へのログインと、作る前の確認（OK と送る）だけ。
- **値は道具からもらう。** 入れる値（OIDC Issuer URL・Audience・sub）は `gpt_connect` の返事にあるものだけを使う。推し量って作らない。
  特に sub は道具が持ち主（会社か本人か）から決める。手で変えると、他の会社の設定として断られる。
- **会社の設定か本人の設定かを必ず分けて伝える。** 道具の返事の最初の一文をそのまま本人に伝える。
- **お金・規約・アカウント作りは本人。** OpenAI Platform のアカウントを作る、規約に同意する、入金するボタンは、Claude は押さない。
- **API キーは消さない。** すでに OpenAI の API キーを預けていても消さない（作ったアプリの中で GPT を呼ぶ用途はキーが要る）。つなぐとフェデレーションが先に使われる。

## 進め方

1. **いまを見る。** `gpt_connect` を引数なしで呼ぶ。
   - 「つながっています」なら、そう伝えて終わり（本人が確かめたいと言えば `check: true` で呼び直す）。
   - まだなら、返事の「OpenAI Platform に入れる値」と「進め方」を手元に置く。返事の最初の一文（会社の設定か、本人の設定か）を本人に一言伝える。
2. **本人に一言断る。** 「OpenAI Platform（GPT の API の管理画面）で、鍵を作らずにつなぐ設定をします。ログインと『作成』の確認だけお願いします」。
3. **画面を開く。** Claude in Chrome（無ければ Claude のアプリの中のブラウザ。使う前に本人に一言）で
   `https://platform.openai.com/settings/organization/security` を開く。ログイン画面ならログインしてもらう（パスワード・確認コードは本人が入れる）。
   組織が 2 つ以上あれば、つなぐ組織を選ぶ。
4. **発行元（Workload Identity Provider）を作る。** Organization Settings → Security の「Workload Identity Provider」で、
   同じ Issuer URL の発行元がすでにあればそれを開いて 5 へ。無ければ「Create provider」を押し、道具の Name・OIDC Issuer URL（末尾の `/` の有無まで同じに）・Audience を入れる。
   Discovery URL・JWKS のアップロード・Attribute transformations は空のまま。
5. **サービスアカウントにつなぐ。** 作った発行元の詳細で「Add service account mapping」を押し、道具の Name・Key（`sub`）・Value（道具の sub。完全一致、末尾に `*` を付けない）を入れる。
   プロジェクトを選び、サービスアカウントを新しく作る（名前は道具の値）。Permissions は既定のまま。
6. **作る前に見せる。** 最初に何かを作るボタン（発行元の作成）を押す前に、入れる値（Issuer URL・Audience・sub・プロジェクト・サービスアカウント名）を本人に見せて、OK と送ってもらう。
   一度の OK で最後まで進めてよい。
7. **2 つの ID を読み取る。** 発行元の詳細の ID（Identity provider ID）と、マッピングでつないだサービスアカウントの ID（プロジェクトの Service accounts にも出る）。本人に貼らせない。
8. **預ける。** `gpt_connect` に `identity_provider_id`・`service_account_id` を渡して呼ぶ。道具が GPT を 1 回呼んで確かめ、通ったら預ける（通らなければ預けない）。
9. **伝える。** 「GPT がつながりました（会社の設定／あなたの設定）。アプリのレビュー（ChatGPT）などは、これからこの設定で動きます」。

## 止まったとき

| 出たこと | どうするか |
|---|---|
| 「Workload Identity Provider」が出ない・作れない | その組織の Owner ではない。組織の Owner に頼むか、本人が Owner の組織に切り替えてもらう |
| OpenAI Platform のアカウントが無い | 本人に platform.openai.com でアカウントを作ってもらう（ChatGPT の月額プランとは別の契約）。作れたら 3 から続ける |
| 確かめで「残高・利用枠が足りない」（429） | OpenAI Platform の Billing で本人が入金する（お金がかかるので Claude は押さない）。入れたら 8 を呼び直す |
| 確かめで「受け付けませんでした」 | Issuer URL（末尾の `/`）・Audience・sub の打ち間違いか、マッピングが無効・2 つ以上一致している。直して 8 を呼び直す |
| 確かめで「トークンは出たが OpenAI が受け付けない」（401・403） | マッピングの Permissions を既定に戻すか、モデルを読む権限を足す。直して 8 を呼び直す |
| 会社としてつなぐと言われたが、道具が断った | 会社としてつなげるのは会社の owner・admin だけ。本人の設定としてつなぐ（`for: "me"`）か、会社の owner・admin に頼む |
| ブラウザの道具が無い | 道具の返事の手順を 1 つずつ案内し、本人に押してもらう。2 つの ID は本人に読み上げてもらい、Claude が `gpt_connect` に渡す（ID は秘密ではない） |

## やらないこと

- API キーの作り方を案内する、鍵の値を会話に貼らせる。
- OpenAI Platform のアカウントを代わりに作る、規約に同意する、入金する。
- 管理用の API（Admin API キー）で自動で作る（管理の鍵を預かることになるため）。
- 道具の返事以外の値（自分で考えた sub など）を入れる。
