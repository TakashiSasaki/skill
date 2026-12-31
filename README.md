# Codex で使うスキル集　ローカル

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　61件

[会話を整理する2つのスキルと使い方](conversation-guide.ja.md)　・　[2ページの早見表](conversation-guide.ja.pdf)

ここでは個人用スキルの登録場所にあったものをローカルと呼びます。作成者が同じかどうかは判断していません。元の環境のパス、運用記録、連絡先などを含む22件はご本人用に暗号化しました。ほかの39件は各フォルダの `SKILL.md` から読めます。

手順を使いたい場合は対象のディレクトリを補助資料ごと取得してください。会話内容に基づく分類は [conversation-triage](conversation-triage/README.md)、保管と復元は [conversation-archive](conversation-archive/README.md) に分かれています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [conversation-triage](conversation-triage) | 会話の内容と成果を調べ、再開する相談と保管候補を分ける | ファイル |
| [conversation-archive](conversation-archive) | 指定した会話を保管・復元し、別のエージェントに頼んだ結果も照合する | ファイル |
| [agy-mcp](agy-mcp) | Antigravityへの作業依頼、会話の引き継ぎ、ログ調査や運用を行う | 本人用・暗号化 |
| [antigravity-quota](antigravity-quota) | Antigravityのモデル別利用枠、短時間の制限、回復時刻を調べる | 本人用・暗号化 |
| [opencode-mcp-bridge](opencode-mcp-bridge) | OpenCodeのHTTP APIをChatGPTから利用するためのMCP連携を整備する | 本人用・暗号化 |
| [opencode-research](opencode-research) | OpenCodeのモデル、料金、利用実績やリモート会話へのアクセスを調べる | 本人用・暗号化 |
| [telegram-send-message](telegram-send-message) | 利用者が指定した文面を設定済みのTelegramボットから送る | 本人用・暗号化 |
| [work-process-retrospective](work-process-retrospective) | 失敗と試行を事実に基づいて振り返り、次回役立つ記録にまとめる | ファイル |
| [cpu-embedding-experiments](cpu-embedding-experiments) | llama.cppを使って多言語や画像を扱う埋め込みモデルをCPUで比較する | 本人用・暗号化 |
| [google-colab](google-colab) | Colabの計算環境と利用単位を管理し、モデルの実験や一時配信を行う | 本人用・暗号化 |
| [kaggle-compute](kaggle-compute) | KaggleのCPU・GPU・TPUを使うノートブックを実行し、問題を調査する | 本人用・暗号化 |
| [cloudflare-quick-tunnel](cloudflare-quick-tunnel) | 一時公開用のCloudflare Quick Tunnelを起動し、接続の問題を調べる | 本人用・暗号化 |
| [crawl4ai-service](crawl4ai-service) | 自前のCrawl4AI MCP、保存先、プロキシやChatGPT連携を保守する | 本人用・暗号化 |
| [mcp-interface-adaptation](mcp-interface-adaptation) | 既存のMCPサービスに中継層を設け、クライアントに合わせて入出力を調整する | 本人用・暗号化 |
| [searxng-mcp](searxng-mcp) | SearXNGの検索キャッシュ、統計や検索エンジンの設定を調べて保守する | 本人用・暗号化 |
| [secure-mcp-tunnel](secure-mcp-tunnel) | ローカルMCPをOpenAI Secure MCP Tunnel経由で接続し、不調を調べる | 本人用・暗号化 |
| [x-scraper-mcp](x-scraper-mcp) | X-Scraperのキャッシュ、SQLite版、接続経路を調査・保守する | 本人用・暗号化 |
| [btrfs-compression-deduplication](btrfs-compression-deduplication) | Btrfsの圧縮・重複排除の効果を計測し、定期処理を管理する | 本人用・暗号化 |
| [fail2ban](fail2ban) | Fail2Banの監視設定や共通の許可リストを点検・管理する | 本人用・暗号化 |
| [filesystem-cleanup](filesystem-cleanup) | ディスク使用量を調べ、作業残骸や不要なキャッシュなどの整理を行う | 本人用・暗号化 |
| [authority-identity-rename](authority-identity-rename) | 独立した管理単位の識別名、ブランチ、関連参照をまとめて変更する | ファイル |
| [bare-worktree-layout](bare-worktree-layout) | 共有ベアリポジトリとブランチ別の作業ディレクトリを設計・配置する | 本人用・暗号化 |
| [fork-upstream-versioning](fork-upstream-versioning) | フォーク元のバージョンを維持しながら独自ビルドを識別できるようにする | 本人用・暗号化 |
| [git-selective-fetch](git-selective-fetch) | Gitの取得対象を指定ブランチに絞り、不要な参照の整理を行う | ファイル |
| [github-workspace-layout-audit](github-workspace-layout-audit) | リポジトリと作業ディレクトリが配置方針どおりか読み取り専用で調べる | 本人用・暗号化 |
| [multi-worktree-cleanup](multi-worktree-cleanup) | 利用していないGit作業ディレクトリやローカルブランチを点検・整理する | ファイル |
| [codex-review-reconciliation](codex-review-reconciliation) | Codexへのレビュー依頼、対象コミット、結果と指摘への対応を照合する | ファイル |
| [github-audit-pr-disposition](github-audit-pr-disposition) | 監査専用のプルリクエストの範囲を整理し、指摘ごとの対応先を決める | ファイル |
| [github-evidence-recovery](github-evidence-recovery) | 取得に失敗したPR・実行記録・成果物・レビューの情報を別の参照経路から確認する | ファイル |
| [github-exact-head-closeout](github-exact-head-closeout) | 修正後のPRの最新コミットでテストとレビューを確認し、完了処理を行う | ファイル |
| [github-gist-publication](github-gist-publication) | 画像入りのGitHub Gistを作成・更新し、公開範囲と表示を確認する | ファイル |
| [independent-exact-range-review](independent-exact-range-review) | 指定したコミット範囲を独立にレビューし、現在のPRとの対応を調べる | ファイル |
| [maintainer-stack-landing](maintainer-stack-landing) | レビュー済みの依存するPR群を順番に統合する | ファイル |
| [pr-head-refresh-requalification](pr-head-refresh-requalification) | ベースの更新が必須のPRに最新の変更を取り込み、再検証する | ファイル |
| [pre-review-local-validation](pre-review-local-validation) | 外部レビューやマージの前に対象変更をローカルで検証する | ファイル |
| [stacked-pr-ci-closure](stacked-pr-ci-closure) | 依存するPRの構造を保ちながら、各PRの提出と最新CIの結果を確認する | ファイル |
| [stacked-pr-evidence-reconciliation](stacked-pr-evidence-reconciliation) | 依存するPRの修正後にテスト、レビュー、議論、記録の整合を調べる | ファイル |
| [ci-bottleneck-investigation](ci-bottleneck-investigation) | GitHub Actionsで時間のかかる処理を実測と比較実験で特定する | ファイル |
| [ci-optimization-qualification](ci-optimization-qualification) | CI共通処理の高速化が依存するPR群でも成立するか確かめる | ファイル |
| [ci-session-efficiency-audit](ci-session-efficiency-audit) | 作業終了後にテスト、CI、レビューやAPIの無駄な待ち時間を調べる | ファイル |
| [local-first-validation-architecture](local-first-validation-architecture) | リモートの重いCIに進む前に手元で問題を検出できるよう検証手順を組み直す | ファイル |
| [policy-pep517-build-closure](policy-pep517-build-closure) | PythonのPEP 517ビルドで使う依存関係を固定し、再現性を検証する | ファイル |
| [runner-native-ci-optimization](runner-native-ci-optimization) | GitHub ActionsのUbuntu環境に備わるツールを活用してCIを短縮する | ファイル |
| [site-ci-qualification-reuse](site-ci-qualification-reuse) | サイトの検証を用途別に分け、条件の一致するテスト結果を再利用する | ファイル |
| [cross-authority-staging-qualification](cross-authority-staging-qualification) | 提供側のPRが別管理の統合環境やサイトで利用できるか公開前に確認する | ファイル |
| [filtered-search-aria-lifecycle](filtered-search-aria-lifecycle) | 絞り込み検索でのキーボード操作とスクリーンリーダー向けの状態を検証・修正する | ファイル |
| [immutable-site-release-verification](immutable-site-release-verification) | 配信した静的サイトやPWAと元のソース・成果物の対応を確かめる | ファイル |
| [immutable-source-closure](immutable-source-closure) | 固定したソース一覧とGitのコミット、パス、ファイル内容の対応を検証する | ファイル |
| [index-md-discovery-experiment](index-md-discovery-experiment) | 実際の入口から目的の資料に到達できるか調べ、index.mdの導線を改善する | ファイル |
| [markdown-publication-guard](markdown-publication-guard) | Markdownを公開したときのリンク先を実際の描画とブラウザの解釈に沿って検証する | ファイル |
| [progressive-discovery-authority-qualification](progressive-discovery-authority-qualification) | 段階的に資料をたどるスキルを複数の独立した管理先で導入・検証する | ファイル |
| [progressive-discovery-stack-closeout](progressive-discovery-stack-closeout) | 段階的な資料案内に関する一連の修正を検証し、引き継ぎをまとめる | ファイル |
| [provider-semantic-publication-prep](provider-semantic-publication-prep) | 提供元が管理する文書の意味や構造を整理し、次の公開候補を準備する | ファイル |
| [publication-transaction-retrospective](publication-transaction-retrospective) | サイトと統合側の間で公開に失敗した経緯と復旧の根拠を記録する | ファイル |
| [repository-source-browser-retirement](repository-source-browser-retirement) | サイト内のソース閲覧機能をGitの特定バージョンへの直接リンクに移行する | ファイル |
| [site-reference-navigation-remediation](site-reference-navigation-remediation) | 生成したリファレンスの見出し、目次、ページ内リンクや多言語の導線を修正する | ファイル |
| [site-release-repair-loop](site-release-repair-loop) | 静的サイトの公開工程で生じたCI失敗やレビュー指摘を修正・再検証する | ファイル |
| [templates-constraint-audit](templates-constraint-audit) | templatesの複数ブランチにまたがる制約と、維持にかかる負担を再評価する | ファイル |
| [templates-pages-deploy](templates-pages-deploy) | TakashiSasaki/templatesの成果物を段階的にGitHub Pagesへ公開する | 本人用・暗号化 |
| [templates-publication-adoption](templates-publication-adoption) | templatesの統合済み成果物を公開サイトに反映する作業を再開する | 本人用・暗号化 |
| [trusted-review-site-adoption](trusted-review-site-adoption) | 別管理のレビュー実行手順をサイト側に導入し、出所と動作を検証する | ファイル |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。
例として agy-mcp を取り出します。対象に合わせてディレクトリ名を変更してください。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-custom && age -d -i "$AGE_IDENTITY" agy-mcp/skill.tar.gz.age | tar -xzf - -C ../restored-custom
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。別のスキルを続けて取り出す場合は、出力先も新しいフォルダに変更してください。復号したファイルを公開リポジトリにコミットしないでください。

## 出所と利用条件

このブランチの登録元は Codex の個人用ディレクトリです。各スキルに付属する著作権表示と利用条件を維持しています。会話整理の2件は各フォルダに MIT ライセンスを同梱しています。ほかのスキルに一律の利用許諾は付けていません。
