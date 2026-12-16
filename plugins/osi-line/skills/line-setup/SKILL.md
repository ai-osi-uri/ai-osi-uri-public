---
name: line-setup
description: >
  自分の LINE（個人アカウント）を Claude から使えるようにするセットアップと、つながっているかの確かめ（ヘルスチェック）。
  AI OSI URI LINE 拡張でログインする（拡張が無ければ Claude が入れる）。ログインはこのチャットの中で完結させる：
  QR コードをチャットに出し、スマホの LINE で読み取ってもらい、PIN もチャットに出す（ブラウザやポータルの画面は開かせない）。
  ポータルで先にログインを済ませていた場合だけ、それを受け取る。パソコン無しで（URL のコネクタのサーバーで）つなぐときは、
  拡張と同じくチャットに QR と PIN を出し、済んだら Claude がそのままつなぐ（ブラウザもポータルも開かない・同意は 1 回だけ）。終わったら、できること（読む・下書き・本人の OK のあとで送る）を伝える。
  「LINE のセットアップをして」「LINE のヘルスチェック」「LINE をつないで」「LINE にログインして」「LINE の QR を出して」「LINE の初期設定」
  「LINE がログアウトされた」「LINE を Claude で使いたい」「ポータルで LINE にログインした」などで発動する。
  未読の確認は line-inbox、返信は line-reply、そのほかの操作・設定は line-basics。
requires_connectors:
  - server: AI_OSI_URI_LINE
    provision: mcpb
# スキルの一覧（つないだときに Claude に渡す）に出す短い用途
label: LINEをつなぐ
---

# line-setup（LINE をつなぐ・確かめる）

道具は 2 か所にある。
- PC の AI OSI URI LINE 拡張：`login_status` / `login_qr` / `login_from_portal` / `list_chats`
- URL のコネクタ：`line_login_handoff`（ポータルで済ませたログインの受け取り URL）・`get_download_link` / `local_tools_status`（拡張を入れる・版を比べる）

**ふつうの流れは「このチャットの中で QR → PIN → 完了」。** 本人にブラウザやツールポータルの画面を開かせない。
QR コードも PIN も、このチャットに出す。本人がやるのは「スマホの LINE で QR を読む」「PIN を入れて承認する」の 2 つだけ。
ログインは「サブ端末」として行うので、スマホ・PC 版 LINE と同時に使える。チャットでログインしたログイン情報はこの PC の中だけに保存する。
拡張の既定は「送れる」（0.9.0 から）。ただし送るのは必ず「下書きを見せる → 本人の OK → 1 通送る」の順で、セットアップの中では送らない。

PC の拡張の道具は、返事を 60 秒しか待てない。`login_status` の `waitSeconds` は **45 以下**にする（長くすると途中で切れる）。
待ちきれなかったら、同じ呼び出しをもう一度すればよい（状態を見るだけなので何度呼んでも害は無い）。

## 1. 拡張があるか・版を確かめる
1. `login_status`（`waitSeconds: 0`）を呼ぶ。
2. 呼べない（道具が無い）→ 拡張が入っていない。Claude が入れる：
   1. `get_download_link`（`product: "line-personal"`）で URL を取る。
   2. 返ってきた `install` の手順で、PC のシェル（Mac は `install.mac`、Windows は `install.windows`）か、ブラウザ（`install.browser`）で落として開く。どちらも使えないときは URL を見せて、本人に開いてもらう。
   3. Claude のデスクトップアプリに出る「インストール」だけ本人に押してもらう。押したら、このチャットで「入れた」と送ってもらう。道具が見えるようになったら、そのまま 2 へ進む（見えなければ、新しいチャットで「LINE のセットアップをして」と送ってもらう）。
   - `get_download_link` が「利用権がありません」「配布されていません」と返す・コネクタがつながっていないときは、ツールポータルの「詳細設定 → ツールインストール（DL）」の AI OSI URI LINE から落としてもらう。そこにも無ければ、その会社にまだ配っていないので、運営に頼むよう伝えて止める。
3. 結果に「拡張の版」が出たら、`local_tools_status`（`installed: {"line-personal": "<版>"}`）と比べる。`needs_update` なら 2 と同じ手順で入れ直してもらう（ログインは引き継がれる）。版が出ない（0.7.0 以前）・`login_from_portal` が無い（0.7.x 以前）ときも入れ直しを勧める。
4. 以前に別の LINE 拡張（自作版など）を入れていたら、Claude の「設定 → 拡張機能」で外してもらう。二重に動くと同じ名前の道具が 2 つ出る。

