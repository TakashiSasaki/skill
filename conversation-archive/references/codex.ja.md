# Codex の会話を1件ずつ保管・復元する

## 適用範囲

利用者が指定したプロファイルで、完了と受け渡しを確認済みの会話に使う。全ターンが `completed` でも、議論の保留や成果物の不足はあり得る。内容による判断と操作の許可を先に確認する。

- Unix、Python 3.11 以上、信頼できる `codex` コマンド、ローカル App Server を利用できる環境が必要。対象の `CODEX_HOME` とサーバーの応答が一致することを確かめる。既定は `~/.codex`。
- 作業中の会話は `CODEX_THREAD_ID` で保護する。別のエージェントでこの変数がなければ、現在の Codex 会話を確実に特定できる場合だけ全コマンドに `--current-thread "$CURRENT_ID"` を付ける。分からない場合は自動操作を控える。架空の ID で代用しない。
- 実行前に、対象の会話を開いている別の端末、常駐サーバー、他のエージェントでの作業が止まっていることを確認する。同時利用の有無を確認できなければ操作を控える。独立して起動したサーバーの `notLoaded` だけでは、別プロセスの停止を確認できない。再照合と操作は一つのトランザクションにはならない。

## 操作

スキル直下で `ID` に対象の完全な UUID を設定する。共通の監査手順に従い、操作前後の記録を非公開で残す。

~~~bash
python3 -I -B scripts/codex_rpc.py "$ID"
~~~

`status=checked`、対象、`archived`、ターン数を確認し、今回点検した結果の `fingerprint` を `FP` に控える。既定で変更はしない。指紋の自動取り直しや連続実行を避ける。未保管で保管依頼がある場合に限り次を1回実行する。

~~~bash
python3 -I -B scripts/codex_rpc.py "$ID" --apply archive --expect "$FP"
~~~

復元の依頼を受けたら、まず確認のみで同じ ID が保管済みと確認し、**復元直前の指紋**を `RESTORE_FP` に控える。

~~~bash
python3 -I -B scripts/codex_rpc.py "$ID" --apply restore --expect "$RESTORE_FP"
~~~

変更の成功は終了値 0、`status=verified`、同一 ID、期待する `archived` と共通監査の一致で確認する。終了値 2 は変更要求前の拒否、3 は送信した可能性があるが結果未確認。タイムアウトや出力なしを含め、失敗時は再送も自動復元もしない。読み取りで元の ID、履歴、他の会話の状態を調べ、差異と未確認点を報告する。

## スクリプトが確認すること

`codex app-server --listen stdio://` で独立したローカルサーバーを起動し、 [App Server API](https://learn.chatgpt.com/docs/app-server) を使う。対象の [書き込みロック](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/rollout/src/writer_lock.rs#L76-L109) ファイルがあれば停止する。古いロックでも手動解除しない。`thread/read` でターンを取得して、固定、親子・関連付け、分岐元、稼働中、未完了ターン、最終回答の欠落、キュー、未完の目標を確認する。状態・履歴・キュー・目標の SQLite は読み取り専用。ローカルの `state_5.sqlite`、`thread_history_1.sqlite`、`queue_1.sqlite`、`goals_1.sqlite` とページ分割形式の履歴を想定する。

指紋はプロファイル、サーバー版、ID、保管状態、時刻、履歴ファイルとターンの内容に依存する。実行時に再照合し、一致した場合だけ `thread/archive` または `thread/unarchive` を1回送る。応答後に再読し、保管状態が変わり内容が維持されたことを確認する。スキーマ違い、全ターンの取得不可、過大な応答などでは処理を止める。SQLite の書き換えやファイルの手動移動は行わない。

## 親や子を含む会話

スクリプトでは扱わない。手作業で検討する場合は、`thread_spawn_edges` を双方向にたどり、孫以下も含む ID、元の保管状態、固定、実行状況、成果の受領を記録する。`threads.attached_thread_parent_id` の関連も別に調べる。どれかが不明、対象外、継続中なら親からまとめて操作しない。

[保管](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/thread-store/src/local/archive_thread.rs#L51-L64)と[復元](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/thread-store/src/local/unarchive_thread.rs#L70-L83)は子孫にも及び、一部だけ成功することがある。親を復元すると以前から保管済みの子も戻り得る。範囲が明示的に許可され、個別に元に戻せると確認した場合だけ、公式画面または対応版の API で行う。操作後は全 ID を再読し、元の記録と突き合わせる。復元は必要な件だけを対象とし、親を戻しただけで全件が元どおりとみなさない。

## オフラインテスト

`python3 -I -B scripts/test_codex_rpc.py` は一時 DB と模擬応答だけを使用する。実サーバーへの接続性や特定の配布版での動作は別途確認する。
