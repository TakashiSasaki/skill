# Codex で使うスキル集　OpenAI開発

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　7件

プラグイン `openai-developers` のバージョン `1.3.16` で登録されていたスキルです。配布元のライセンス欄は「Proprietary」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

公開用の配布許諾を確認できなかったものは、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

共通のスクリプトや資料を含め、スキルから参照できるように元の相対位置を保っています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [agents](#owner) | Agents APIやSDKを使ったエージェントアプリを開発する | 本人用・暗号化 |
| [devday-guide](#owner) | OpenAI DevDayの参加、会場、日程を案内する | 本人用・暗号化 |
| [openai-api-migration](#owner) | 既存の実装を新しいOpenAI APIやモデルに移行する | 本人用・暗号化 |
| [openai-api-troubleshooting](#owner) | OpenAI APIのエラー原因を特定して対処を案内する | 本人用・暗号化 |
| [openai-computer-use](#owner) | 画面やブラウザを操作するOpenAI APIアプリを開発・検証する | 本人用・暗号化 |
| [openai-platform-api-key](#owner) | OpenAI APIを使うアプリの認証情報の設定を支援する | 本人用・暗号化 |
| [setup](#owner) | OpenAI開発環境の初期設定やAPI接続の準備を案内する | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-openai-developers && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-openai-developers
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
