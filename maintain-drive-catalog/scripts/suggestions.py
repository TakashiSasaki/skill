"""ローカル台帳の資料種別候補。ファイルは開かず、未判定なら None。

根拠はすべて固定文。名前やディレクトリの値は返さない。
保存目的、作成者、人物の関係、処理状況、日付などは補完しない。
"""
from __future__ import annotations

import re
import unicodedata

Candidate = tuple[str, str] | None


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s or "").casefold().strip()


# 別の形式を示す明確な手掛かりがあれば、拡張子よりも保留を優先する。
_TEXT = {"doc", "word", "pdf", "text"}
_TABLE = {"sheet", "excel", "data"}
_DECK = {"ppt", "slide"}
_SHEET_OR_PAPER = _TABLE | {"pdf", "word", "doc"}
_PAPER = _TEXT | {"image"}
_PUBLICATION = _PAPER | _DECK
_SOURCE = {"code", "data", "other", "text"}
_IMAGE = {"image"}
_DRAWING = {"image", "pdf", "slide", "ppt"}
_BINARY = {"app", "other"}
_ARCHIVE = {"zip", "arch"}
_RESOURCE = re.compile(r"/res/(?:drawable|mipmap)(?:-[a-z0-9-]+)?/$")
_COMPILED_RESOURCE = re.compile(r"/(?:merged\.dir|merged_res|res|merged|packaged_res)/")
_EMOJI = re.compile(r"[a-f0-9]{2,6}(?:-[a-f0-9]{2,6}){0,15}\.(?:svg|png)")
_CODE_SUFFIX = frozenset(
    "py pyw java kt kts js jsx tsx c h cc cpp cxx hpp cs go rs php rb swift scala "
    "dart lua asm pas vb f for f90 f95 f03 f08 groovy vue pl jsp vbs".split()
)


def _vcs(name: str, folder: str) -> Candidate:
    # A loose Git object can hold either file contents or a tree, commit, etc.
    # A hexadecimal path alone cannot establish a specific kind.
    if "/.git/" in folder:
        if folder.endswith("/objects/pack/") and re.fullmatch(
            r"pack-(?:[a-f0-9]{40}|[a-f0-9]{64})\.(?:idx|pack|rev)", name
        ):
            return "history03", "Gitのパック保存先とパック・索引の命名規則が一致"
        if "/.git/refs/" in folder or "/.git/logs/refs/" in folder:
            return "history04", "Gitの参照先または参照の更新記録の格納先"
        if folder.endswith("/.git/"):
            if name in {"head", "packed-refs", "fetch_head", "orig_head", "merge_head"}:
                return "history04", "Gitの管理領域で参照先を表す標準名"
            if name == "config":
                return "config02", "Git管理領域の設定ファイル名"
        if folder.endswith("/.git/logs/") and name == "head":
            return "history04", "Gitの参照先の変更ログに固有の名前と階層"
    if "/.bzr/" in folder:
        if folder.endswith(("/repository/indices/", "/repository/packs/")) and re.fullmatch(
            r"[a-f0-9]{16,64}\.(?:pack|rix|iix|tix|six|cix)", name
        ):
            return "history03", "Bazaarの履歴格納先とパック・索引の形式が一致"
    if (folder.endswith("/.svn/text-base/") and name.endswith(".svn-base")) or (
        folder.endswith("/.svn/pristine/" + name[:2] + "/")
        and re.fullmatch(r"[a-f0-9]{40}\.svn-base", name)
    ):
        return "history01", "Subversionの管理階層と保存用コピーの拡張子が一致"
    if folder.endswith("/.svn/") and name in {"format", "entries", "wc.db"}:
        return "history04", "Subversionの管理領域で作業コピーの状態を表す標準名"
    if "/org.eclipse.core.resources/.history/" in folder and re.fullmatch(r"[a-f0-9]{16,64}", name):
        return "history01", "開発環境のローカル履歴に固有の保存先と識別子形式"
    return None


