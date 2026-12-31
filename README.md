# Codex で使うスキル集　ChatGPT Pages

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　5件

プラグイン `pages` のバージョン `0.1.50` で登録されていたスキルです。配布元のライセンス欄は「Proprietary」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

公開用の配布許諾を確認できなかったものは、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [maintain-space](#owner) | 新しい情報をもとに既存のページやスペースを更新する | 本人用・暗号化 |
| [manage-schedules](#owner) | ページに関する定期作業の予定を検討・管理する | 本人用・暗号化 |
| [organize-space](#owner) | ページやスペースの構成を整理する | 本人用・暗号化 |
| [page-comments](#owner) | ページのコメントや既存の議論に対応する | 本人用・暗号化 |
| [write-page](#owner) | ページや保存用のノートを作成・編集する | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-pages && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-pages
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
