# エージェントのスキル集

どのエージェントで使うか、どこから来たスキルかでブランチを分けています。新しいスキルの保存先はこのリポジトリです。エージェント全体の設定や会話履歴は対象に含めません。

## Codex で使っていたスキル

**[162件を名前と用途で探す](codex.md)**　・　[登録名と保存場所を JSON で読む](codex.json)　・　[会話整理の早見表（PDF）](https://github.com/TakashiSasaki/skill/blob/codex/custom/conversation-guide.ja.pdf)

2026-12-31 00:35 UTC のセッションで確認した内蔵4件、ローカル61件、プラグイン14組の97件です。スキル本体と付属ファイルを収録しました。キャッシュにだけあったもの、ひな型の中のスキル、MCPツールは登録件数に含めていません。

| 由来 | ブランチ | 件数 | 本文を閲覧可 | 本人用の暗号化ファイル |
|---|---|---:|---:|---:|
| ローカル | [codex/custom](https://github.com/TakashiSasaki/skill/tree/codex/custom) | 61 | 39 | 22 |
| システム内蔵 | [codex/system](https://github.com/TakashiSasaki/skill/tree/codex/system) | 4 | 4 | 0 |
| 音声 | [codex/plugins/audiogen](https://github.com/TakashiSasaki/skill/tree/codex/plugins/audiogen) | 1 | 0 | 1 |
| クラウド環境 | [codex/plugins/cloud-environment](https://github.com/TakashiSasaki/skill/tree/codex/plugins/cloud-environment) | 3 | 0 | 3 |
| セキュリティ | [codex/plugins/defense-factory](https://github.com/TakashiSasaki/skill/tree/codex/plugins/defense-factory) | 1 | 0 | 1 |
| Firecrawl | [codex/plugins/firecrawl](https://github.com/TakashiSasaki/skill/tree/codex/plugins/firecrawl) | 20 | 1 | 19 |
| Googleドライブ | [codex/plugins/google-drive](https://github.com/TakashiSasaki/skill/tree/codex/plugins/google-drive) | 5 | 5 | 0 |
| 生命科学データベース | [codex/plugins/life-sciences-databases](https://github.com/TakashiSasaki/skill/tree/codex/plugins/life-sciences-databases) | 44 | 0 | 44 |
| OpenAI開発 | [codex/plugins/openai-developers](https://github.com/TakashiSasaki/skill/tree/codex/plugins/openai-developers) | 7 | 0 | 7 |
| ChatGPT Pages | [codex/plugins/pages](https://github.com/TakashiSasaki/skill/tree/codex/plugins/pages) | 5 | 0 | 5 |
| プラグイン開発 | [codex/plugins/plugin-creator](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-creator) | 3 | 0 | 3 |
| プラグイン管理 | [codex/plugins/plugin-management](https://github.com/TakashiSasaki/skill/tree/codex/plugins/plugin-management) | 1 | 0 | 1 |
| ウェブサイト | [codex/plugins/sites](https://github.com/TakashiSasaki/skill/tree/codex/plugins/sites) | 2 | 0 | 2 |
| 動画 | [codex/plugins/video-tool](https://github.com/TakashiSasaki/skill/tree/codex/plugins/video-tool) | 1 | 0 | 1 |
| 可視化 | [codex/plugins/visualize](https://github.com/TakashiSasaki/skill/tree/codex/plugins/visualize) | 1 | 0 | 1 |
| ペット | [codex/plugins/work-pets](https://github.com/TakashiSasaki/skill/tree/codex/plugins/work-pets) | 3 | 0 | 3 |
| **合計** | **16ブランチ** | **162** | **49** | **113** |

端末固有の情報を含むローカル22件と、公開用の配布条件を確認できないプラグイン由来91件は本人用に暗号化しました。各ブランチの README に取り出し方があります。接続先の認証やプラグイン本体のインストールは別に必要な場合があります。

## Antigravity CLI (agy) で使っていたスキル

**[118件を名前と用途で探す](agy.md)**　・　[登録名と保存場所を JSON で読む](agy.json)

2027-01-02 15:46 UTC の環境で確認したローカル32件、システム内蔵21件、プラグイン10組の65件です。ユーザーの操作に基づいて作成したローカルスキルと、Antigravity CLI (`agy`) で最初から利用可能なシステム内蔵スキル、および導入済みプラグインのスキルを由来別の独立ブランチに分けて収録しました。

| 由来 | ブランチ | 件数 | 本文を閲覧可 | 本人用の暗号化ファイル |
|---|---|---:|---:|---:|
| ローカル | [agy/custom](https://github.com/TakashiSasaki/skill/tree/agy/custom) | 32 | 11 | 21 |
| システム内蔵 | [agy/system](https://github.com/TakashiSasaki/skill/tree/agy/system) | 21 | 0 | 21 |
| CAD・シミュレーション | [agy/plugins/cad](https://github.com/TakashiSasaki/skill/tree/agy/plugins/cad) | 8 | 0 | 8 |
| Googleドキュメント | [agy/plugins/gdocs](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdocs) | 1 | 0 | 1 |
| Googleドライブ | [agy/plugins/gdrive](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gdrive) | 1 | 0 | 1 |
| ゲノミクス | [agy/plugins/genomics](https://github.com/TakashiSasaki/skill/tree/agy/plugins/genomics) | 18 | 18 | 0 |
| GitHub | [agy/plugins/github](https://github.com/TakashiSasaki/skill/tree/agy/plugins/github) | 1 | 0 | 1 |
| Googleスプレッドシート | [agy/plugins/gsheets](https://github.com/TakashiSasaki/skill/tree/agy/plugins/gsheets) | 1 | 0 | 1 |
| ロボティクス概要 | [agy/plugins/robotics-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-overview) | 2 | 0 | 2 |
| ロボティクス計画・制御 | [agy/plugins/robotics-planning-and-control](https://github.com/TakashiSasaki/skill/tree/agy/plugins/robotics-planning-and-control) | 13 | 0 | 13 |
| 科学プラグイン概要 | [agy/plugins/science-overview](https://github.com/TakashiSasaki/skill/tree/agy/plugins/science-overview) | 1 | 1 | 0 |
| 科学文献 | [agy/plugins/scientific-literature](https://github.com/TakashiSasaki/skill/tree/agy/plugins/scientific-literature) | 19 | 19 | 0 |
| **合計** | **12ブランチ** | **118** | **49** | **69** |

端末固有の情報を含むローカル21件、システム内蔵21件、および公開再配布条件を確認できないプラグイン由来27件は本人用に暗号化しました。Apache License 2.0 が同梱された3プラグイン（38件）と汎用ローカルスキル11件は本文を閲覧できます。各ブランチの README に取り出し方があります。

## 以前の環境から回収したスキル

過去の同名ファイルを上書きせずに調べられるよう、旧リポジトリにあったスキルを別に保存しました。非公開だったものは所有者の age 鍵で暗号化しています。

| 由来 | 取り出し方 | 元のブランチ数 | 各先端の SKILL.md 延べ数 |
|---|---|---:|---:|
| Codex | [codex/legacy](https://github.com/TakashiSasaki/skill/tree/codex/legacy) | 1 | 108 |
| Gemini | [gemini/legacy](https://github.com/TakashiSasaki/skill/tree/gemini/legacy) | 4 | 17 |
| Hermes | [hermes/legacy](https://github.com/TakashiSasaki/skill/tree/hermes/legacy) | 7 | 974 |
| エージェント間の作業手順 | [workflows/legacy](https://github.com/TakashiSasaki/skill/tree/workflows/legacy) | 2 | 8 |
| **合計** | | **14** | **1,107** |

調べた18ブランチ中、14本にスキルがありました。先端にある同一内容のファイルをまとめると568種類でした。Git履歴まで含めて914種類、圧縮保存分にさらに326種類ありました。これは移行前のファイル内容による集計です。空ファイル、同じ名前の旧版、資料中のひな型も含むため、上の162件には合算していません。

## 既存のコレクション

Muse 用の [muse/system](https://github.com/TakashiSasaki/skill/tree/muse/system) と [muse/custom](https://github.com/TakashiSasaki/skill/tree/muse/custom) は従来のブランチを参照してください。

## 保存と検証

- 由来が同じ場合は同じブランチの履歴を引き継ぎます。新しい由来は独立したブランチにし、この目次に追加します。
- 各ブランチで `sha256sum -c SHA256SUMS` を実行すると、チェックサムを記録したファイルの内容を確認できます。
- スキルごとの原著作者、ライセンス、利用条件を維持します。本人用のファイルを復号した場合も公開できる範囲は広がりません。