def _resource(name: str, folder: str, ext: str, fmt: str) -> Candidate:
    drawing_path = _RESOURCE.search(folder) or (
        "/build/" in folder and re.search(r"/drawable(?:-[a-z0-9-]+)?/$", folder)
    )
    if (fmt == "image" or (fmt in _SOURCE and ext == "xml")) and drawing_path:
        if re.match(r"(?:(?:abc_|stat_|sym_)?ic_|(?:abc_)?btn_|checkbox_|radio_|app_?icon[._]|launcher[._])", name):
            return "asset02", "アプリの画像資材フォルダと操作部品・アイコンの命名規則が一致"
    if fmt == "image":
        if "/twemoji/" in folder and _EMOJI.fullmatch(name):
            return "asset01", "絵文字配布用の階層と文字コード由来の画像名が一致"
        if "/palette-preview-" in folder and re.match(r"(?:progressbar|checkbox|radiobutton|seekbar|togglebutton)", name):
            return "asset02", "開発環境の画面部品集にあり、操作部品の標準名と一致"
        if folder.endswith("/.thumbnails/") or "/palette-preview-" in folder:
            return "asset03", "縮小画像または開発ツールのプレビュー専用フォルダ"
        return None
    if fmt not in _SOURCE or ext != "xml":
        return None
    if "/build/" in folder and _COMPILED_RESOURCE.search(folder) and re.search(
        r"/(?:values|layout|drawable|menu)(?:-[a-z0-9-]+)?/$", folder
    ):
        return "generated03", "ビルド後の統合リソース階層にある画面用の定義"
    if re.search(r"/res/layout(?:-[a-z0-9-]+)?/$", folder):
        return "program02", "アプリの画面配置用フォルダとレイアウト定義の形式が一致"
    if name == "strings.xml" and re.search(r"/res/values(?:-[a-z0-9-]+)?/$", folder):
        return "filepart05", "アプリの表示文言を定義する標準の階層とファイル名"
    return None


