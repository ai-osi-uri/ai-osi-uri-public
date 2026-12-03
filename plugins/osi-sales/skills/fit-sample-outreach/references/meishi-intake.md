# 名刺の写真から当たり先を足す

会話に名刺の写真が貼られたら、読み取って営業の台帳（`ledger.md`）に入口「名刺」で足し、そのまま §3 の「調べる」へ進む。
写真を撮る人がやるのは**写真を貼ることと、送る前の「送ってよい」だけ**にする。途中で聞くのは、止まる条件に当たったときだけ。

## 1. 送り主（＝担当）を決める
- 写真を貼った本人が送り主で担当。`whoami` で本人の会社メールを取り、名簿で呼び名と会社を引く：
  ```sql
  select short_name, display_name, org_id from secretary.members
  where lower(email) = lower('<本人の会社メール>') and is_active;
  ```
- 名簿にいなければ止まり、「会社の名簿に入っていないので、台帳に足せません」と伝える（他人の名前で足さない）。
- 肩書・電話・署名は `{{outreach.senders}}` か、会話で渡された送り主の設定を使う。無い項目は手紙に書かない（推し量らない）。

## 2. 写真を読む
- 書いてあることだけを取り出す：会社名（法人の種類も名刺のとおり）・名前（姓 名）・肩書・部署・メール・電話・ホームページ。書いていない項目は空にする。
- 1枚の写真に何枚写っていてもよい。名刺でないもの・自社のメンバーの名刺は外す。
- 読めない字があれば、その名刺だけ「読めない」と返し、ほかは進める。写真は台帳にもファイルにも残さない。
- メールのドメインがフリーメール・プロバイダ（gmail.com・yahoo.co.jp・icloud.com・携帯会社・ne.jp / or.jp など）なら、そのドメインは会社のものとして扱わない。

## 3. 被りを照らす（足す前に必ず）
- 社名の鍵：全角半角をそろえ、会社の種類（株式会社・有限会社・合同会社・一般社団法人・(株)・㈱ など）・空白・記号を除き、小文字にしたもの。
- ドメイン：ホームページの URL（無ければ会社のメールのドメイン）から `www.` を除いたホスト。SNS・無料ホームページ（facebook.com・instagram.com・note.com・wixsite.com など）は照らさない。
- 当たり先と営業管理表の両方を見る（`<org>` は §1 の org_id）：
  ```sql
  select id, name, owner, status from secretary.outreach_targets
  where org_id = '<org>' and (name_key = '<社名の鍵>' or (domain is not null and domain = '<ドメイン>'));

  select case_id, account, status, assignee from secretary.accounts a
  where org_id = '<org>' and (
    exists (select 1 from unnest(array[a.account] || coalesce(a.aliases,'{}')) n
            where lower(regexp_replace(normalize(n, NFKC),
              '株式会社|有限会社|合同会社|合資会社|合名会社|一般社団法人|一般財団法人|医療法人|\(株\)|\(有\)|[\s・,.\-_()（）「」]', '', 'g')) = '<社名の鍵>')
    or lower(regexp_replace(coalesce(a.url,''), '^https?://(www\.)?([^/]+).*$', '\2')) = '<ドメイン>'
    or '<ドメイン>' = any(a.aliases));
  ```
- どちらかに当たれば**足さない**。誰が当たっているか（担当・状態）を本人に伝え、その名刺はそこで終える。

## 4. 足す
```sql
insert into secretary.outreach_targets
  (org_id, name, name_key, url, domain, person, person_title, channel, source, owner, reach, email, phone, status, next_action, created_by)
values ('<org>', '<会社名>', '<社名の鍵>', <URL か null>, <ドメイン か null>, '<名前>', <肩書 か null>,
        '名刺', '<呼び名>の名刺', '<呼び名>', '<メールがあれば メール、無ければ 未確認>', <メール か null>, <電話 か null>,
        '候補', '名刺の宛先に見本を作って送る', '<呼び名>')
returning id;

insert into secretary.outreach_touches (org_id, target_id, kind, by, body)
values ('<org>', <id>, 'メモ', '<呼び名>', '<呼び名>さんが名刺の写真から足しました');
```
- 値の中の `'` は `''` に直す。足したあと `select` で読み返して、入ったことを確かめる。

## 5. そのまま進める
- 足した会社ごとに SKILL.md §3 の 2（調べる）から 6（確認に出す）までを続けて行う。
- 宛先は名刺の人。届け方は名刺のメールアドレスを第一にする（名刺は本人から渡された連絡先なので、公式サイトに載っていなくてよい）。メールが無ければ公式サイトの窓口を調べる。
- 出会った場所が会話に無ければ聞かずに進め、手紙は「先日は名刺を交換させていただき、ありがとうございました。」で書き出す。確認に出すときに「出会った場所を入れるなら教えてください」と1行添える。
