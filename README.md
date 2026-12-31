# Codex で使うスキル集　ペット

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　3件

プラグイン `work-pets` のバージョン `0.1.10` で登録されていたスキルです。配布元のライセンス欄は「Proprietary」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

公開用の配布許諾を確認できなかったものは、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [create-pet](#owner) | ChatGPT Work用のアニメーション付きペットを作成・検証する | 本人用・暗号化 |
| [pets](#owner) | ペットの一覧、選択、ダウンロード、削除を管理する | 本人用・暗号化 |
| [update-pet](#owner) | 既存のカスタムペットを確認・修正・更新する | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-work-pets && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-work-pets
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