def _software(name: str, folder: str, ext: str, fmt: str, mime: str) -> Candidate:
    if ext in {"woff", "woff2", "ttf", "otf", "ttc", "eot", "fon"} or mime.startswith("font/"):
        return "font01", "文字描画用の書体データに固有の形式"
    if fmt in _BINARY:
        if ext in {"pyc", "pyo", "class", "dex"} or mime in {"application/x-python-code", "application/java-vm"}:
            return "generated01", "仮想マシン用のコンパイル済みコードに固有の形式"
        if ext == "exe" and re.search(r"(?:setup|installer|selfextract|sfx)", name):
            return None  # Executable or self-extracting package.
        if ext in {"exe", "dll", "pyd", "so", "dylib"} or mime in {
            "application/x-executable", "application/x-sharedlib", "application/x-dosexec"
        }:
            return "generated02", "実行ファイルまたは動的ライブラリに固有の形式"
        if ext in {"apk", "aab", "msi", "ipa", "deb"} or mime == "application/vnd.android.package-archive":
            return "bundle01", "アプリまたはソフトウェアの導入・配布パッケージの形式"
    if fmt not in _SOURCE:
        return None
    if ext in {"cer", "crt"} or mime in {"application/pkix-cert", "application/x-x509-ca-cert"}:
        return "cert01", "電子証明書を示す形式。有効性は未確認"
    if ext == "ipynb" or mime in {"application/vnd.google.colaboratory", "application/x-ipynb+json"}:
        return "program05", "対話型の計算ノートブックに固有の形式"
    if name in {".gitignore", ".gitattributes", ".gitmodules", ".bzrignore", ".hgignore"}:
        return "config02", "版管理の対象や属性を指定する標準ファイル名"
    if name in {
        ".classpath", ".project", ".editorconfig", "requirements.txt", "pyproject.toml",
        "pipfile", "pipfile.lock", "package-lock.json", "yarn.lock", "gradle.properties",
        "project.properties", "pom.xml", "tsconfig.json", "cargo.toml", "cargo.lock",
    } or (folder.endswith("/.settings/") and name.endswith(".prefs")):
        return "config01", "開発環境や依存パッケージを定義する標準ファイル名"
    if name in {"androidmanifest.xml", "web.config", "app.config"}:
        return "config03", "アプリの構成や動作を指定する標準ファイル名"
    if name in {"makefile", "gnumakefile", "cmakelists.txt", "gradlew", "gradlew.bat", "build.gradle",
                "build.gradle.kts", "build.sh", "build.bat", "setup.py", "dockerfile"} or (
        name in {"activate", "activate.ps1", "activate.bat", "deactivate.bat"} and folder.endswith(("/bin/", "/scripts/"))
    ):
        return "program04", "ビルドや開発環境の準備に使うスクリプトの標準名"
    if ext in {"css", "scss", "sass"} or mime == "text/css":
        return "program02", "表示スタイルを定義するスタイルシートの形式"
    if name.endswith((".designer.cs", ".designer.vb")) and not name.startswith(("resources.", "settings.")):
        return "program02", "フォームデザイナーの画面定義に使われる複合拡張子"
    if name in {"changelog", "changelog.txt", "changelog.md", "changelog.rst", "changelog.rst.txt"}:
        return "log05", "変更履歴をまとめる文書の標準ファイル名"
    if name in {"access.log", "error.log", "system.log", "debug.log", "logcat.txt", "install.log"}:
        return "log04", "システムやアプリの動作ログを示す標準名"
    if name in {"bookmarks.html", "bookmarks.htm"} or re.fullmatch(r"bookmarks[_-]\d{4}[-_]\d{1,2}[-_]\d{1,2}\.html", name):
        return "index03", "ブラウザのブックマーク書き出しに使われるファイル名と形式"
    if ext in _CODE_SUFFIX or (ext == "ts" and fmt == "code"):
        if "/twitter-archive/" in folder or folder.endswith(("/tweets_media/", "/direct_messages_media/")):
            if re.fullmatch(r"direct-messages(?:-group)?(?:-part\d+)?\.js", name):
                return "log01", "投稿データの書き出し先と会話履歴用の標準名が一致"
            # Archive exports often serialize user data in JavaScript files.
            if ext == "js":
                return None
        if re.search(r"(?:^test_|(?:[_.]test|[_.]spec|_test)\.[a-z0-9]+$)", name) or (
            folder.endswith(("/tests/", "/test/")) and re.search(r"(?:test.+|.+tests?)\.[a-z0-9]+$", name)
        ):
            return "program03", "検査用関数・クラスの命名規則とコードの形式が一致"
        if name == "__init__.py":
            return None  # A package marker need not contain any logic.
        return "program01", "プログラムやヘッダーのソースコードに固有の拡張子"
    return None


