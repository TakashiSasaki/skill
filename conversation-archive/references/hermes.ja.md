# Hermes の会話を1件だけ操作する

対象の保存元と完全な **セッションID** を照合する。Telegram などのチャットID・トピックID、Gateway のルーティングキー、セッションのタイトルと区別する。表示上の一つの会話が圧縮で複数のセッションに分かれていることがある。[公式のセッション管理](https://hermesagent.com/docs/user-guide/sessions)では保管は圧縮系列を単位として扱う。固定、稼働中、未処理の依頼、親子の関係、引き継ぎ、元から非表示の履歴を確認する。Telegram 側の投稿・トピックは操作しない。

## ローカル Gateway を使う

[独立照合](verification.ja.md)と併用する。スキル直下から Python 3.11 以上で実行する。信頼できる Hermes の実行環境と、稼働済みの同じプロファイルの Gateway が必要。既定は `~/.hermes`。別のプロファイルでは、対象に合う `HERMES_HOME` を全コマンドで使う。ID は事前確認した完全な値を使う。

~~~bash
python3 -I -B scripts/hermes_gateway.py "$ID"
~~~

確認では保存先を読み取り専用で開く。補助スクリプトは、終了済みで親も子もない単独の通常会話に対応する。実行中の依頼、引き継ぎ、非表示、固定、特殊な会話や未知のスキーマを検出したら拒否する。表示された ID、状態、件数、内容の指紋を確認し、今回の `fingerprint` を `FP` に控える。利用者が保管を依頼していて対象が今も一致する場合だけ、次を実行する。

~~~bash
python3 -I -B scripts/hermes_gateway.py "$ID" --apply archive --expect "$FP"
~~~

復元の許可を得ている場合は、保管済みの同一 ID を再確認し、**新たに取得した**指紋を使う。

~~~bash
python3 -I -B scripts/hermes_gateway.py "$ID" --apply restore --expect "$RESTORE_FP"
~~~

実行時はインストール済みの `hermes --print-runtime-command` から Hermes の Python 環境を取得し、同梱の Gateway クライアントを使う。ローカルで起動済みの所有者を検出して接続し、`session.mutate` に `operation=sidebar`、`payload.archived` と対象の版・世代を渡す。これは導入版に依存する手段。確認成功は `checked`、変更成功は `verified`、元から目的の状態なら `unchanged`。実行後は `changed`、`archived`、件数、本文の指紋を再照合する。非ゼロ終了、通信断、利用できないコマンド、版違いなどは、原本を再確認するまで再送しない。

## 他の利用可能な経路

- **管理画面と API**　認証済みの対応する [Gateway API 実装](https://github.com/NousResearch/hermes-agent/blob/d8778557d325ba4ad5c7da02ec9717c7e7b72e66/gateway/platforms/api_server.py#L2554-L2603) では、`GET /api/sessions/{id}` で対象を確認し、同じパスへの `PATCH` に保管なら `{"archived":true}`、復元なら `{"archived":false}` だけを送る。同じ ID を再取得する。プロファイルと経路の一致、必要な権限、連動範囲、同時操作の有無を確認する。既存の認証済み接続を使い、秘密を本文やコマンド履歴に残さない。公開用 URL を推測しない。
- **Hermes 自身に依頼**　[依頼用の別会話](delegation.ja.md)で完全なセッションIDを伝える。確認した版の `hermes sessions archive --help` に単独の `--session-id` はなかった。CLI の `--chat-id` はチャットで絞る一括条件。複数セッションが一致し得る。選択条件に該当する全 ID を `--dry-run` で確認し、完全な ID が対象と一致する1件だけで同時更新のおそれがない場合に限る。対象が開いたままなら、安易に `--include-open` を追加しない。
- **製品の管理ライブラリ**　過去に Hermes 内の `sessions.set_archived` と標準の変更通知を併用し、影響先の ID とメッセージを照合した。内部実装のため、実際の版の圧縮系列処理、通知と権限を確認できなければ使わない。Gateway の拒否を別経路で回避しない。

セッションの復元は、画面上で元の会話を見つけられることまで確認する。アーカイブの自動設定を有効化したり、`prune`、`delete`、ルーティングの変更を実行したりしない。
