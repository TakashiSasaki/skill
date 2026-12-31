# Codex で使うスキル集　生命科学データベース

[コレクション総目次](https://github.com/TakashiSasaki/skill/tree/catalog)　／　2026-12-31 00:35 UTC　／　44件

プラグイン `life-sciences-databases` のバージョン `0.1.5` で登録されていたスキルです。配布元のライセンス欄は「Proprietary」です。

対象はスキルの手順書、同梱資料、スクリプトです。アプリ本体、接続設定、ホストの認証情報は含みません。動作には対応する実行環境や接続先が必要な場合があります。

公開用の配布許諾を確認できなかったものは、所有者が手元で確認できるように暗号化しました。復号後も各配布元の利用条件を守ってください。

共通のスクリプトや資料を含め、スキルから参照できるように元の相対位置を保っています。

| 名前 | 何に使うか | 収録形式 |
|---|---|---|
| [alphafold-skill](#owner) | AlphaFoldのタンパク質構造予測の登録情報を調べる | 本人用・暗号化 |
| [bgee-skill](#owner) | Bgeeにある生物種や組織ごとの遺伝子発現情報を調べる | 本人用・暗号化 |
| [bindingdb-skill](#owner) | BindingDBで分子と標的の結合に関する登録情報を調べる | 本人用・暗号化 |
| [biobankjapan-phewas-skill](#owner) | BioBank Japanで遺伝的変異とさまざまな形質の関連を調べる | 本人用・暗号化 |
| [biostudies-arrayexpress-skill](#owner) | BioStudiesとArrayExpressの研究データを検索する | 本人用・暗号化 |
| [cbioportal-skill](#owner) | cBioPortalでがん研究の公開データと注釈を調べる | 本人用・暗号化 |
| [cellxgene-skill](#owner) | CELLxGENEの単一細胞データセットの概要を調べる | 本人用・暗号化 |
| [chebi-skill](#owner) | ChEBIで化学物質の情報や分類を調べる | 本人用・暗号化 |
| [chembl-skill](#owner) | ChEMBLで分子、生物活性や標的のデータを検索する | 本人用・暗号化 |
| [civic-skill](#owner) | CIViCでがん関連変異の解釈に関する登録情報を調べる | 本人用・暗号化 |
| [clinicaltrials-skill](#owner) | ClinicalTrials.govに登録された臨床試験を探す | 本人用・暗号化 |
| [clinvar-variation-skill](#owner) | ClinVarとNCBI Variationで変異の記録や解釈を調べる | 本人用・暗号化 |
| [efo-ontology-skill](#owner) | EFOの実験関連用語と階層関係を調べる | 本人用・暗号化 |
| [encode-skill](#owner) | ENCODEでゲノム機能に関する実験データの概要を調べる | 本人用・暗号化 |
| [ensembl-skill](#owner) | Ensemblでゲノムの注釈や遺伝子の識別子を調べる | 本人用・暗号化 |
| [epigraphdb-skill](#owner) | EpiGraphDBで疫学研究の関連情報や文献を探す | 本人用・暗号化 |
| [eqtl-catalogue-skill](#owner) | eQTL Catalogueで遺伝的変異と遺伝子発現の関連を調べる | 本人用・暗号化 |
| [eva-skill](#owner) | European Variation Archiveで変異の登録情報を調べる | 本人用・暗号化 |
| [finngen-phewas-skill](#owner) | FinnGenで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [genebass-gene-burden-skill](#owner) | Genebassで遺伝子単位にまとめた変異と形質の関連を調べる | 本人用・暗号化 |
| [gnomad-graphql-skill](#owner) | gnomADで集団ごとの変異頻度や遺伝子の情報を調べる | 本人用・暗号化 |
| [gtex-eqtl-skill](#owner) | GTExで組織ごとの遺伝的変異と発現の関連を調べる | 本人用・暗号化 |
| [gwas-catalog-skill](#owner) | GWAS Catalogでゲノムワイド関連解析の研究や報告を探す | 本人用・暗号化 |
| [human-protein-atlas-skill](#owner) | Human Protein Atlasで組織などにおける発現情報を調べる | 本人用・暗号化 |
| [ipd-skill](#owner) | IPDでHLAの対立遺伝子などの登録情報を調べる | 本人用・暗号化 |
| [metabolights-skill](#owner) | MetaboLightsで代謝物に関する研究データを探す | 本人用・暗号化 |
| [mgnify-skill](#owner) | MGnifyで微生物群集の研究やサンプルの概要を調べる | 本人用・暗号化 |
| [ncbi-clinicaltables-skill](#owner) | Clinical Tablesを使ってNCBI Geneのヒト遺伝子情報を調べる | 本人用・暗号化 |
| [ncbi-datasets-skill](#owner) | NCBI Datasetsでゲノムや生物分類の情報を調べる | 本人用・暗号化 |
| [ncbi-entrez-skill](#owner) | NCBI EntrezでPubMedなどの文献やデータベースを検索する | 本人用・暗号化 |
| [opentargets-skill](#owner) | Open Targetsで疾患、標的、医薬品の関連情報を調べる | 本人用・暗号化 |
| [pharmgkb-skill](#owner) | PharmGKBで薬物と遺伝的要因の関係を示す注釈を探す | 本人用・暗号化 |
| [pride-skill](#owner) | PRIDEでタンパク質の網羅的解析に関する研究を探す | 本人用・暗号化 |
| [proteomexchange-skill](#owner) | ProteomeXchangeでタンパク質の解析データを探す | 本人用・暗号化 |
| [pubchem-pug-skill](#owner) | PubChemで化合物の性質や登録情報を調べる | 本人用・暗号化 |
| [quickgo-skill](#owner) | QuickGOで遺伝子オントロジーの用語や注釈を調べる | 本人用・暗号化 |
| [rcsb-pdb-skill](#owner) | RCSB PDBでタンパク質などの立体構造の登録情報を調べる | 本人用・暗号化 |
| [reactome-skill](#owner) | Reactomeで生物学的な経路や関係する分子を調べる | 本人用・暗号化 |
| [rhea-skill](#owner) | Rheaで生化学反応とその識別子を調べる | 本人用・暗号化 |
| [rnacentral-skill](#owner) | RNAcentralでRNAの登録情報と他のデータベースとの対応を調べる | 本人用・暗号化 |
| [string-skill](#owner) | STRINGでタンパク質間の相互作用や関連ネットワークを調べる | 本人用・暗号化 |
| [tpmi-phewas-skill](#owner) | TPMIで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [ukb-topmed-phewas-skill](#owner) | UKB-TOPMedで遺伝的変異と多数の形質の関連を調べる | 本人用・暗号化 |
| [uniprot-skill](#owner) | UniProtのタンパク質データや注釈を検索する | 本人用・暗号化 |

[機械処理用の一覧](manifest.json)　／　[ファイルの検証用ハッシュ](SHA256SUMS)

<a id="owner"></a>

## 本人用ファイルを取り出す

Bash、age、tar、sha256sum を使います。

~~~sh
set -o pipefail
umask 077
sha256sum -c SHA256SUMS && mkdir ../restored-life-sciences-databases && age -d -i "$AGE_IDENTITY" skills.tar.gz.age | tar -xzf - -C ../restored-life-sciences-databases
~~~

秘密鍵のファイル名を環境変数 `AGE_IDENTITY` に指定し、ブランチのルートで実行します。チェックが失敗した場合は展開を中止してください。新しい作業場所に展開し、上書きやエージェントへの自動登録は行いません。復号したファイルを公開リポジトリにコミットしないでください。