# 種別名は単なる部分一致では使わない。見出しまたは末尾の明示的な
# 資料名が必要。複数候補が競合したら、先頭の候補を勝手に採用しない。
_RULES = (
    (_PAPER, "transaction01", "レシート", "レシート|購入レシート"),
    (_PAPER, "transaction02", "領収書", "領収書|領収証|領収証書"),
    (_PAPER | _TABLE, "transaction03", "請求書", "請求書|invoice"),
    (_PAPER | _TABLE, "transaction04", "利用・請求明細", "利用明細|利用明細書|請求明細書|請求内訳書"),
    (_PAPER, "transaction06", "払込・納付用紙", "振込用紙|払込票|納付書|振込依頼書"),
    (_PAPER | _TABLE, "transaction11", "見積書", "見積書|見積り書|見積もり書"),
    (_PAPER, "business01", "名刺", "名刺|名刺画像"),
    (_SHEET_OR_PAPER, "dataset04", "帳簿", "家計簿|出納帳|収支台帳"),
    (_SHEET_OR_PAPER, "plan05", "予算書", "予算書|収支予算表|収支予算案"),
    (_SHEET_OR_PAPER, "record01", "点検票", "点検票|点検表|点検チェック表"),
    (_SHEET_OR_PAPER, "record02", "担当表", "担当表|分担表|体制表|役割分担表"),
    (_PAPER | _TABLE, "record03", "申込・申請用紙", "申込書|申込票|申請書|申し込み用紙"),
    (_PAPER, "record06", "回答票", "回答票|回答用紙|出欠票|出欠確認票"),
    (_TEXT, "contact02", "改修・変更依頼", "要望書|改修依頼書|修正依頼書|変更依頼書"),
    (_PAPER, "meeting01", "議事録", "議事録|議事要旨|議事要録|会議録|議事メモ|meeting minutes"),
    (_PUBLICATION, "meeting02", "会議用資料", "会議資料|審議資料|会議配布資料|会議配付資料"),
    (_PAPER, "meeting03", "会議の進行予定", "会議次第|議事次第|会議日程表|アジェンダ"),
    (_PAPER, "notice02", "募集・催事案内", "募集要項|開催案内|開催要項|参加募集チラシ"),
    (_PAPER, "notice05", "授業日程", "授業日程表|学事暦|学年暦"),
    (_PAPER, "notice07", "送付状", "送付状|添え状|添書"),
    (_TEXT, "plan01", "研究・調査計画", "研究計画書|調査計画書|実験計画書|研究提案書"),
    (_TEXT, "plan02", "要件・設計", "要件定義書|基本設計書|詳細設計書|設計案"),
    (_TEXT, "plan03", "活動計画", "実施計画書|活動計画書|事業計画書|事業計画案"),
    (_SHEET_OR_PAPER, "plan04", "人員配置計画", "人員配置表|シフト表|当番表"),
    (_PUBLICATION, "pub01", "催事の配布冊子", "大会プログラム|大会冊子|プログラム冊子"),
    (_PUBLICATION, "pub03", "紹介用の冊子", "パンフレット|紹介パンフ|リーフレット|案内冊子|brochure"),
    (_PAPER, "pub04", "掲載記事", "新聞記事|雑誌記事|掲載紙面"),
    (_PAPER, "pub05", "地図・案内図", "会場案内図|アクセスマップ|観光地図|ガイドマップ"),
    (_PUBLICATION, "pub06", "製品一覧", "製品カタログ|商品カタログ|総合カタログ"),
    (_PAPER, "pub07", "定期刊行物", "広報誌|広報紙|機関誌|ニュースレター"),
    (_TEXT, "clip01", "動画の要約", "動画要約|動画の要約|映像の要約|youtube要約|動画まとめ"),
    (_TEXT, "clip02", "記事・資料の要約", "記事要約|記事の要約|論文要約|論文の要約|資料の要約"),
    (_TEXT, "clip03", "対話の要約", "会話要約|対話の要約|チャット要約|会話のまとめ"),
    (_PAPER, "clip04", "切り抜き・抜粋", "切り抜き|新聞切抜き|本文抜粋|ウェブクリップ|webクリップ"),
    (_SHEET_OR_PAPER, "index01", "索引・発表一覧", "著者索引|講演索引|セッション一覧|発表一覧"),
    (_SHEET_OR_PAPER, "index02", "早見表", "早見表|コマンド一覧|寸法表|単位換算表"),
    (_SHEET_OR_PAPER, "index03", "リンク一覧", "ブックマーク一覧|リンク集|購読先一覧|購読リスト"),
    (_SHEET_OR_PAPER, "index05", "価格・献立表", "価格表|料金表|献立表|品書き"),
    (_SHEET_OR_PAPER, "index06", "用語一覧", "単語帳|用語一覧|単語一覧|用語集"),
    (_TEXT | _TABLE, "log01", "メッセージ履歴", "会話ログ|チャット履歴|会話履歴|トーク履歴|チャットログ"),
    (_TEXT, "log02", "発言の記録", "逐語録|発言録|発言記録|会議ログ"),
    (_TEXT | _TABLE, "log03", "通知履歴", "通知履歴|通知ログ"),
    (_TEXT | _TABLE, "log04", "動作ログ", "動作ログ|実行ログ|走行ログ|イベントログ"),
    (_TEXT | _TABLE, "log05", "作業履歴", "改訂履歴|更新履歴|作業履歴|作業記録"),
    (_TEXT, "note01", "構想メモ", "アイデアメモ|構想メモ|検討メモ"),
    (_TEXT, "note02", "技術・学習メモ", "技術メモ|勉強メモ|技術覚書|学習メモ"),
    (_TEXT, "note03", "用件のメモ", "備忘録|持ち物リスト|やることリスト"),
    (_TABLE, "dataset01", "測定データ", "測定データ|測定値一覧|性能測定表|計測データ"),
    (_TABLE, "dataset02", "集計表", "集計表|統計表|対照表"),
    (_TABLE, "dataset03", "数値・定義データ", "数値配列|データ項目定義|配列データ"),
    (_TABLE, "dataset05", "収集資料の一覧", "収集データ一覧|投稿管理表|収集資料一覧"),
    (_DRAWING, "lab01", "実験の刺激図", "実験用チャート|刺激図形|刺激図|視標配置図|実験刺激画像"),
    (_TABLE, "lab02", "テスト用入力", "テスト用配列|模擬入力データ|合成テストデータ"),
    (_TABLE, "lab03", "実験の結果・条件", "実験結果表|試行条件表|実験条件表|実験データ|実験結果"),
    (_TABLE, "lab04", "実験の集計", "実験結果集計|実験集計|実験用換算表|統計検定表"),
    (_TABLE, "lab05", "調査の検証記録", "判定根拠表|検証記録表|調査個票"),
    (_TEXT, "paper01", "学術原稿", "学術論文|論文原稿|論文本文|学会発表原稿|卒業論文|修士論文|博士論文"),
    (_TEXT, "paper03", "論文の統合原稿", "論文統合原稿|論文の統合ファイル|論文統合版"),
    (_TEXT | _TABLE, "report02", "比較調査", "比較調査報告書|仕様比較表|比較レポート"),
    (_TEXT, "report03", "障害・被害報告", "障害報告書|不具合報告書|被害報告書|原因分析書"),
    (_TEXT, "report04", "活動・経過報告", "活動報告書|事業報告書|進捗報告書|参加報告書|経過報告書"),
    (_TEXT, "report05", "技術解説", "技術白書|技術調査報告書|技術解説書"),
    (_TEXT, "report07", "監査報告", "監査報告書|監査実績報告"),
    (_TEXT, "material01", "授業計画", "シラバス|授業計画書|講義計画書|syllabus"),
    (_TEXT | _DECK, "material02", "講義・研修教材", "講義資料|講義スライド|講習テキスト|研修資料|授業教材"),
    (_TEXT, "script01", "進行台本", "司会台本|進行台本|進行シナリオ"),
    (_TEXT, "script02", "読み上げ原稿", "ナレーション原稿|スピーチ原稿|挨拶文"),
    (_DECK | {"pdf"}, "talk01", "発表用資料", "講演資料|発表スライド|発表資料|講演スライド|技術説明スライド"),
    (_DECK | {"pdf"}, "talk02", "紹介スライド", "自己紹介|自己紹介スライド|活動紹介スライド|団体紹介資料"),
    (_TEXT, "procedure01", "仕様・規格資料", "仕様書|規格書|製品仕様表|データシート|datasheet"),
    (_TEXT, "procedure02", "プログラムの参照資料", "apiリファレンス|関数リファレンス|api reference"),
    (_TEXT, "procedure03", "操作手順", "取扱説明書|操作手順書|操作マニュアル|設定ガイド|user manual"),
    (_TEXT, "procedure04", "手続きの手引き", "手続き要領|作業手引き|運用手引き|申請の手引き"),
    (_DRAWING, "procedure05", "回路図", "回路図|電気回路図|回路配線図|回路接続図"),
    (_IMAGE, "scene01", "人物を中心にした写真", "集合写真|人物写真"),
    (_IMAGE, "scene02", "行事の写真", "イベント写真|行事写真|会場写真"),
    (_IMAGE, "scene03", "景観・施設の写真", "風景写真|外観写真|内観写真"),
    (_IMAGE, "scene04", "物品・生物の写真", "料理写真|動物写真|植物写真|展示品写真"),
    (_IMAGE, "scene05", "設備・作業の写真", "作業写真|設備写真|配線写真|現況写真"),
    (_IMAGE, "screen01", "設定画面", "設定画面|プロパティ画面"),
    (_IMAGE, "screen02", "状態表示の画面", "進捗画面|測定結果画面|ステータス画面"),
    (_IMAGE, "screen03", "エラー表示", "エラー画面|警告画面"),
    (_IMAGE, "screen04", "操作画面", "編集画面|操作画面|セットアップ画面"),
    (_IMAGE, "screen05", "閲覧画面", "検索結果画面|商品ページ画面|会話画面"),
    (_DRAWING, "graphic01", "説明図・グラフ", "フロー図|フローチャート|構成図|模式図|折れ線グラフ|棒グラフ|相関図"),
    (_IMAGE, "graphic02", "ロゴ図案", "ロゴマーク|ロゴタイプ|シンボルマーク|logo"),
    (_PUBLICATION, "filepart01", "表紙・扉", "表紙|タイトルスライド|タイトルページ"),
    (_DRAWING, "filepart02", "挿入用図版", "挿図|補足図|挿入用図版"),
    ({"video"}, "filepart04", "発表用の映像", "発表用動画|発表用デモ映像|補足映像"),
    (_TEXT, "template01", "論文の書式見本", "論文テンプレート|投稿テンプレート|論文ひな型|投稿書式見本"),
    (_TEXT | _TABLE, "template04", "記入用ひな型", "記入ひな型|帳票様式|申請書ひな形|申込書ひな型"),
    (_ARCHIVE, "archive01", "会話のバックアップ", "会話バックアップ|トーク履歴バックアップ|メッセージのバックアップ|chat backup"),
    (_ARCHIVE, "archive02", "アプリのバックアップ", "アプリのバックアップ|アプリデータバックアップ"),
    (_ARCHIVE, "bundle02", "資料・素材の一括収録", "画像素材集|素材集|ログ一式|制作プロジェクト"),
    (_ARCHIVE, "meeting04", "会議資料一式", "会議資料一式|会議資料集"),
)