## 2. つなぐ
`login_status` の結果で分ける。

**「ログイン完了」** → もうつながっている。3 の確かめへ（ヘルスチェックのときもここ）。

**未ログイン** → まず `line_login_handoff` を 1 回だけ呼ぶ（本人がポータルで先にログインを済ませていた場合の受け取り）。
- `status: "ready"` → `claim_url` を拡張の `login_from_portal`（`claimUrl`）にそのまま渡す。URL は本人に見せない・ほかに使わない。「ログイン完了」と出たら 3 へ。
  - 「端末の種類」が違うと言われたら、その文のとおり本人に伝える。
- `status: "none"` / `"expired"` → ポータルには案内しない。そのまま下の「チャットでログインする」へ進む。

### チャットでログインする（ふつうはこれ）
1. 次を短く見せて、OK をもらう（初めてつなぐときだけ。OK が無ければ進めない）。
   > この LINE 拡張は非公式で、LINE ヤフー株式会社とは関係がありません。LINE の利用規約に反するおそれや、アカウントが制限されるおそれがあります。
   > ログイン情報はこのパソコンにだけ保存します。Claude から LINE を送るのは、送る前に宛先と文をお見せして、あなたが OK したときだけです。
   > この内容で進めてよいですか？
   - 本人が「つないで」「セットアップして」とはっきり頼んでいて、前にこの説明を受けて OK している（同じ会話で非公式であることを伝え済み）なら、聞き直さない。
2. `login_qr` を呼ぶ。結果に QR の画像・保存先・期限付き URL が出る。
   - QR 画像を**本人に見える形でチャットに出す**（ファイルを本人に送れる道具があれば画像を送る。無ければ結果の画像をそのまま見せる）。見えないと言われたら、保存先の画像を開いてもらう。
   - 一緒に、次をそのまま伝える：
     > スマホで **LINE アプリのアイコンを長押し** して、出てきたメニューの **「QR コードリーダー」** を開き、この QR コードを読み取ってください。
     > （長押しで出ないときは、LINE を開いて「ホーム」→ 右上の「友だち追加」→「QR コード」でも読み取れます）
     > 読み取ったら、スマホで「ログイン」を押してください。PIN をすぐここに出します。
3. 続けて `login_status`（`waitSeconds: 45`）を呼ぶ。PIN が出るまで、出なければもう一度呼ぶ（2〜3 回まで）。
4. PIN が出たら、**すぐこのチャットに大きく出す**（本人を待たせない。ほかの説明と混ぜない）：
   > **PIN：〇〇〇〇〇〇**
   > スマホの LINE に出ている入力欄にこの数字を入れて、承認してください。
   - 会話の途中で文を送れる道具（SendUserMessage など）があれば、それで PIN だけ先に送ってから次の呼び出しに進む。
5. もう一度 `login_status`（`waitSeconds: 45`）を呼び、「ログイン完了」と出たら 3 へ。出なければもう一度呼ぶ。

## 3. 確かめる（ヘルスチェック）
1. `list_chats`（`limit: 3`）を呼び、トーク名が出ることだけ確かめる。中身は読み上げない。
2. 本人に短く返す：ログインしている名前・端末の種類・拡張の版・最新かどうか（1 の 3）・送れるか（読むだけか）。
   - 「保存済みのログイン情報が使えませんでした」と出たら、スマホ側でこの端末が外されている。2 の「未ログイン」からやり直してもらう。

## 4. 本人に伝えること（初めてつないだときだけ・短く）
- 「PC 版 LINE やスマホは、そのまま使えます。」
- 「Claude は、未読のまとめ・返事をしていないトークの確認・返信の文の下書き・送信ができます。送る前には必ず宛先と文をお見せして、OK をもらってから 1 通ずつ送ります。」
- 「Claude から送らせたくないときは、Claude の『設定 → 拡張機能 → AI OSI URI LINE』で『読むだけ』をオンにしてください。」
- 読むだけになっている（`login_status` が「送信: オフ」と言う）ときは、送りたくなったら『読むだけ』をオフにして新しいチャットで始めてもらう、と伝える。
- 「画像やファイルを Claude が読んだときは、『ダウンロード/LINE（Claude）』に保存されます。」
- 始め方の例：「LINE の未読を見せて」「返事してない LINE ある？」「〇〇さんとの LINE を見せて」「〇〇さんへの返信を考えて」

