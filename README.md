# Antigravity CLI (agy) で使うスキル集　システム内蔵

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　21件

Antigravity CLI (`agy`) に最初から内蔵されている全21件のビルトインスキル（通常セッションに自動登録される6件およびスラッシュコマンド・内部機能向け15件）を収録しました。

公開用の配布許諾を確認できなかったため、所有者が手元で確認できるよう暗号化しています。導入済みのシステムディレクトリをこのコピーで上書きする必要はありません。復号後も配布元の利用条件を守ってください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [agy-customizations](#owner) | Antigravityのスキル・ルール・プラグイン・フック・MCP設定の仕組みと作成方法を案内する | 本人用・暗号化 |
| [antigravity-guide](#owner) | Antigravityの機能、モデル、プラン、課金、利用枠、最新ドキュメントを案内する | 本人用・暗号化 |
| [automation](#owner) | 定期実行やスケジュール自動化の設計・作成・検証・トラブルシュートを対話的に案内する | 本人用・暗号化 |
| [conversations](#owner) | ローカルAntigravity会話の作成・一覧・改名・ピン留め・アーカイブ・削除をAPI経由で管理する | 本人用・暗号化 |
| [document_deliverables](#owner) | 文書成果物の構成・整形・検証手順を提供する | 本人用・暗号化 |
| [generative_ui](#owner) | 図解やデータ可視化などのインタラクティブHTMLウィジェットをチャットや成果物として生成する | 本人用・暗号化 |
| [mcp-app-development](#owner) | MCP App（インタラクティブUI付きMCPツール）の設計・開発手順を案内する | 本人用・暗号化 |
| [memory](#owner) | チャットをまたぐエージェント記憶の確認・更新・削除を行う | 本人用・暗号化 |
| [migrate-agent-settings](#owner) | 他エージェント（Claude Code・Codex・Cursor・Gemini CLI）の設定をAntigravityプラグインへ移行する | 本人用・暗号化 |
| [migrate-workflows](#owner) | 旧形式のワークフロー定義を現行のSKILL.md形式へ移行し旧ファイルを保管する | 本人用・暗号化 |
| [swarm](#owner) | ネイティブSwarmによる複数エージェント協調実行の基本手順を提供する | 本人用・暗号化 |
| [swarm](#owner) | ネイティブSwarmの役割分担・合意形成・進行調整の手順を提供する | 本人用・暗号化 |
| [swarm](#owner) | ネイティブSwarmのタスク粒度とワーカー構成の見積もり基準を提供する | 本人用・暗号化 |
| [permissioned-github](#owner) | 権限制約のある環境でGitHub操作を行い、必要に応じてユーザー承認を依頼する | 本人用・暗号化 |
| [plugin](#owner) | Antigravityプラグインの導入・有効化・無効化・新規作成を管理する | 本人用・暗号化 |
| [run-workflow](#owner) | run_workflowツールで複数エージェントやツール呼び出しを束ねるPythonワークフローを記述・実行する | 本人用・暗号化 |
| [swarm_monitor](#owner) | Swarmの停滞を定期監視し、対応可能なメンバーへ再開を促す | 本人用・暗号化 |
| [swarm_narrator](#owner) | Swarmの進行状況や成果をユーザー向けに分かりやすく要約・報告する | 本人用・暗号化 |
| [swarm_pane](#owner) | Swarm UIのOverviewペインに目標・作業グループ・進捗タイムラインを表示する | 本人用・暗号化 |
| [theme](#owner) | Antigravityのテーマ・表示設定をカスタマイズする | 本人用・暗号化 |
| [ui-plugin-navigation](#owner) | タスクに関連するUIプラグインパネルを発見し、サイドペインを開く導線を提示する | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-agy-system && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-agy-system
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
