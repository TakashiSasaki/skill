# Antigravity CLI (agy) で使うスキル集　ゲノミクス

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2027-01-02 15:46 UTC　／　18件

プラグイン `genomics` のバージョン `1.1.0` で導入されていたスキルです。配布元のライセンスは「Apache License 2.0」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

同梱の[ライセンス文書](LICENSE)を維持しています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [alphagenome-atlas-website-links](skills/alphagenome_atlas_website_links) | AlphaGenome Atlasウェブサイトの変異・遺伝子座ディープリンクと予測比較表を生成する | ファイル |
| [alphagenome-model](skills/alphagenome_model) | AlphaGenome Python SDKでDNA配列予測、変異スコア、ISM、トラック描画を実行する | ファイル |
| [alphagenome-variant-impact-score](skills/alphagenome_variant_impact_score) | AlphaGenome Atlas APIで変異影響スコア（AVI）の注釈・スキャン・GENCODE座標抽出を行う | ファイル |
| [clinvar-database](skills/clinvar_database) | ClinVarからヒト遺伝子変異の臨床的意義・病原性分類・根拠を取得する | ファイル |
| [credentials](skills/credentials) | APIキーや認証情報の安全な確認と、不足時の安全な登録案内を行う | ファイル |
| [dbsnp-database](skills/dbsnp_database) | NCBI dbSNPでrsID・VCF座標・HGVS表記の相互変換と変異アノテーションを行う | ファイル |
| [embl-ebi-ols](skills/embl_ebi_ols) | EMBL-EBI OLSで250以上の生命科学オントロジーの用語・定義・階層を検索する | ファイル |
| [encode-ccres-database](skills/encode_ccres_database) | ENCODE cCREsレジストリとENCODE Portal APIでシス制御領域や実験データを照会する | ファイル |
| [ensembl-database](skills/ensembl_database) | Ensemblで遺伝子・転写産物・タンパク質ID変換、配列取得、VEP変異影響予測を行う | ファイル |
| [gnomad-database](skills/gnomad_database) | gnomADで変異のアレル頻度や遺伝子制約指標（pLI・LOEUF）を照会する | ファイル |
| [gtex-database](skills/gtex_database) | GTExプロジェクトの54組織にわたるRNA発現量とeQTL情報を取得する | ファイル |
| [jaspar-database](skills/jaspar_database) | JASPARデータベースから転写因子結合プロファイル（PFM/PWM）とメタデータを取得する | ファイル |
| [opentargets-database](skills/opentargets_database) | Open Targets Platformで創薬標的と疾患の関連・安全性・既知薬情報を照会する | ファイル |
| [quickgo-database](skills/quickgo_database) | QuickGOとECO APIで遺伝子とGene Ontology用語・階層・根拠コードを照会する | ファイル |
| [ucsc-conservation-and-tfbs](skills/ucsc_conservation_and_tfbs) | UCSC Genome Browserから進化的保存スコアと転写因子結合部位を取得する | ファイル |
| [unibind-database](skills/unibind_database) | UniBindデータベースから実験検証済みの転写因子結合部位データセットを取得する | ファイル |
| [uv](skills/uv) | uv Pythonパッケージマネージャの導入状態を確認し、未導入時にインストールする | ファイル |
| [workflow-skill-creator](skills/workflow_skill_creator) | 完了したワークフローや対話手順を再利用可能なエージェントスキルへ蒸留・パッケージ化する | ファイル |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)