## パソコン無しで使う（URL のコネクタ・サーバーでつなぐ）
スマホの Claude から使いたい・パソコンが閉じていても読みたい、と言われたとき、または拡張の道具が無い（`login_status` が呼べない）のに
URL のコネクタの `personal_line_status` が見えるときはこちら。ログイン情報はパソコンではなく、URL のコネクタのサーバーで封をして持つ。
**本人にブラウザやポータルを開かせない・「できた」と言わせない。** 拡張と同じく、QR も PIN もこのチャットに出し、つなぐのも Claude がやる（リモート MCP 0.304.0〜）。
本人がやるのは「チャットで OK と言う」「スマホの LINE で QR を読む」「PIN を入れて承認する」だけ。同意はチャットの 1 回だけ（ポータルのチェックは無い）。

1. `personal_line_status` を呼ぶ。
   - `connected: true` → もうつながっている。`personal_line_list_chats`（`limit: 3`）で確かめて終わり。
   - `login_in_progress` がある → 前に始めたログインが続いている。4 へ。
   - どちらでもない → 2 へ。
2. 返ってきた `caution` を**1 回だけ**見せて OK をもらう（同じ会話で非公式であることを伝えて OK をもらっていれば聞き直さない）。
   > この LINE のつなぎ方は非公式で、LINE ヤフー株式会社とは関係がありません。LINE の利用規約に反するおそれや、アカウントが制限されるおそれがあります。
   > ログイン情報はコネクタのサーバーに暗号化して置きます。Claude から LINE を送るのは、送る前に宛先と文をお見せして、あなたが OK したときだけです。
   > この内容で進めてよいですか？OK なら、ここに QR コードを出します。
3. OK をもらったら、すぐ `personal_line_login`（`userApproved: true`）を呼ぶ。
   - 手元の拡張も使い続けるなら `device` を拡張と**別のもの**にする（拡張が Android なら `IOSIPAD`）。同じ種類だと片方がログアウトされる。
   - 返ってきた **QR の画像をチャットに出し**、`show_to_user`（LINE アイコンの長押し →「QR コードリーダー」）をそのまま伝える。
   - 画像を本人の画面に出せない（道具の画像が本人に見えない）ときは、`qr_page` のリンクを渡す。そのページに QR → PIN → 完了が 3 秒ごとに自動で出る（見るだけ・15 分・本人以外に渡さない）。
4. 続けて `personal_line_login_status`（`waitSeconds: 45`）を呼ぶ。本人に「済んだら教えて」とは頼まない。
   - `pin` が返ったら、**すぐこのチャットに大きく出す**（会話の途中で文を送れる道具があれば、それで PIN だけ先に送る）。そのあともう一度 `personal_line_login_status` を呼ぶ。
     > **PIN：〇〇〇〇〇〇**
     > スマホの LINE に出ている入力欄にこの数字を入れて、承認してください。
   - 新しい QR が返ったら、それをチャットに出し直す。
   - 3 回続けて変わらなければ、スマホで読み取れたか・承認まで進んだかを本人に聞く。`failed` なら 3 からやり直す。
   - `connected: true` が返ったら、もうつながっている（`personal_line_connect` は呼ばなくてよい）。5 へ。
5. 名前と端末の種類を本人に伝える。
   - まだつないでいなかった人には、つなぐ道具（`personal_line_status` / `personal_line_login` / `personal_line_login_status` / `personal_line_connect`）だけが見えている（読む・送る道具はつないだあとに出る。リモート MCP 2026-12-15〜）。つないだら、本人に新しい会話を始めてもらい、そこで読む・送る（同じ会話のままでは道具の一覧が変わらない）。
6. 外すときは `personal_line_disconnect`（本人の OK のあと）。

- 本人がスマホだけで Claude を使っていて QR を読めないときだけ、`personal_line_status` の `portal_url` を渡し、ポータルの「メールアドレス」でログインしてもらう（メールアドレスとパスワードは本人がその画面で入れる。チャットには貼らせない）。済んだら Claude が `personal_line_connect` を呼ぶ（ポータルのログインから 10 分以内・一度きり）。

