# Antigravity CLI (agy) で使うスキル集　ローカル

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　32件

ユーザーの操作や運用を通じて個人用スキルディレクトリに作成したローカルスキルです。元の環境のパス、ホスト名、ポート番号、運用構成などを含む21件は本人用に暗号化しました。ほかの11件は各フォルダの `SKILL.md` から読めます。

なお `google-drive-catalog-ops` などの複数エージェント共有正本アセットは [shared](https://github.com/TakashiSasaki/skill/tree/shared) ブランチでも管理しています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [agent-zero-ops](agent-zero-ops) | ホスト上のAgent Zeroコンテナ、MCPブリッジ、モデル切替や内部MCPサーバーを運用する | 本人用・暗号化 |
| [agy-mcp-ops](agy-mcp-ops) | agy-mcpサーバーのビルド、SemVerメタデータ付与、テスト、systemdおよびCodex配備を行う | 本人用・暗号化 |
| [agy-mcp-project-job-provenance](agy-mcp-project-job-provenance) | agy-mcp経由で委任したジョブの出所、ローカル会話の紐付け、実効モデルや同期状態を検証する | ファイル |
| [antigravity-quota](antigravity-quota) | Antigravityのモデル別利用枠、残量、リセット時刻をローカルRPCから確認する | 本人用・暗号化 |
| [author-correction-protocol](author-correction-protocol) | 積み重ねたPRブランチ上で作成者修正、テスト隔離、パッケージ検証や回帰照合を行う | ファイル |
| [cautious-linux-apt-maintenance](cautious-linux-apt-maintenance) | LinuxのAPT更新を事前シミュレーションし、稼働サービスや設定を守りながら保守する | ファイル |
| [codex-ops](codex-ops) | Codexのsystemdユーザーサービス、MCPバイナリ更新、リモート制御を運用・診断する | 本人用・暗号化 |
| [cross-agent-knowledge-sharing](cross-agent-knowledge-sharing) | Antigravityで得た運用手順やスキルをHermes AgentやCodexへ翻訳・展開する | 本人用・暗号化 |
| [git-release-gate-isolation-diagnosis](git-release-gate-isolation-diagnosis) | 共有ベア・マルチworktree環境でのタグ可視性に起因するリリースゲート失敗を診断する | ファイル |
| [github-repo-audit-and-retirement](github-repo-audit-and-retirement) | GitHubリポジトリのブランチ・タグ・PRを監査し、コミット到達性を確認して安全に廃止する | 本人用・暗号化 |
| [google-colab](google-colab) | Google Colab MCPサーバーの認証、CCU残高監視、一時実行環境を運用する | 本人用・暗号化 |
| [google-drive](google-drive) | Google Driveの認証、API照会、rclone FUSEマウントやsystemd常駐を運用する | 本人用・暗号化 |
| [google-drive-catalog-ops](google-drive-catalog-ops) | 非公開Google Drive台帳の3段抽出、決定論分類、定期更新と監査を運用する | ファイル |
| [hermes-agent-ops](hermes-agent-ops) | Hermes Agent Gatewayのsystemdサービス管理と会話DBの読み取り専用調査を行う | 本人用・暗号化 |
| [host-security-audit](host-security-audit) | Linuxホストのアクセスログ・SSH・Fail2ban・Dockerログを監査し防御設定を強化する | 本人用・暗号化 |
| [host-storage-hygiene](host-storage-hygiene) | ディスク使用量を診断し、一時領域やキャッシュを安全に整理して容量を回復する | 本人用・暗号化 |
| [intelligent-code-search](intelligent-code-search) | ast-grep・grep-ast・ctags・repomixを用いて構文木ベースでコードベースを探索する | ファイル |
| [mnemosyne-extraction-feasibility-probe](mnemosyne-extraction-feasibility-probe) | 使い捨てSQLite DBと最小限のAPI呼び出しでMnemosyneのLLM抽出互換性を事前検証する | ファイル |
| [mnemosyne-mcp](mnemosyne-mcp) | Mnemosyne MCP記憶サーバーへの接続、永続記憶の読み書き、共有・正本ストア運用を行う | 本人用・暗号化 |
| [multi-agent-catalog-management](multi-agent-catalog-management) | 複数エージェントのスキルカタログを集約・分類し、GitHub ActionsとPWAで配信する | 本人用・暗号化 |
| [multi-worktree-branch-cleanup](multi-worktree-branch-cleanup) | マルチworktreeリポジトリのマージ済みブランチや残存worktreeを監査・整理する | 本人用・暗号化 |
| [openwrt-router-inventory-over-tailnet](openwrt-router-inventory-over-tailnet) | Tailscale経由でOpenWrtルーターの構成・経路・ファイアウォールを読み取り専用で棚卸しする | 本人用・暗号化 |
| [pr-review](pr-review) | PRの差分・設計・セキュリティ・互換性・テストを精査し、マージ阻止級の重大問題のみ報告する | ファイル |
| [python-uv-arm64-runtime-and-tests](python-uv-arm64-runtime-and-tests) | ARM64 Linux環境でuv仮想環境、wheel導入、pytest検証、サービスランタイム隔離を管理する | 本人用・暗号化 |
| [remote-mcp-ops](remote-mcp-ops) | Caddy背後でStreamable HTTP MCPサーバーを公開し、IP制限や認証・ログ運用を行う | 本人用・暗号化 |
| [safe-mnemosyne-sqlite-and-api-e2e](safe-mnemosyne-sqlite-and-api-e2e) | 隔離DBと合成フィクスチャを用いてMnemosyne SQLiteとプロキシのE2Eテストを安全に行う | ファイル |
| [skill-auditor](skill-auditor) | 蓄積したエージェントスキルの重複・命名規約・構造を監査し整理する | ファイル |
| [stacked-pr-landing-ops](stacked-pr-landing-ops) | 線形に依存する複数PRスタックのリハーサル、ベース変更、CI再確認と統合を行う | ファイル |
| [telegram-send-message](telegram-send-message) | 利用者が指定した文面を設定済みのTelegramボットから安全に送信する | 本人用・暗号化 |
| [templates-architecture-guide](templates-architecture-guide) | TakashiSasaki/templatesマルチworktree構成のPolicy権限・スキル階層・ADRを参照する | 本人用・暗号化 |
| [tufa15-llamacpp](tufa15-llamacpp) | Tailscaleピアtufa15上のllama.cppサーバーへ接続・ベンチマーク・障害調査を行う | 本人用・暗号化 |
| [tunnel-client-ops](tunnel-client-ops) | OpenAI Secure MCP Tunnelのsystemd常駐管理、疎通確認、二重起動の解消を行う | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。
例として `agy-mcp-ops` を取り出します。対象に合わせてディレクトリ名を変更してください。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-agy-custom && age -d -i "$AGE_IDENTITY" agy-mcp-ops/skill.tar.gz.age | tar -xzf - -C ../restored-agy-custom
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。

## 出所と利用条件

このブランチの登録元は Antigravity CLI (`agy`) の個人用スキルディレクトリです。各スキルに付属する著作権表示と利用条件を維持しています。
