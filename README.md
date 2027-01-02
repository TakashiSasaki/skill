# Antigravity CLI (agy) で使うスキル集　科学文献

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　19件

プラグイン `scientific-literature` のバージョン `1.1.0` で導入されていたスキルです。配布元のライセンスは「Apache License 2.0」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

同梱の[ライセンス文書](LICENSE)を維持しています。各データソースの利用条件は [SKILL_LICENSES.md](SKILL_LICENSES.md) を参照してください。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [citation-check-viewer](skills/citation_check_viewer) | 引用監査・ファクトチェック結果とPDF証拠ハイライトを対話ビューアで表示する | ファイル |
| [citation-checker](skills/citation_checker) | 学術文献の参考文献リスト監査と引用主張の原論文照合ファクトチェックを行う | ファイル |
| [clinical-trials-database](skills/clinical_trials_database) | ClinicalTrials.gov APIv2で臨床試験の検索・詳細取得・適格基準確認を行う | ファイル |
| [credentials](skills/credentials) | APIキーや認証情報の安全な確認と、不足時の安全な登録案内を行う | ファイル |
| [curated-dataset-viewer](skills/curated_dataset_viewer) | 論文から抽出したキュレーションデータセットを証拠引用付きテーブルで表示・出力する | ファイル |
| [dataset-curator](skills/dataset_curator) | 学術論文群から測定値や注釈を厳格なJSONスキーマへ構造化抽出する | ファイル |
| [literature-search-arxiv](skills/literature_search_arxiv) | arXivの論文・プレプリント検索、メタデータ抽出、PDF/HTML取得を行う | ファイル |
| [literature-search-biorxiv](skills/literature_search_biorxiv) | bioRxiv・medRxivの生命科学・医学プレプリントをDOIや期間・カテゴリで検索する | ファイル |
| [literature-search-europepmc](skills/literature_search_europepmc) | Europe PMCで学術文献を検索し、オープンアクセス全文XML/PDFや引用情報を取得する | ファイル |
| [literature-search-openalex](skills/literature_search_openalex) | OpenAlexで論文・著者・機関・引用数・DOI解決やオープンアクセスPDF取得を行う | ファイル |
| [map-ncbi-taxonomy](skills/map_ncbi_taxonomy) | 自由記述の生物種名をNCBI Taxonomy IDと正式学名へ対応付ける | ファイル |
| [map-uberon](skills/map_uberon) | 自由記述の解剖学的部位や細胞種をUberon等の標準オントロジー用語へ対応付ける | ファイル |
| [openfda-database](skills/openfda_database) | openFDA APIの全28エンドポイントで医薬品・医療機器・食品等の安全性・規制データを照会する | ファイル |
| [paper-finder](skills/paper_finder) | 学術論文のPDF・XML・TeX・図表・補足資料をダウンロード取得する | ファイル |
| [paper-processing](skills/paper_processing) | 取得済み論文PDFや補足資料を構造化テキスト・高解像度図・表スキーマ・座標へ分解する | ファイル |
| [predictingthepast](skills/predictingthepast) | Aeneas/Ithacaを用いて古代ラテン語・ギリシャ語碑文の復元・帰属・年代推定を行う | ファイル |
| [pubmed-database](skills/pubmed_database) | PubMed・PMC BioC APIで医学文献・臨床試験を検索し抄録や全文・関連DB情報を取得する | ファイル |
| [uv](skills/uv) | uv Pythonパッケージマネージャの導入状態を確認し、未導入時にインストールする | ファイル |
| [workflow-skill-creator](skills/workflow_skill_creator) | 完了したワークフローや対話手順を再利用可能なエージェントスキルへ蒸留・パッケージ化する | ファイル |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)
