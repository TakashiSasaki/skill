# この回に収録した Antigravity CLI (agy) の118件

[全体の目次](README.md)　／　2027-01-02 15:46 UTC　／　[機械処理用の登録名と配置](agy.json)

ユーザーの操作に基づいて作成したローカルスキル、Antigravity CLI (`agy`) に最初から内蔵されているシステムスキル、および導入済みプラグインのスキルを由来別の独立ブランチに分けて収録しています。

## ローカル（32件）

[agy/custom](https://github.com/TakashiSasaki/skill/tree/agy/custom)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [agent-zero-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/agent-zero-ops) | ホスト上のAgent Zeroコンテナ、MCPブリッジ、モデル切替や内部MCPサーバーを運用する | 本人用・暗号化 |
| [agy-mcp-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/agy-mcp-ops) | agy-mcpサーバーのビルド、SemVerメタデータ付与、テスト、systemdおよびCodex配備を行う | 本人用・暗号化 |
| [agy-mcp-project-job-provenance](https://github.com/TakashiSasaki/skill/tree/agy/custom/agy-mcp-project-job-provenance) | agy-mcp経由で委任したジョブの出所、ローカル会話の紐付け、実効モデルや同期状態を検証する | ファイル |
| [antigravity-quota](https://github.com/TakashiSasaki/skill/tree/agy/custom/antigravity-quota) | Antigravityのモデル別利用枠、残量、リセット時刻をローカルRPCから確認する | 本人用・暗号化 |
| [author-correction-protocol](https://github.com/TakashiSasaki/skill/tree/agy/custom/author-correction-protocol) | 積み重ねたPRブランチ上で作成者修正、テスト隔離、パッケージ検証や回帰照合を行う | ファイル |
| [cautious-linux-apt-maintenance](https://github.com/TakashiSasaki/skill/tree/agy/custom/cautious-linux-apt-maintenance) | LinuxのAPT更新を事前シミュレーションし、稼働サービスや設定を守りながら保守する | ファイル |
| [codex-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/codex-ops) | Codexのsystemdユーザーサービス、MCPバイナリ更新、リモート制御を運用・診断する | 本人用・暗号化 |
| [cross-agent-knowledge-sharing](https://github.com/TakashiSasaki/skill/tree/agy/custom/cross-agent-knowledge-sharing) | Antigravityで得た運用手順やスキルをHermes AgentやCodexへ翻訳・展開する | 本人用・暗号化 |
| [git-release-gate-isolation-diagnosis](https://github.com/TakashiSasaki/skill/tree/agy/custom/git-release-gate-isolation-diagnosis) | 共有ベア・マルチworktree環境でのタグ可視性に起因するリリースゲート失敗を診断する | ファイル |
| [github-repo-audit-and-retirement](https://github.com/TakashiSasaki/skill/tree/agy/custom/github-repo-audit-and-retirement) | GitHubリポジトリのブランチ・タグ・PRを監査し、コミット到達性を確認して安全に廃止する | 本人用・暗号化 |
| [google-colab](https://github.com/TakashiSasaki/skill/tree/agy/custom/google-colab) | Google Colab MCPサーバーの認証、CCU残高監視、一時実行環境を運用する | 本人用・暗号化 |
| [google-drive](https://github.com/TakashiSasaki/skill/tree/agy/custom/google-drive) | Google Driveの認証、API照会、rclone FUSEマウントやsystemd常駐を運用する | 本人用・暗号化 |
| [google-drive-catalog-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/google-drive-catalog-ops) | 非公開Google Drive台帳の3段抽出、決定論分類、定期更新と監査を運用する | ファイル |
| [hermes-agent-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/hermes-agent-ops) | Hermes Agent Gatewayのsystemdサービス管理と会話DBの読み取り専用調査を行う | 本人用・暗号化 |
| [host-security-audit](https://github.com/TakashiSasaki/skill/tree/agy/custom/host-security-audit) | Linuxホストのアクセスログ・SSH・Fail2ban・Dockerログを監査し防御設定を強化する | 本人用・暗号化 |
| [host-storage-hygiene](https://github.com/TakashiSasaki/skill/tree/agy/custom/host-storage-hygiene) | ディスク使用量を診断し、一時領域やキャッシュを安全に整理して容量を回復する | 本人用・暗号化 |
| [intelligent-code-search](https://github.com/TakashiSasaki/skill/tree/agy/custom/intelligent-code-search) | ast-grep・grep-ast・ctags・repomixを用いて構文木ベースでコードベースを探索する | ファイル |
| [mnemosyne-extraction-feasibility-probe](https://github.com/TakashiSasaki/skill/tree/agy/custom/mnemosyne-extraction-feasibility-probe) | 使い捨てSQLite DBと最小限のAPI呼び出しでMnemosyneのLLM抽出互換性を事前検証する | ファイル |
| [mnemosyne-mcp](https://github.com/TakashiSasaki/skill/tree/agy/custom/mnemosyne-mcp) | Mnemosyne MCP記憶サーバーへの接続、永続記憶の読み書き、共有・正本ストア運用を行う | 本人用・暗号化 |
| [multi-agent-catalog-management](https://github.com/TakashiSasaki/skill/tree/agy/custom/multi-agent-catalog-management) | 複数エージェントのスキルカタログを集約・分類し、GitHub ActionsとPWAで配信する | 本人用・暗号化 |
| [multi-worktree-branch-cleanup](https://github.com/TakashiSasaki/skill/tree/agy/custom/multi-worktree-branch-cleanup) | マルチworktreeリポジトリのマージ済みブランチや残存worktreeを監査・整理する | 本人用・暗号化 |
| [openwrt-router-inventory-over-tailnet](https://github.com/TakashiSasaki/skill/tree/agy/custom/openwrt-router-inventory-over-tailnet) | Tailscale経由でOpenWrtルーターの構成・経路・ファイアウォールを読み取り専用で棚卸しする | 本人用・暗号化 |
| [pr-review](https://github.com/TakashiSasaki/skill/tree/agy/custom/pr-review) | PRの差分・設計・セキュリティ・互換性・テストを精査し、マージ阻止級の重大問題のみ報告する | ファイル |
| [python-uv-arm64-runtime-and-tests](https://github.com/TakashiSasaki/skill/tree/agy/custom/python-uv-arm64-runtime-and-tests) | ARM64 Linux環境でuv仮想環境、wheel導入、pytest検証、サービスランタイム隔離を管理する | 本人用・暗号化 |
| [remote-mcp-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/remote-mcp-ops) | Caddy背後でStreamable HTTP MCPサーバーを公開し、IP制限や認証・ログ運用を行う | 本人用・暗号化 |
| [safe-mnemosyne-sqlite-and-api-e2e](https://github.com/TakashiSasaki/skill/tree/agy/custom/safe-mnemosyne-sqlite-and-api-e2e) | 隔離DBと合成フィクスチャを用いてMnemosyne SQLiteとプロキシのE2Eテストを安全に行う | ファイル |
| [skill-auditor](https://github.com/TakashiSasaki/skill/tree/agy/custom/skill-auditor) | 蓄積したエージェントスキルの重複・命名規約・構造を監査し整理する | ファイル |
| [stacked-pr-landing-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/stacked-pr-landing-ops) | 線形に依存する複数PRスタックのリハーサル、ベース変更、CI再確認と統合を行う | ファイル |
| [telegram-send-message](https://github.com/TakashiSasaki/skill/tree/agy/custom/telegram-send-message) | 利用者が指定した文面を設定済みのTelegramボットから安全に送信する | 本人用・暗号化 |
| [templates-architecture-guide](https://github.com/TakashiSasaki/skill/tree/agy/custom/templates-architecture-guide) | TakashiSasaki/templatesマルチworktree構成のPolicy権限・スキル階層・ADRを参照する | 本人用・暗号化 |
| [tufa15-llamacpp](https://github.com/TakashiSasaki/skill/tree/agy/custom/tufa15-llamacpp) | Tailscaleピアtufa15上のllama.cppサーバーへ接続・ベンチマーク・障害調査を行う | 本人用・暗号化 |
| [tunnel-client-ops](https://github.com/TakashiSasaki/skill/tree/agy/custom/tunnel-client-ops) | OpenAI Secure MCP Tunnelのsystemd常駐管理、疎通確認、二重起動の解消を行う | 本人用・暗号化 |

## システム内蔵（21件）

[agy/system](https://github.com/TakashiSasaki/skill/tree/agy/system)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [agy-customizations](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Antigravityのスキル・ルール・プラグイン・フック・MCP設定の仕組みと作成方法を案内する | 本人用・暗号化 |
| [antigravity-guide](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Antigravityの機能、モデル、プラン、課金、利用枠、最新ドキュメントを案内する | 本人用・暗号化 |
| [automation](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 定期実行やスケジュール自動化の設計・作成・検証・トラブルシュートを対話的に案内する | 本人用・暗号化 |
| [conversations](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | ローカルAntigravity会話の作成・一覧・改名・ピン留め・アーカイブ・削除をAPI経由で管理する | 本人用・暗号化 |
| [document_deliverables](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 文書成果物の構成・整形・検証手順を提供する | 本人用・暗号化 |
| [generative_ui](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 図解やデータ可視化などのインタラクティブHTMLウィジェットをチャットや成果物として生成する | 本人用・暗号化 |
| [mcp-app-development](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | MCP App（インタラクティブUI付きMCPツール）の設計・開発手順を案内する | 本人用・暗号化 |
| [memory](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | チャットをまたぐエージェント記憶の確認・更新・削除を行う | 本人用・暗号化 |
| [migrate-agent-settings](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 他エージェント（Claude Code・Codex・Cursor・Gemini CLI）の設定をAntigravityプラグインへ移行する | 本人用・暗号化 |
| [migrate-workflows](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 旧形式のワークフロー定義を現行のSKILL.md形式へ移行し旧ファイルを保管する | 本人用・暗号化 |
| [swarm](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | ネイティブSwarmによる複数エージェント協調実行の基本手順を提供する | 本人用・暗号化 |
| [swarm](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | ネイティブSwarmの役割分担・合意形成・進行調整の手順を提供する | 本人用・暗号化 |
| [swarm](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | ネイティブSwarmのタスク粒度とワーカー構成の見積もり基準を提供する | 本人用・暗号化 |
| [permissioned-github](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | 権限制約のある環境でGitHub操作を行い、必要に応じてユーザー承認を依頼する | 本人用・暗号化 |
| [plugin](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Antigravityプラグインの導入・有効化・無効化・新規作成を管理する | 本人用・暗号化 |
| [run-workflow](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | run_workflowツールで複数エージェントやツール呼び出しを束ねるPythonワークフローを記述・実行する | 本人用・暗号化 |
| [swarm_monitor](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Swarmの停滞を定期監視し、対応可能なメンバーへ再開を促す | 本人用・暗号化 |
| [swarm_narrator](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Swarmの進行状況や成果をユーザー向けに分かりやすく要約・報告する | 本人用・暗号化 |
| [swarm_pane](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Swarm UIのOverviewペインに目標・作業グループ・進捗タイムラインを表示する | 本人用・暗号化 |
| [theme](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | Antigravityのテーマ・表示設定をカスタマイズする | 本人用・暗号化 |
| [ui-plugin-navigation](https://github.com/TakashiSasaki/skill/tree/agy/system#owner) | タスクに関連するUIプラグインパネルを発見し、サイドペインを開く導線を提示する | 本人用・暗号化 |

## CAD・シミュレーション（8件）

[agy/plugins/cad](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [cad-ecad](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 商用デスクトップPCBレイアウト、回路図、ECAD-MCAD協調設計、DRC/DFM・製造出力を扱う | 本人用・暗号化 |
| [cad-mcad](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 商用デスクトップ・クラウド3D CADでパラメトリック部品・アセンブリ・図面・CAM/FEAを扱う | 本人用・暗号化 |
| [cad-simulation](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 企業向けCAE（FEA・CFD・熱・電磁界・Sパラメータ・データセンターBIM）解析を行う | 本人用・暗号化 |
| [gemcad-cots](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 市販部品の3Dモデル、KiCadフットプリント、規格ねじやデータシートを調達・検索する | 本人用・暗号化 |
| [gemcad-integrations](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 外部CAD・PLM・BOM・部品商社APIコネクタの設定とローカルキーチェーン管理を行う | 本人用・暗号化 |
| [gemcad-opensource](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | Build123d・FreeCAD・KiCad・CalculiX・Ngspice・MuJoCo・Blender等のオープンソースCAD/解析を行う | 本人用・暗号化 |
| [gemcad-plm](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | 企業PLMから読み取り専用で部品検索・BOM・使用先・ECO・STEP/PDF取得を行う | 本人用・暗号化 |
| [gemcad-spice-power](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad#owner) | Ngspiceシミュレーション、電源段サイジング、回路図SPICE変換、KiCad電気レビューを行う | 本人用・暗号化 |

## Googleドキュメント（1件）

[agy/plugins/gdocs](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdocs)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [gdocs](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdocs#owner) | Googleドキュメントの閲覧・作成・編集・書式設定・コメント・Markdown連携・エクスポートを行う | 本人用・暗号化 |

## Googleドライブ（1件）

[agy/plugins/gdrive](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdrive)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [gdrive](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdrive#owner) | Googleドライブのファイル・フォルダの検索、閲覧、送受信、整理、権限管理を行う | 本人用・暗号化 |

## ゲノミクス（18件）

[agy/plugins/genomics](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [alphagenome-atlas-website-links](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/alphagenome_atlas_website_links) | AlphaGenome Atlasウェブサイトの変異・遺伝子座ディープリンクと予測比較表を生成する | ファイル |
| [alphagenome-model](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/alphagenome_model) | AlphaGenome Python SDKでDNA配列予測、変異スコア、ISM、トラック描画を実行する | ファイル |
| [alphagenome-variant-impact-score](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/alphagenome_variant_impact_score) | AlphaGenome Atlas APIで変異影響スコア（AVI）の注釈・スキャン・GENCODE座標抽出を行う | ファイル |
| [clinvar-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/clinvar_database) | ClinVarからヒト遺伝子変異の臨床的意義・病原性分類・根拠を取得する | ファイル |
| [credentials](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/credentials) | APIキーや認証情報の安全な確認と、不足時の安全な登録案内を行う | ファイル |
| [dbsnp-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/dbsnp_database) | NCBI dbSNPでrsID・VCF座標・HGVS表記の相互変換と変異アノテーションを行う | ファイル |
| [embl-ebi-ols](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/embl_ebi_ols) | EMBL-EBI OLSで250以上の生命科学オントロジーの用語・定義・階層を検索する | ファイル |
| [encode-ccres-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/encode_ccres_database) | ENCODE cCREsレジストリとENCODE Portal APIでシス制御領域や実験データを照会する | ファイル |
| [ensembl-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/ensembl_database) | Ensemblで遺伝子・転写産物・タンパク質ID変換、配列取得、VEP変異影響予測を行う | ファイル |
| [gnomad-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/gnomad_database) | gnomADで変異のアレル頻度や遺伝子制約指標（pLI・LOEUF）を照会する | ファイル |
| [gtex-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/gtex_database) | GTExプロジェクトの54組織にわたるRNA発現量とeQTL情報を取得する | ファイル |
| [jaspar-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/jaspar_database) | JASPARデータベースから転写因子結合プロファイル（PFM/PWM）とメタデータを取得する | ファイル |
| [opentargets-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/opentargets_database) | Open Targets Platformで創薬標的と疾患の関連・安全性・既知薬情報を照会する | ファイル |
| [quickgo-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/quickgo_database) | QuickGOとECO APIで遺伝子とGene Ontology用語・階層・根拠コードを照会する | ファイル |
| [ucsc-conservation-and-tfbs](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/ucsc_conservation_and_tfbs) | UCSC Genome Browserから進化的保存スコアと転写因子結合部位を取得する | ファイル |
| [unibind-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/unibind_database) | UniBindデータベースから実験検証済みの転写因子結合部位データセットを取得する | ファイル |
| [uv](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/uv) | uv Pythonパッケージマネージャの導入状態を確認し、未導入時にインストールする | ファイル |
| [workflow-skill-creator](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics/skills/workflow_skill_creator) | 完了したワークフローや対話手順を再利用可能なエージェントスキルへ蒸留・パッケージ化する | ファイル |

## GitHub（1件）

[agy/plugins/github](https://github.com/TakashiSasaki/skill/tree/agy/plugins/github)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [github](https://github.com/TakashiSasaki/skill/tree/agy/plugins/github#owner) | 公式gh CLIでGitHubのPR・Issue・Actions・リリース・リポジトリ・API操作を行う | 本人用・暗号化 |

## Googleスプレッドシート（1件）

[agy/plugins/gsheets](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gsheets)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [gsheets](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gsheets#owner) | Googleスプレッドシートの読み書き、書式設定、集計、グラフ・ピボットテーブル作成を行う | 本人用・暗号化 |

## ロボティクス概要（2件）

[agy/plugins/robotics-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-overview)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [robotics-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-overview#owner) | AntigravityロボティクスおよびCADプラグイン群の概要と用途別ルーティングを案内する | 本人用・暗号化 |
| [share-example](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-overview#owner) | 実機・シミュレーションのロボティクスデモを整形・サニタイズしGitHub Discussions共有用にまとめる | 本人用・暗号化 |

## ロボティクス計画・制御（13件）

[agy/plugins/robotics-planning-and-control](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [charuco-calibration](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 印刷したChArUcoボードからロボット作業セルのカメラ内外パラメータ・遅延・関節オフセットを較正する | 本人用・暗号化 |
| [fr3-duo-control](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | Franka Research 3 (FR3 Duo) 双腕ロボットの立ち上げ・較正・ホーム復帰・制御を行う | 本人用・暗号化 |
| [i2rt-yam-bringup](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | I2RT YAMロボットアームのSDK導入・CANバス立ち上げ・疎通動作テストを行う | 本人用・暗号化 |
| [i2rt-yam-ik](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | MinkとDAQPを用いてI2RT YAM 6自由度アームの逆運動学を解く | 本人用・暗号化 |
| [iteration](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 実機・MuJoCoロボット操作タスクを段階分割し、動画検証付きで反復デバッグする | 本人用・暗号化 |
| [motion-planning](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 障害物や容器付近での衝突回避6自由度軌道計画とクリアランス診断を行う | 本人用・暗号化 |
| [pick-and-place](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | シミュレーションおよび実機ロボットでの把持・移動・回転・配置タスクを実装・調整する | 本人用・暗号化 |
| [rgb-object-localization](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | RGBカメラのみから操作対象物体の3次元位置と主軸姿勢を推定する | 本人用・暗号化 |
| [robot-repl](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | ライブカメラ確認と安全な退避終了を備えた常駐Python REPLでロボットを対話制御する | 本人用・暗号化 |
| [so101-bringup](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 物理SO-101 6自由度ロボットアームの環境確認・関節較正・カメラ検出・動作テストを行う | 本人用・暗号化 |
| [visual-servoing](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | ハンドアイカメラを用いたIBVSビジュアルサーボで把持位置姿勢を高精度に合わせる | 本人用・暗号化 |
| [workspace-calibration](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 作業面の高さ探索・ハンドアイ検証・固定カメラPnPなどのロボット作業空間較正を管理する | 本人用・暗号化 |
| [xlerobot-bringup](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control#owner) | 双腕XLeRobot（SO-101×2・頭部・移動台車）の検出・較正・安全テストを行う | 本人用・暗号化 |

## 科学プラグイン概要（1件）

[agy/plugins/science-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/science-overview)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [science-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/science-overview/skills/science_overview) | Antigravity for Scienceの主要機能と科学プラグイン群の概要を案内する | ファイル |

## 科学文献（19件）

[agy/plugins/scientific-literature](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [citation-check-viewer](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/citation_check_viewer) | 引用監査・ファクトチェック結果とPDF証拠ハイライトを対話ビューアで表示する | ファイル |
| [citation-checker](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/citation_checker) | 学術文献の参考文献リスト監査と引用主張の原論文照合ファクトチェックを行う | ファイル |
| [clinical-trials-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/clinical_trials_database) | ClinicalTrials.gov APIv2で臨床試験の検索・詳細取得・適格基準確認を行う | ファイル |
| [credentials](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/credentials) | APIキーや認証情報の安全な確認と、不足時の安全な登録案内を行う | ファイル |
| [curated-dataset-viewer](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/curated_dataset_viewer) | 論文から抽出したキュレーションデータセットを証拠引用付きテーブルで表示・出力する | ファイル |
| [dataset-curator](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/dataset_curator) | 学術論文群から測定値や注釈を厳格なJSONスキーマへ構造化抽出する | ファイル |
| [literature-search-arxiv](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/literature_search_arxiv) | arXivの論文・プレプリント検索、メタデータ抽出、PDF/HTML取得を行う | ファイル |
| [literature-search-biorxiv](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/literature_search_biorxiv) | bioRxiv・medRxivの生命科学・医学プレプリントをDOIや期間・カテゴリで検索する | ファイル |
| [literature-search-europepmc](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/literature_search_europepmc) | Europe PMCで学術文献を検索し、オープンアクセス全文XML/PDFや引用情報を取得する | ファイル |
| [literature-search-openalex](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/literature_search_openalex) | OpenAlexで論文・著者・機関・引用数・DOI解決やオープンアクセスPDF取得を行う | ファイル |
| [map-ncbi-taxonomy](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/map_ncbi_taxonomy) | 自由記述の生物種名をNCBI Taxonomy IDと正式学名へ対応付ける | ファイル |
| [map-uberon](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/map_uberon) | 自由記述の解剖学的部位や細胞種をUberon等の標準オントロジー用語へ対応付ける | ファイル |
| [openfda-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/openfda_database) | openFDA APIの全28エンドポイントで医薬品・医療機器・食品等の安全性・規制データを照会する | ファイル |
| [paper-finder](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/paper_finder) | 学術論文のPDF・XML・TeX・図表・補足資料をダウンロード取得する | ファイル |
| [paper-processing](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/paper_processing) | 取得済み論文PDFや補足資料を構造化テキスト・高解像度図・表スキーマ・座標へ分解する | ファイル |
| [predictingthepast](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/predictingthepast) | Aeneas/Ithacaを用いて古代ラテン語・ギリシャ語碑文の復元・帰属・年代推定を行う | ファイル |
| [pubmed-database](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/pubmed_database) | PubMed・PMC BioC APIで医学文献・臨床試験を検索し抄録や全文・関連DB情報を取得する | ファイル |
| [uv](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/uv) | uv Pythonパッケージマネージャの導入状態を確認し、未導入時にインストールする | ファイル |
| [workflow-skill-creator](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature/skills/workflow_skill_creator) | 完了したワークフローや対話手順を再利用可能なエージェントスキルへ蒸留・パッケージ化する | ファイル |