| 手元の拡張 | URL のコネクタ |
|---|---|
| `login_status` | `personal_line_status` |
| `login_qr` / `login_status`（PIN） | `personal_line_login` / `personal_line_login_status`（済んだらそのままつなぐ） |
| `login_from_portal` | `personal_line_connect`（ポータルのメールアドレスでログインしたときだけ） |
| `logout_local` | `personal_line_disconnect` |
| `list_chats` / `get_unread_digest` / `get_messages` / `get_media` | `personal_line_list_chats` / `personal_line_unread_digest` / `personal_line_get_messages` / `personal_line_get_media` |
| `find_contact` / `list_contacts` | `personal_line_find_contact` / `personal_line_list_contacts` |
| （URL のコネクタだけ）グループを名前で探す | `personal_line_find_chat`（トーク一覧に出ない、しばらく投稿の無いグループも探せる。リモート MCP 0.177.0〜） |
| `draft_message` / `send_draft` | `personal_line_draft_message` / `personal_line_send_draft` |
| `draft_group` / `create_group` / `leave_chat` | `personal_line_draft_group` / `personal_line_create_group` / `personal_line_leave_chat` |
| （URL のコネクタだけ）グループのメンバーを見る | `personal_line_list_members`（一人ずつ友だちかどうかも出る。リモート MCP 0.178.0〜） |
| （URL のコネクタだけ）友だち追加 | `personal_line_draft_add_friend`（グループのメンバーから `chatId`＋`mid`、または `lineId`）→ 相手の名前を本人に見せて OK → `personal_line_add_friend`（0.178.0〜） |
| （URL のコネクタだけ）グループに招待する・グループから外す | `personal_line_draft_group_members`（`action` が `invite` か `remove`）→ グループ名と対象の人を本人に見せて OK → `personal_line_update_group_members`（0.178.0〜。外すとトークに出てメンバー全員に見える） |
| （URL のコネクタだけ）届いた画像・ファイルを書類の置き場に保存する | `personal_line_get_messages` で `media: true` の `id` を確かめる → `personal_line_save_media`（`chatId`・`messageIds`・`out_dir`）。サーバーが LINE から落としてそのまま置き場に入れるので、大きい PDF も入る（0.237.0〜。25MB まで。オープンチャットはまだ） |
| （URL のコネクタだけ）画像・ファイルを送る | 書類の置き場に置く（`files_upload_url` で上げる、または `files_put`）→ `personal_line_draft_file`（`to`・`file`）→ 宛先・ファイル名・大きさを本人に見せて OK → `personal_line_send_file`（0.217.0〜。1:1 とグループだけ。公式アカウントなど暗号なしの相手にはまだ送れない） |

オープンチャットは URL のコネクタの道具で扱える（リモート MCP 0.130.0〜）。`personal_line_list_chats` に参加中のオープンチャット（`kind` が「オープンチャット」・`chatId` は `m…`）も出て、`personal_line_get_messages` で読み、`personal_line_draft_message` → 本人の OK → `personal_line_send_draft` で送る。送ると参加者の全員に見えるので、下書きを見せるときに人数も伝える。オープンチャットの画像やファイルの中身・メンション・退室は LINE アプリで行う。手元の拡張の道具はオープンチャットを扱わない。

両方つながっているときは、手元の拡張を先に使う（ログイン情報が手元にだけあるほうを優先）。

## 困ったとき
| 様子 | すること |
|---|---|
| チャットの QR が切れた・読み取れない・「ログイン処理が途中で終了しました」 | `login_qr` を `restart: true` で呼び直し、新しい QR をチャットに出す |
| `login_status` が「60 秒以内に返事が無い」で切れた | `waitSeconds` を 45 以下にして、もう一度呼ぶ（状態を見るだけなので害は無い） |
| LINE アイコンの長押しで「QR コードリーダー」が出ない | LINE を開いて「ホーム」→ 右上の「友だち追加」→「QR コード」で読み取ってもらう |
| PIN を入れる画面がスマホに出ない | スマホの LINE を開き直す。出なければ `login_qr` を `restart: true` でやり直す |
| `line_login_handoff` が `expired` | ポータルの受け取りは 10 分で切れる。ポータルに戻さず、チャットでログインする |
| `login_from_portal` が「切れているか、もう使われています」 | ポータルに戻さず、チャットでログインする |
| PC 版 LINE がログアウトされる | 拡張の設定「接続する端末の種類」が DESKTOPWIN / DESKTOPMAC になっている。ANDROIDSECONDARY に戻してログインし直す |
| Android タブレットの LINE がログアウトされる | 拡張の設定を IOSIPAD にしてログインし直す |

メールアドレスとパスワードは、チャットに貼ってもらわない（拡張の設定欄に入れてもらう）。
やめたい・連携を解除したいときは line-basics の「連携を解除する」。
