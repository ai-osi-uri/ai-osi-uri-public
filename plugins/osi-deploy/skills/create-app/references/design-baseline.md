# 業務アプリの共通デザイン資料

調査日: 2027-01-01
次回点検: 2027-02-01

新規や大幅な変更時は、対象業務・端末に合うものだけ採用。既存サービスの操作の一貫性と利用者の言葉を尊重する。日付を過ぎたら新しさを保証せず、影響する箇所だけ一次情報で補う。各アプリで同じ月次調査を繰り返さない。

| 対象 | 判断材料と出典 | 確かめること |
|---|---|---|
| 共通の枠 | [Linearの画面刷新](https://linear.app/now/behind-the-latest-design-refresh)（2026年3月）。現在地と操作を揃え、周辺のナビは控えめにする | 会社・対象・現在地・次の操作を見失わない。薄い文字だけに頼らない |
| 表で扱う業務 | [Shopify Polaris 2.1候補版](https://community.shopify.dev/t/polaris-2-1-release-candidate/40616)（2026年12月14日、試験提供）と[Carbon](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines)。検索条件の保存、その場での軽い編集、選択時の一括操作 | 比較に必要な列が揃う。対象件数・適用範囲と元に戻せるかが分かる。重要操作は別に確認 |
| AIが並行作業 | [Linearの作業画面](https://linear.app/changelog/2026-12-17-orbit-launches)（2026年12月17日）。判断が必要な作業と進捗を分ける | 結果・根拠・再開方法が分かる。同じ承認を繰り返さない |
| 入力と移動 | [Web Interface Guidelines](https://vercel.com/design/guidelines)・[Appleの操作性指針](https://developer.apple.com/design/human-interface-guidelines/accessibility)・[文字設定](https://developer.apple.com/design/human-interface-guidelines/typography) | PCでキーボードだけで完了し、フォーカスが隠れない。スマホは文字を大きくしても読めて押せる。動きの軽減設定を反映 |

導入するライブラリや外観は固定しない。共通資料を改訂する場合は、確認した公式ページ、公開日または確認日、適用条件、継続・変更・見送りの理由、次回点検日を残す。既存アプリへ自動適用しない。

## 受入確認の差分（2027年1月）

- Web は [WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum) を参照。固定ヘッダー・フッターと実演ガイドがキーボードの選択位置を隠さないこと。編集前後で同じ一覧の絞り込みから結果確認までを実演し、操作数・失敗・戻る回数を記録する。未実施は未測定。簡易編集は取り消せる低影響の項目に限る。
- AIが実行する画面では [Linear](https://linear.app/releases/2026) の進捗とレビューを参考に、作業中・本人の判断待ち・完了を区別。判断待ちには決めること、対象、影響を先に出す。中断時は同じ仕事の状態を照合し、承認済みの内容を再質問せず、実行済みの操作を繰り返さない。
- [iOS](https://developer.apple.com/videos/play/tech-talks/111433/) では Dynamic Type、[Android](https://developer.android.com/about/versions/14/features) ではシステムの文字サイズを200%にして主要操作を確認する。画面回転、バックグラウンドからの復帰、プロセス再生成後に対象・絞り込み・安全な入力が戻ること。会社や権限の変更を再確認し、送信・決済は復元時に実行しない。
- ガイドは見本データでのみ操作練習させ、操作前から存在した結果で進めない。実演中の外部送信・課金は無効にする。
