# この回に収録した Codex の162件

[全体の目次](README.md)　／　2026-12-31 00:35 UTC　／　[機械処理用の登録名と配置](codex.json)

同じ名前の手順がほかの環境にも存在する場合があります。ここではこのセッションに登録された名前を順に数えています。用途の説明は日本語で要約したものです。

## ローカル（61件）

[codex/custom](https://github.com/TakashiSasaki/skill/tree/codex/custom)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [conversation-triage](https://github.com/TakashiSasaki/skill/tree/codex/custom/conversation-triage) | 会話の内容と成果を調べ、再開する相談と保管候補を分ける | ファイル |
| [conversation-archive](https://github.com/TakashiSasaki/skill/tree/codex/custom/conversation-archive) | 指定した会話を保管・復元し、別のエージェントに頼んだ結果も照合する | ファイル |
| [agy-mcp](https://github.com/TakashiSasaki/skill/tree/codex/custom/agy-mcp) | Antigravityへの作業依頼、会話の引き継ぎ、ログ調査や運用を行う | 本人用・暗号化 |
| [antigravity-quota](https://github.com/TakashiSasaki/skill/tree/codex/custom/antigravity-quota) | Antigravityのモデル別利用枠、短時間の制限、回復時刻を調べる | 本人用・暗号化 |
| [opencode-mcp-bridge](https://github.com/TakashiSasaki/skill/tree/codex/custom/opencode-mcp-bridge) | OpenCodeのHTTP APIをChatGPTから利用するためのMCP連携を整備する | 本人用・暗号化 |
| [opencode-research](https://github.com/TakashiSasaki/skill/tree/codex/custom/opencode-research) | OpenCodeのモデル、料金、利用実績やリモート会話へのアクセスを調べる | 本人用・暗号化 |
| [telegram-send-message](https://github.com/TakashiSasaki/skill/tree/codex/custom/telegram-send-message) | 利用者が指定した文面を設定済みのTelegramボットから送る | 本人用・暗号化 |
| [work-process-retrospective](https://github.com/TakashiSasaki/skill/tree/codex/custom/work-process-retrospective) | 失敗と試行を事実に基づいて振り返り、次回役立つ記録にまとめる | ファイル |
| [cpu-embedding-experiments](https://github.com/TakashiSasaki/skill/tree/codex/custom/cpu-embedding-experiments) | llama.cppを使って多言語や画像を扱う埋め込みモデルをCPUで比較する | 本人用・暗号化 |
| [google-colab](https://github.com/TakashiSasaki/skill/tree/codex/custom/google-colab) | Colabの計算環境と利用単位を管理し、モデルの実験や一時配信を行う | 本人用・暗号化 |
| [kaggle-compute](https://github.com/TakashiSasaki/skill/tree/codex/custom/kaggle-compute) | KaggleのCPU・GPU・TPUを使うノートブックを実行し、問題を調査する | 本人用・暗号化 |
| [cloudflare-quick-tunnel](https://github.com/TakashiSasaki/skill/tree/codex/custom/cloudflare-quick-tunnel) | 一時公開用のCloudflare Quick Tunnelを起動し、接続の問題を調べる | 本人用・暗号化 |
| [crawl4ai-service](https://github.com/TakashiSasaki/skill/tree/codex/custom/crawl4ai-service) | 自前のCrawl4AI MCP、保存先、プロキシやChatGPT連携を保守する | 本人用・暗号化 |
| [mcp-interface-adaptation](https://github.com/TakashiSasaki/skill/tree/codex/custom/mcp-interface-adaptation) | 既存のMCPサービスに中継層を設け、クライアントに合わせて入出力を調整する | 本人用・暗号化 |
| [searxng-mcp](https://github.com/TakashiSasaki/skill/tree/codex/custom/searxng-mcp) | SearXNGの検索キャッシュ、統計や検索エンジンの設定を調べて保守する | 本人用・暗号化 |
| [secure-mcp-tunnel](https://github.com/TakashiSasaki/skill/tree/codex/custom/secure-mcp-tunnel) | ローカルMCPをOpenAI Secure MCP Tunnel経由で接続し、不調を調べる | 本人用・暗号化 |
| [x-scraper-mcp](https://github.com/TakashiSasaki/skill/tree/codex/custom/x-scraper-mcp) | X-Scraperのキャッシュ、SQLite版、接続経路を調査・保守する | 本人用・暗号化 |
| [btrfs-compression-deduplication](https://github.com/TakashiSasaki/skill/tree/codex/custom/btrfs-compression-deduplication) | Btrfsの圧縮・重複排除の効果を計測し、定期処理を管理する | 本人用・暗号化 |
| [fail2ban](https://github.com/TakashiSasaki/skill/tree/codex/custom/fail2ban) | Fail2Banの監視設定や共通の許可リストを点検・管理する | 本人用・暗号化 |
| [filesystem-cleanup](https://github.com/TakashiSasaki/skill/tree/codex/custom/filesystem-cleanup) | ディスク使用量を調べ、作業残骸や不要なキャッシュなどの整理を行う | 本人用・暗号化 |
| [authority-identity-rename](https://github.com/TakashiSasaki/skill/tree/codex/custom/authority-identity-rename) | 独立した管理単位の識別名、ブランチ、関連参照をまとめて変更する | ファイル |
| [bare-worktree-layout](https://github.com/TakashiSasaki/skill/tree/codex/custom/bare-worktree-layout) | 共有ベアリポジトリとブランチ別の作業ディレクトリを設計・配置する | 本人用・暗号化 |
| [fork-upstream-versioning](https://github.com/TakashiSasaki/skill/tree/codex/custom/fork-upstream-versioning) | フォーク元のバージョンを維持しながら独自ビルドを識別できるようにする | 本人用・暗号化 |
| [git-selective-fetch](https://github.com/TakashiSasaki/skill/tree/codex/custom/git-selective-fetch) | Gitの取得対象を指定ブランチに絞り、不要な参照の整理を行う | ファイル |
| [github-workspace-layout-audit](https://github.com/TakashiSasaki/skill/tree/codex/custom/github-workspace-layout-audit) | リポジトリと作業ディレクトリが配置方針どおりか読み取り専用で調べる | 本人用・暗号化 |
| [multi-worktree-cleanup](https://github.com/TakashiSasaki/skill/tree/codex/custom/multi-worktree-cleanup) | 利用していないGit作業ディレクトリやローカルブランチを点検・整理する | ファイル |
| [codex-review-reconciliation](https://github.com/TakashiSasaki/skill/tree/codex/custom/codex-review-reconciliation) | Codexへのレビュー依頼、対象コミット、結果と指摘への対応を照合する | ファイル |
| [github-audit-pr-disposition](https://github.com/TakashiSasaki/skill/tree/codex/custom/github-audit-pr-disposition) | 監査専用のプルリクエストの範囲を整理し、指摘ごとの対応先を決める | ファイル |
| [github-evidence-recovery](https://github.com/TakashiSasaki/skill/tree/codex/custom/github-evidence-recovery) | 取得に失敗したPR・実行記録・成果物・レビューの情報を別の参照経路から確認する | ファイル |
| [github-exact-head-closeout](https://github.com/TakashiSasaki/skill/tree/codex/custom/github-exact-head-closeout) | 修正後のPRの最新コミットでテストとレビューを確認し、完了処理を行う | ファイル |
| [github-gist-publication](https://github.com/TakashiSasaki/skill/tree/codex/custom/github-gist-publication) | 画像入りのGitHub Gistを作成・更新し、公開範囲と表示を確認する | ファイル |
| [independent-exact-range-review](https://github.com/TakashiSasaki/skill/tree/codex/custom/independent-exact-range-review) | 指定したコミット範囲を独立にレビューし、現在のPRとの対応を調べる | ファイル |
| [maintainer-stack-landing](https://github.com/TakashiSasaki/skill/tree/codex/custom/maintainer-stack-landing) | レビュー済みの依存するPR群を順番に統合する | ファイル |
| [pr-head-refresh-requalification](https://github.com/TakashiSasaki/skill/tree/codex/custom/pr-head-refresh-requalification) | ベースの更新が必須のPRに最新の変更を取り込み、再検証する | ファイル |
| [pre-review-local-validation](https://github.com/TakashiSasaki/skill/tree/codex/custom/pre-review-local-validation) | 外部レビューやマージの前に対象変更をローカルで検証する | ファイル |
| [stacked-pr-ci-closure](https://github.com/TakashiSasaki/skill/tree/codex/custom/stacked-pr-ci-closure) | 依存するPRの構造を保ちながら、各PRの提出と最新CIの結果を確認する | ファイル |
| [stacked-pr-evidence-reconciliation](https://github.com/TakashiSasaki/skill/tree/codex/custom/stacked-pr-evidence-reconciliation) | 依存するPRの修正後にテスト、レビュー、議論、記録の整合を調べる | ファイル |
| [ci-bottleneck-investigation](https://github.com/TakashiSasaki/skill/tree/codex/custom/ci-bottleneck-investigation) | GitHub Actionsで時間のかかる処理を実測と比較実験で特定する | ファイル |
| [ci-optimization-qualification](https://github.com/TakashiSasaki/skill/tree/codex/custom/ci-optimization-qualification) | CI共通処理の高速化が依存するPR群でも成立するか確かめる | ファイル |
| [ci-session-efficiency-audit](https://github.com/TakashiSasaki/skill/tree/codex/custom/ci-session-efficiency-audit) | 作業終了後にテスト、CI、レビューやAPIの無駄な待ち時間を調べる | ファイル |
| [local-first-validation-architecture](https://github.com/TakashiSasaki/skill/tree/codex/custom/local-first-validation-architecture) | リモートの重いCIに進む前に手元で問題を検出できるよう検証手順を組み直す | ファイル |
| [policy-pep517-build-closure](https://github.com/TakashiSasaki/skill/tree/codex/custom/policy-pep517-build-closure) | PythonのPEP 517ビルドで使う依存関係を固定し、再現性を検証する | ファイル |
| [runner-native-ci-optimization](https://github.com/TakashiSasaki/skill/tree/codex/custom/runner-native-ci-optimization) | GitHub ActionsのUbuntu環境に備わるツールを活用してCIを短縮する | ファイル |
| [site-ci-qualification-reuse](https://github.com/TakashiSasaki/skill/tree/codex/custom/site-ci-qualification-reuse) | サイトの検証を用途別に分け、条件の一致するテスト結果を再利用する | ファイル |
| [cross-authority-staging-qualification](https://github.com/TakashiSasaki/skill/tree/codex/custom/cross-authority-staging-qualification) | 提供側のPRが別管理の統合環境やサイトで利用できるか公開前に確認する | ファイル |
| [filtered-search-aria-lifecycle](https://github.com/TakashiSasaki/skill/tree/codex/custom/filtered-search-aria-lifecycle) | 絞り込み検索でのキーボード操作とスクリーンリーダー向けの状態を検証・修正する | ファイル |
| [immutable-site-release-verification](https://github.com/TakashiSasaki/skill/tree/codex/custom/immutable-site-release-verification) | 配信した静的サイトやPWAと元のソース・成果物の対応を確かめる | ファイル |
| [immutable-source-closure](https://github.com/TakashiSasaki/skill/tree/codex/custom/immutable-source-closure) | 固定したソース一覧とGitのコミット、パス、ファイル内容の対応を検証する | ファイル |
| [index-md-discovery-experiment](https://github.com/TakashiSasaki/skill/tree/codex/custom/index-md-discovery-experiment) | 実際の入口から目的の資料に到達できるか調べ、index.mdの導線を改善する | ファイル |
| [markdown-publication-guard](https://github.com/TakashiSasaki/skill/tree/codex/custom/markdown-publication-guard) | Markdownを公開したときのリンク先を実際の描画とブラウザの解釈に沿って検証する | ファイル |
| [progressive-discovery-authority-qualification](https://github.com/TakashiSasaki/skill/tree/codex/custom/progressive-discovery-authority-qualification) | 段階的に資料をたどるスキルを複数の独立した管理先で導入・検証する | ファイル |
| [progressive-discovery-stack-closeout](https://github.com/TakashiSasaki/skill/tree/codex/custom/progressive-discovery-stack-closeout) | 段階的な資料案内に関する一連の修正を検証し、引き継ぎをまとめる | ファイル |
| [provider-semantic-publication-prep](https://github.com/TakashiSasaki/skill/tree/codex/custom/provider-semantic-publication-prep) | 提供元が管理する文書の意味や構造を整理し、次の公開候補を準備する | ファイル |
| [publication-transaction-retrospective](https://github.com/TakashiSasaki/skill/tree/codex/custom/publication-transaction-retrospective) | サイトと統合側の間で公開に失敗した経緯と復旧の根拠を記録する | ファイル |
| [repository-source-browser-retirement](https://github.com/TakashiSasaki/skill/tree/codex/custom/repository-source-browser-retirement) | サイト内のソース閲覧機能をGitの特定バージョンへの直接リンクに移行する | ファイル |
| [site-reference-navigation-remediation](https://github.com/TakashiSasaki/skill/tree/codex/custom/site-reference-navigation-remediation) | 生成したリファレンスの見出し、目次、ページ内リンクや多言語の導線を修正する | ファイル |
| [site-release-repair-loop](https://github.com/TakashiSasaki/skill/tree/codex/custom/site-release-repair-loop) | 静的サイトの公開工程で生じたCI失敗やレビュー指摘を修正・再検証する | ファイル |
| [templates-constraint-audit](https://github.com/TakashiSasaki/skill/tree/codex/custom/templates-constraint-audit) | templatesの複数ブランチにまたがる制約と、維持にかかる負担を再評価する | ファイル |
| [templates-pages-deploy](https://github.com/TakashiSasaki/skill/tree/codex/custom/templates-pages-deploy) | TakashiSasaki/templatesの成果物を段階的にGitHub Pagesへ公開する | 本人用・暗号化 |
| [templates-publication-adoption](https://github.com/TakashiSasaki/skill/tree/codex/custom/templates-publication-adoption) | templatesの統合済み成果物を公開サイトに反映する作業を再開する | 本人用・暗号化 |
| [trusted-review-site-adoption](https://github.com/TakashiSasaki/skill/tree/codex/custom/trusted-review-site-adoption) | 別管理のレビュー実行手順をサイト側に導入し、出所と動作を検証する | ファイル |

## システム内蔵（4件）

[codex/system](https://github.com/TakashiSasaki/skill/tree/codex/system)

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [imagegen](https://github.com/TakashiSasaki/skill/tree/codex/system/imagegen) | 画像の生成・編集・背景の透過を行う | ファイル |
| [openai-docs](https://github.com/TakashiSasaki/skill/tree/codex/system/openai-docs) | OpenAI APIの入門やCodexの使い方を公式資料から案内する | ファイル |
| [skill-creator](https://github.com/TakashiSasaki/skill/tree/codex/system/skill-creator) | スキルの手順や補助ファイルを新規作成・更新する | ファイル |
| [skill-installer](https://github.com/TakashiSasaki/skill/tree/codex/system/skill-installer) | カタログやGitHubからスキルを選んでインストールする | ファイル |

## 音声（1件）

[codex/plugins/audiogen](https://github.com/TakashiSasaki/skill/tree/codex/plugins/audiogen)　／　1.0.25

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [generate-audio](https://github.com/TakashiSasaki/skill/tree/codex/plugins/audiogen) | 効果音、環境音、音楽、読み上げ音声を作る | 本人用・暗号化 |

## クラウド環境（3件）

[codex/plugins/cloud-environment](https://github.com/TakashiSasaki/skill/tree/codex/plugins/cloud-environment)　／　0.2.25

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [cloud-desktop](https://github.com/TakashiSasaki/skill/tree/codex/plugins/cloud-environment) | 共有のブラウザやデスクトップを操作して画面や動作を確認する | 本人用・暗号化 |
| [cloud-environment-runtime](https://github.com/TakashiSasaki/skill/tree/codex/plugins/cloud-environment) | Codex Cloudの実行環境の設定や問題を調べる | 本人用・暗号化 |
| [iphone-ipad-apps-and-games](https://github.com/TakashiSasaki/skill/tree/codex/plugins/cloud-environment) | SwiftUIでiPhone・iPad向けアプリやゲームを作って試す | 本人用・暗号化 |

## セキュリティ（1件）

[codex/plugins/defense-factory](https://github.com/TakashiSasaki/skill/tree/codex/plugins/defense-factory)　／　0.1.24

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [codex-security-cloud](https://github.com/TakashiSasaki/skill/tree/codex/plugins/defense-factory) | Codex Security Cloudでのスキャン設定と結果確認を支援する | 本人用・暗号化 |

## Firecrawl（20件）

[codex/plugins/firecrawl](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl)　／　2.24.0

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [brand-identity](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 企業や団体のロゴ、配色、書体、主要メッセージを調べる | 本人用・暗号化 |
| [business-contact-research](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 公表されている業務用の連絡先と公式の問い合わせ窓口を探す | 本人用・暗号化 |
| [coupon-codes](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 商品や店舗で使えるクーポンと適用条件を調べる | 本人用・暗号化 |
| [design](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | ウェブサイトのデザイン上の規則を読み取り、DESIGN.mdにまとめる | 本人用・暗号化 |
| [enrich-lead](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 見込み顧客の一覧に出典付きの情報を補う | 本人用・暗号化 |
| [fantasy-sports](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | ファンタジースポーツでの選手起用やトレードの判断材料を集める | 本人用・暗号化 |
| [find-leads](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 業種や役職、地域などの条件から見込み顧客を探す | 本人用・暗号化 |
| [firecrawl](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | ウェブを検索し、指定したページや資料の情報を抽出する | 本人用・暗号化 |
| [firecrawl-deep-research](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl/skills/firecrawl-deep-research) | 複数のウェブ情報源を突き合わせて調べる | ファイル |
| [flights-and-hotels](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 指定日程の航空運賃やホテル料金、空き状況を調べる | 本人用・暗号化 |
| [get-started](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | Firecrawlの使い始めに適したツールや使い方を案内する | 本人用・暗号化 |
| [job-postings](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 企業の採用ページや求人サイトで募集中の仕事を探す | 本人用・暗号化 |
| [local-businesses](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 指定地域の店舗、飲食店、施設などを探す | 本人用・暗号化 |
| [markets-and-filings](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 株価、配当、決算や米国SEC提出資料を調べる | 本人用・暗号化 |
| [news-coverage](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 指定した出来事について各社がどう報道したか調べる | 本人用・暗号化 |
| [prices-and-plans](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 商品価格やサブスクリプションの料金プランを比較する | 本人用・暗号化 |
| [property-listings](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 賃貸・売買物件や成約価格を探す | 本人用・暗号化 |
| [read-docs](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | ライブラリやAPIのバージョンに合う公式文書を調べる | 本人用・暗号化 |
| [seo-audit](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | ページの見出し、メタデータや検索エンジン向けの設定を点検する | 本人用・暗号化 |
| [video-transcripts](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 動画やポッドキャストの公開された書き起こしを探して読む | 本人用・暗号化 |

## Googleドライブ（5件）

[codex/plugins/google-drive](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive)　／　0.1.32

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [google-docs](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive/skills/google-docs) | Googleドキュメントを作成・編集する | ファイル |
| [google-drive](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive/skills/google-drive) | Googleドライブのファイルを検索・整理し、管理する | ファイル |
| [google-drive-comments](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive/skills/google-drive-comments) | Googleドライブのコメントを作成し、返信・解決する | ファイル |
| [google-sheets](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive/skills/google-sheets) | Googleスプレッドシートの範囲を指定して分析・編集する | ファイル |
| [google-slides](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive/skills/google-slides) | Googleスライドの作成や既存テンプレートの活用を支援する | ファイル |

## 生命科学データベース（44件）

[codex/plugins/life-sciences-databases](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases)　／　0.1.5

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [alphafold-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | AlphaFoldのタンパク質構造予測の登録情報を調べる | 本人用・暗号化 |
| [bgee-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Bgeeにある生物種や組織ごとの遺伝子発現情報を調べる | 本人用・暗号化 |
| [bindingdb-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | BindingDBで分子と標的の結合に関する登録情報を調べる | 本人用・暗号化 |
| [biobankjapan-phewas-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | BioBank Japanで遺伝的変異とさまざまな形質の関連を調べる | 本人用・暗号化 |
| [biostudies-arrayexpress-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | BioStudiesとArrayExpressの研究データを検索する | 本人用・暗号化 |
| [cbioportal-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | cBioPortalでがん研究の公開データと注釈を調べる | 本人用・暗号化 |
| [cellxgene-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | CELLxGENEの単一細胞データセットの概要を調べる | 本人用・暗号化 |
| [chebi-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ChEBIで化学物質の情報や分類を調べる | 本人用・暗号化 |
| [chembl-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ChEMBLで分子、生物活性や標的のデータを検索する | 本人用・暗号化 |
| [civic-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | CIViCでがん関連変異の解釈に関する登録情報を調べる | 本人用・暗号化 |
| [clinicaltrials-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ClinicalTrials.govに登録された臨床試験を探す | 本人用・暗号化 |
| [clinvar-variation-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ClinVarとNCBI Variationで変異の記録や解釈を調べる | 本人用・暗号化 |
| [efo-ontology-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | EFOの実験関連用語と階層関係を調べる | 本人用・暗号化 |
| [encode-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ENCODEでゲノム機能に関する実験データの概要を調べる | 本人用・暗号化 |
| [ensembl-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Ensemblでゲノムの注釈や遺伝子の識別子を調べる | 本人用・暗号化 |
| [epigraphdb-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | EpiGraphDBで疫学研究の関連情報や文献を探す | 本人用・暗号化 |
| [eqtl-catalogue-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | eQTL Catalogueで遺伝的変異と遺伝子発現の関連を調べる | 本人用・暗号化 |
| [eva-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | European Variation Archiveで変異の登録情報を調べる | 本人用・暗号化 |
| [finngen-phewas-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | FinnGenで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [genebass-gene-burden-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Genebassで遺伝子単位にまとめた変異と形質の関連を調べる | 本人用・暗号化 |
| [gnomad-graphql-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | gnomADで集団ごとの変異頻度や遺伝子の情報を調べる | 本人用・暗号化 |
| [gtex-eqtl-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | GTExで組織ごとの遺伝的変異と発現の関連を調べる | 本人用・暗号化 |
| [gwas-catalog-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | GWAS Catalogでゲノムワイド関連解析の研究や報告を探す | 本人用・暗号化 |
| [human-protein-atlas-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Human Protein Atlasで組織などにおける発現情報を調べる | 本人用・暗号化 |
| [ipd-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | IPDでHLAの対立遺伝子などの登録情報を調べる | 本人用・暗号化 |
| [metabolights-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | MetaboLightsで代謝物に関する研究データを探す | 本人用・暗号化 |
| [mgnify-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | MGnifyで微生物群集の研究やサンプルの概要を調べる | 本人用・暗号化 |
| [ncbi-clinicaltables-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Clinical Tablesを使ってNCBI Geneのヒト遺伝子情報を調べる | 本人用・暗号化 |
| [ncbi-datasets-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | NCBI Datasetsでゲノムや生物分類の情報を調べる | 本人用・暗号化 |
| [ncbi-entrez-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | NCBI EntrezでPubMedなどの文献やデータベースを検索する | 本人用・暗号化 |
| [opentargets-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Open Targetsで疾患、標的、医薬品の関連情報を調べる | 本人用・暗号化 |
| [pharmgkb-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | PharmGKBで薬物と遺伝的要因の関係を示す注釈を探す | 本人用・暗号化 |
| [pride-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | PRIDEでタンパク質の網羅的解析に関する研究を探す | 本人用・暗号化 |
| [proteomexchange-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | ProteomeXchangeでタンパク質の解析データを探す | 本人用・暗号化 |
| [pubchem-pug-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | PubChemで化合物の性質や登録情報を調べる | 本人用・暗号化 |
| [quickgo-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | QuickGOで遺伝子オントロジーの用語や注釈を調べる | 本人用・暗号化 |
| [rcsb-pdb-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | RCSB PDBでタンパク質などの立体構造の登録情報を調べる | 本人用・暗号化 |
| [reactome-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Reactomeで生物学的な経路や関係する分子を調べる | 本人用・暗号化 |
| [rhea-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | Rheaで生化学反応とその識別子を調べる | 本人用・暗号化 |
| [rnacentral-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | RNAcentralでRNAの登録情報と他のデータベースとの対応を調べる | 本人用・暗号化 |
| [string-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | STRINGでタンパク質間の相互作用や関連ネットワークを調べる | 本人用・暗号化 |
| [tpmi-phewas-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | TPMIで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [ukb-topmed-phewas-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | UKB-TOPMedで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [uniprot-skill](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | UniProtのタンパク質データや注釈を検索する | 本人用・暗号化 |

## OpenAI開発（7件）

[codex/plugins/openai-developers](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers)　／　1.3.16

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [agents](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | Agents APIやSDKを使ったエージェントアプリを開発する | 本人用・暗号化 |
| [devday-guide](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | OpenAI DevDayの参加、会場、日程を案内する | 本人用・暗号化 |
| [openai-api-migration](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | 既存の実装を新しいOpenAI APIやモデルに移行する | 本人用・暗号化 |
| [openai-api-troubleshooting](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | OpenAI APIのエラー原因を特定して対処を案内する | 本人用・暗号化 |
| [openai-computer-use](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | 画面やブラウザを操作するOpenAI APIアプリを開発・検証する | 本人用・暗号化 |
| [openai-platform-api-key](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | OpenAI APIを使うアプリの認証情報の設定を支援する | 本人用・暗号化 |
| [setup](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | OpenAI開発環境の初期設定やAPI接続の準備を案内する | 本人用・暗号化 |

## ChatGPT Pages（5件）

[codex/plugins/pages](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages)　／　0.1.50

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [maintain-space](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | 新しい情報をもとに既存のページやスペースを更新する | 本人用・暗号化 |
| [manage-schedules](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | ページに関する定期作業の予定を検討・管理する | 本人用・暗号化 |
| [organize-space](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | ページやスペースの構成を整理する | 本人用・暗号化 |
| [page-comments](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | ページのコメントや既存の議論に対応する | 本人用・暗号化 |
| [write-page](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | ページや保存用のノートを作成・編集する | 本人用・暗号化 |

## プラグイン開発（3件）

[codex/plugins/plugin-creator](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-creator)　／　0.1.28

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [create-plugin](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-creator) | プラグインを新規作成する | 本人用・暗号化 |
| [prepare-plugin-submission](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-creator) | 公開申請に向けてプラグインを点検・準備する | 本人用・暗号化 |
| [update-plugin](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-creator) | 既存のカスタムプラグインを点検・修正・拡張する | 本人用・暗号化 |

## プラグイン管理（1件）

[codex/plugins/plugin-management](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-management)　／　0.1.2-proactive.1

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [plugin-management](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-management) | プラグインを探し、設定や導入を支援する | 本人用・暗号化 |

## ウェブサイト（2件）

[codex/plugins/sites](https://github.com/TakashiSasaki/skill/tree/codex/plugins/sites)　／　1.1.7

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [sites](https://github.com/TakashiSasaki/skill/tree/codex/plugins/sites) | ウェブサイトやランディングページを制作する | 本人用・暗号化 |
| [sites-remix](https://github.com/TakashiSasaki/skill/tree/codex/plugins/sites) | Sitesで制作されたサイトをもとに別のサイトを作る | 本人用・暗号化 |

## 動画（1件）

[codex/plugins/video-tool](https://github.com/TakashiSasaki/skill/tree/codex/plugins/video-tool)　／　0.3.6

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [video-understanding](https://github.com/TakashiSasaki/skill/tree/codex/plugins/video-tool) | 動画ファイルやリンク先の映像を読み取り、内容を分析する | 本人用・暗号化 |

## 可視化（1件）

[codex/plugins/visualize](https://github.com/TakashiSasaki/skill/tree/codex/plugins/visualize)　／　1.1.1

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [visualize](https://github.com/TakashiSasaki/skill/tree/codex/plugins/visualize) | 会話の中で図や操作可能なツールを使って情報を可視化する | 本人用・暗号化 |

## ペット（3件）

[codex/plugins/work-pets](https://github.com/TakashiSasaki/skill/tree/codex/plugins/work-pets)　／　0.1.10

| 名前 | 用途 | 保存形式 |
|---|---|---|
| [create-pet](https://github.com/TakashiSasaki/skill/tree/codex/plugins/work-pets) | ChatGPT Work用のアニメーション付きペットを作成・検証する | 本人用・暗号化 |
| [pets](https://github.com/TakashiSasaki/skill/tree/codex/plugins/work-pets) | ペットの一覧、選択、ダウンロード、削除を管理する | 本人用・暗号化 |
| [update-pet](https://github.com/TakashiSasaki/skill/tree/codex/plugins/work-pets) | 既存のカスタムペットを確認・修正・更新する | 本人用・暗号化 |
