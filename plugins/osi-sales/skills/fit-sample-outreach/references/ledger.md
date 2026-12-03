# 営業の台帳（秘書の置き場）

会社の秘書の置き場（`{{secretary.project_ref}}`）の `secretary` スキーマにある。読み書きは `supabase_execute_sql`。どの問い合わせも `org_id` で自分の会社に絞る。
`org_id` と自分の呼び名は名簿から引く（`select short_name, org_id from secretary.members where lower(email)=lower('<whoami の会社メール>') and is_active`）。
`supabase_execute_sql` から足すときは `org_id` を必ず値で入れる（既定値は画面の接続のときだけ効き、ここでは空になる）。書いたら読み返して確かめる。

## secretary.outreach_targets（当たり先。1社1行）
- 名前など：`name`（会社名）・`name_key`（被りを照らす鍵）・`url`・`domain`・`person`・`person_title`・`email`・`phone`
- 集め方：`channel`（入口：ウェブで探す／名刺／人脈／紹介／発信）・`source`（出どころの名前。例：〈人〉の名刺、〈イベント名〉）・`owner`（担当。名簿の呼び名）
- 届け方：`reach`（フォーム／メール／電話だけ／未確認）・`form_url`
- 進み：`status`（候補 → 準備中 → 送った → 電話した → 返事あり → 面談／見送り）・`next_action`・`next_due`
- 見本：`app_url`・`app_state`（公開中／止めた）・`app_check`（点検の結果）
- 送る前の文面：`draft_route`（フォーム／メール）・`draft_to`・`draft_subject`・`draft_body`・`draft_fields`（フォームに入れる項目の JSON）。状態「準備中」で `draft_body` があり `draft_ok_at` が空のものが「確認待ち」。`draft_ok_by`・`draft_ok_at` は担当者が「送ってよい」を押すと入る。文面を書き換えると OK は自動で外れる。

## secretary.outreach_touches（記録。1回の出来事で1行）
`target_id`・`kind`（メモ／メール送信／フォーム送信／電話／返事／状態）・`by`・`body`・`at`。送った本文はここに残す。

## よく使う形
- 候補を選ぶ：`status = '候補'` かつ `owner = <担当>`（必要なら `source` で絞る）を `created_at` 順に。
- 確認に出す：`status = '準備中'` にして `draft_*` と `app_url` を入れる。
- 送った：記録を1行足し、`status = '送った'`・`next_action`・`next_due` を入れ、`draft_*` を空にする。
- 見送る：理由をメモの記録に残し、`status = '見送り'`。
- 名刺の写真から足す：`meishi-intake.md`。返事を見つけて記録する・営業管理表に結ぶ：`replies.md`。

## 送ったときの書き方（例）
```sql
insert into secretary.outreach_touches (org_id, target_id, kind, by, body)
values ('<org>', <id>, 'メール送信', '<呼び名>', '宛先：<アドレス>\n件名：<件名>\n\n<本文そのまま>');
update secretary.outreach_targets
set status = '送った', next_action = '電話して、届いたか・見ていただけたかを伺う', next_due = '<3営業日後>',
    draft_route = null, draft_to = null, draft_subject = null, draft_body = null, draft_fields = null, draft_at = null,
    draft_ok_by = null, draft_ok_at = null, updated_at = now()
where id = <id>;
insert into secretary.outreach_touches (org_id, target_id, kind, by, body)
values ('<org>', <id>, '状態', '<呼び名>', '準備中 → 送った');
```
会話で担当者が宛先と本文を見てOKしたときは、送る前に `draft_ok_by = '<呼び名>'`・`draft_ok_at = now()` を入れてから送る（営業の画面に、誰がOKしたかが残る）。