# Exact labels at the edges of a normalized title. Build the lookup once.
_LABELS = {
    label: (formats, kind, "ファイル名に" + cue + "を示す資料名があり、形式も一致")
    for formats, kind, cue, terms in _RULES
    for label in terms.split("|")
}
_LABEL = re.compile("|".join(map(re.escape, sorted(_LABELS, key=len, reverse=True))))
_END_NUMBER = re.compile(r"(?:v(?:er\.?)?)?[0-9]+(?:年|月|日|年度|版)?$")
_SEP = " ._-・:【】[]()「」–—"
_UNCERTAIN = re.compile(
    r"書き方|作り方|作成方法|について|使い方|解説記事|催促|未提出|発行依頼|発行方法|請求方法|例文|"
    r"サンプル|ダミー|記載例|記入例|書き出し方法|作成依頼|兼|と領収|依頼メール|とは[? ]|[?？]"
)


def _named(stem: str, fmt: str) -> Candidate:
    if not _LABEL.search(stem) or _UNCERTAIN.search(stem):
        return None
    subject = stem.strip(_SEP)
    while tail := _END_NUMBER.search(subject):
        subject = subject[:tail.start()].rstrip(_SEP)
    if not subject or len(subject) > 320:
        return None
    found = None
    for match in _LABEL.finditer(subject):
        label = match.group()
        formats, kind, reason = _LABELS[label]
        if fmt not in formats:
            return None
        a, b = match.span()
        if label.isascii() and a and subject[a - 1].isascii() and subject[a - 1].isalnum():
            return None
        if b < len(subject) and (a or subject[b] not in _SEP):
            return None
        if found is not None and found[0] != kind:
            return None
        found = kind, reason
    return found


