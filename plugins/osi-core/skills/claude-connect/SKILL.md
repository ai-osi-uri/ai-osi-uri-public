---
name: claude-connect
description: >
  Claude（Anthropic の API）を、固定の API キーを作らずに IDフェデレーション（Workload identity federation）でつなぐスキル。
  本人が Claude に一言送るだけで、Claude が道具 `claude_connect` で入れる値を受け取り、Claude in Chrome で Claude Console の画面を進め、
  出てきた 3 つの ID を預けて、1 回呼んで通るかを確かめるところまで行う。本人がやるのはログインと「作成」の確認だけ。
  「Claude をつないで」「Claude を鍵なしでつないで」「フェデレーションでつないで」「API キーを作らずに Claude を使いたい」
  「議事録の要点が作られない」「Claude の鍵が無いと言われた」「AI の鍵を入れたい」で発動。初回セットアップ（getting-started）で
  Claude がまだつながっていないときにも使う。API キー（sk-ant-…）を作らせる案内はしない。
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: Claudeをつなぐ(鍵なし)
---

# Claude をつなぐ（claude-connect）

## 原則

- **API キーを作らせない。** 漏れたら困る固定の鍵を作って貼る手順は使わない。代わりに、道具のサーバーが使うたびに 10 分ほどで切れるトークンを
  Anthropic から出してもらう形（IDフェデレーション）でつなぐ。料金は本人（または会社）の Claude Console の組織に請求される。
- **手順は Claude が進める。本人に読ませない。** 本人が押すのは、Claude Console へのログインと、作る前の確認（OK と送る）だけ。
- **値は道具からもらう。** 入れる値（Issuer URL・Audience・sub）は `claude_connect` の返事にあるものだけを使う。推し量って作らない。
  特に sub は道具が持ち主（会社か本人か）から決める。手で変えると、他の会社のルールとして断られる。
- **お金・規約・アカウント作りは本人。** Claude Console のアカウントを作る、規約に同意する、クレジット（支払い）を入れるボタンは、Claude は押さない。
  必要になったら、何のためにどこで何を押すかを一言で伝えて、本人に押してもらう。
- **API キーは消さない。** すでに API キーを預けていても消さない（作ったアプリの中で Claude を呼ぶ用途はキーが要る）。つなぐとフェデレーションが先に使われる。

## 進め方

1. **いまを見る。** `claude_connect` を引数なしで呼ぶ。
   - 「つながっています」なら、そう伝えて終わり（本人が確かめたいと言えば `check: true` で呼び直す）。
   - まだなら、返事の「Claude Console に入れる値」と「進め方」を手元に置く。返事の最初の一文（会社の設定か、本人の設定か）を本人に一言伝える。
2. **本人に一言断る。** 「Claude Console（Claude の API の管理画面）で、鍵を作らずにつなぐ設定をします。ログインと『作成』の確認だけお願いします」。
3. **画面を開く。** Claude in Chrome（無ければ Claude のアプリの中のブラウザ。使う前に本人に一言）で
   `https://platform.claude.com/settings/workload-identity-federation` を開く。ログイン画面ならログインしてもらう
   （Claude のアプリと同じアカウントでよい。パスワード・確認コードは本人が入れる）。
4. **Connect workload を進める。**
   - 「Connect workload」を押し、提供元は「Custom OIDC」を選ぶ。
   - Issuer URL に道具の値を入れる（末尾の `/` の有無まで同じに）。JWKS は Discovery（自動）。
   - 最後の確認の「ディスカバリードキュメントと JWKS にパブリックインターネットからアクセスできます」にチェックを入れる。
   - 同じ Issuer URL の発行元がもう一覧にあれば、新しく作らずそれを選ぶ（同じ組織で 2 人目以降のとき）。
   - サービスアカウントは新しく作る。名前は道具の値（英小文字・数字・ハイフン）。ワークスペースは Default。
   - ルールの一致条件：Audience に道具の値、Claims に `sub` = 道具の値（完全一致。末尾に `*` を付けない）。
     Scope は `workspace:developer`、Token lifetime は 600 秒。
5. **作る前に見せる。** 入れた値（発行元・サービスアカウント名・Audience・sub・Scope）を本人に見せて、OK と送ってもらってから「作成」を押す。
6. **3 つの ID を読み取る。** 作成後の画面から、サービスアカウント ID（`svac_…`）とルール ID（`fdrl_…`）を読み取る。組織 ID は
   `https://platform.claude.com/settings/organization` の Organization ID（8-4-4-4-12 の形）。本人に貼らせない。
7. **預ける。** `claude_connect` に `organization_id`・`service_account_id`・`federation_rule_id` を渡して呼ぶ。
   道具が Claude を 1 回呼んで確かめ、通ったら預ける（通らなければ預けない）。ルールを 2 つ以上のワークスペースで使うときだけ `workspace_id` も渡す。
8. **伝える。** 「Claude がつながりました。議事録の要点・ToDo・AI 秘書などは、これからこの Claude で動きます」。要点が作れずに止まっていた議事録は、
   次に録ったときに直近 7 日分まで作り直されることも添える。

## 止まったとき

| 出たこと | どうするか |
|---|---|
| 「Workload identity federation」の画面が出ない・Connect workload が押せない | その組織の admin ではない。組織の admin に頼むか、本人が admin の組織に切り替えてもらう |
| Claude Console のアカウントが無い | 本人に platform.claude.com でアカウントを作ってもらう（Claude のアプリの月額プランとは別の契約）。作れたら 3 から続ける |
| 確かめで「残高・クレジットが足りない」 | Claude Console の Billing で本人がクレジットを入れる（お金がかかるので Claude は押さない）。入れたら 7 を呼び直す |
| 確かめで「受け付けませんでした」（401） | Console の認証の履歴（`?tab=history`）に断られた理由が出る。Issuer URL（末尾の `/`）・Audience・sub の打ち間違いが多い。直して 7 を呼び直す |
| 確かめで「トークンは出たが Claude が受け付けない」（403） | ルールの Scope が `workspace:developer` になっていない。直して 7 を呼び直す |
| 会社としてつなぐと言われたが、道具が断った | 会社としてつなげるのは会社の owner・admin だけ。本人の設定としてつなぐ（`for: "me"`）か、会社の owner・admin に頼む |
| ブラウザの道具が無い | 道具の返事の手順を 1 つずつ案内し、本人に押してもらう。3 つの ID は本人に読み上げてもらい、Claude が `claude_connect` に渡す（ID は秘密ではない） |

## やらないこと

- API キーの作り方を案内する、鍵の値を会話に貼らせる。
- Claude Console のアカウントを代わりに作る、規約に同意する、クレジットを入れる。
- 管理用の API（org:admin）で自動で作る（組織の管理の権限を外に渡すのは人の判断に残す、という Anthropic の決まりに沿う）。
- 道具の返事以外の値（自分で考えた sub など）を入れる。