def suggest(title: str, path: str, fmt: str, mime: str, size: int | None) -> Candidate:
    """Return a single provisional kind and static cue, never a verified classification."""
    if size is not None and size <= 0:
        return None
    name = _norm(title)
    if not name or len(name) > 512 or name.startswith(("~$", ".~lock.", "._")):
        return None
    mime = _norm(mime).split(";", 1)[0].strip()
    fmt = _norm(fmt)
    if fmt in {"folder", "link", "model", "audio"}:
        return None
    folder = "/" + _norm(path).replace(" / ", "/").strip("/") + "/"
    base, dot, ext = name.rpartition(".")
    if not dot:
        ext = ""
    if re.search(r"/(?:\.git|\.svn|\.bzr|\.hg|org\.eclipse\.core\.resources/\.history)/", folder):
        return _vcs(name, folder)
    if name.endswith((".tmp", ".part", ".crdownload", ".download", ".bak~", "~")):
        return None
    if fmt == "image" or ext == "xml":
        resource = _resource(name, folder, ext, fmt)
        if resource:
            return resource
    if fmt in _SOURCE or fmt in _BINARY:
        software = _software(name, folder, ext, fmt, mime)
        if software:
            return software
    # E-book containers can also hold article clippings.
    if ext in {"epub", "mobi", "azw3"} and re.search(r"(?:単行本|書籍本体|分冊本)$", base):
        return "book01", "書籍を示す資料名と電子書籍の形式が一致"
    if fmt == "zip" and re.fullmatch(r"takeout-\d{8}t\d{6}z-\d+(?:-\d+)?\.zip", name):
        return "bundle02", "データ一括書き出しに固有の分割書庫名と圧縮形式"
    if fmt == "image" and re.fullmatch(r"(?:stimulus|stim|刺激|視標)[_-]?[0-9]+", base) and re.search(
        r"/(?:実験刺激|実験用刺激|刺激画像|stimuli)/$", folder
    ):
        return "lab01", "実験刺激の画像用フォルダと刺激を表す連番名が一致"
    if fmt == "code" and ext in {"tex", "latex"}:
        if base in {"main", "master"} and re.search(r"/(?:論文原稿|学会原稿|論文本文|卒業論文|修士論文|博士論文)/$", folder):
            return "paper03", "論文原稿フォルダにあり、統合用の主ファイルを示す組版文書名"
        if re.fullmatch(r"(?:chapter|section|第)[_-]?\d+(?:章|節)?", base) and re.search(
            r"/(?:論文原稿|学会原稿|論文本文|卒業論文|修士論文|博士論文)/", folder
        ):
            return "paper02", "論文原稿の階層と章・節番号の付いた組版文書名が一致"
        return _named(base, "text")
    if fmt in {"other", "code", "app", "otherg"}:
        return None
    # Preserve dots in native document titles (e.g. dates that precede the label).
    stem = base if dot and base and re.fullmatch(r"[a-z][a-z0-9]{0,7}", ext) else name
    return _named(stem, fmt)
