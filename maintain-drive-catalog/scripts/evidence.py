"""Conservative, explainable secondary classification. Reads only version-matched local text."""
from __future__ import annotations
import collections
import json
import re
import unicodedata
from copy import deepcopy
import body_store as store
from body_store import dumps,stamp,read_parts
import inventory
import local_fields as fields

VERSION='evidence-1.3'
MAX_CHARS=18000
DIGITAL={'doc','word','text'}
SHEETS={'sheet','excel'}
PAPERS={'pdf','image','word','doc'}
DECK={'ppt','slide'}
TECH={'code','data','text'}
BOUND=r'(?:^|\n)[^\n]{0,20}'
CASH=r'(?:合計|金額|お預|内税|外税|税抜|消費税|税込|小計|支払額|点数|円整|[¥￥][\d,]{2,}|[0-9,]{2,}円)'
JDATE=r'(?:20\d{2}|令和|平成|昭和)(?:年|[./-]|\d{1,2}年)'
DIALOG=r'(?m)^(?:#{1,6}\s*)?(?:user|assistant|ユーザ[ー]?|質問者|あなた|chatgpt|gemini|claude|回答者)(?:の発言|の質問|の回答| said)?(?:\s*[:：]|\s*$)'


def signal(kind,reason,pos='',strength='明示'):
    return dict(id=kind,position=pos,why=reason,strength=strength)


def normalize(x):
    return unicodedata.normalize('NFKC',x).casefold().replace('\r\n','\n').replace('\r','\n').replace('\u200b','')


def compact(x):
    return re.sub(r'[ \t　\u3000・·\u00a0]+','',x)


def paper_kind(txt,photo=False):
    """Require a title-like signal and supporting features. Billing status remains unknown."""
    if not txt.strip():return
    t=compact(txt);h=t[:480];body=t[:4100]
    if re.search(r'作成の?方法|記入例|書き方|請求書の発行方法|申請書の書き方|研究論文の|操作マニュアルの作成',h[:140]):
        return
    report_like=bool(re.search(r'ご提示|レポート|ファクトチェック|調査の概要|に関する分析|について解説|(?:記事|動画|会話)の要約|参考文献',h))
    financial=not report_like and bool(re.search(CASH,body)) and bool(re.search(r'(?:\d{2,}|税|¥|円)',body))
    if re.search(r'領収(?:書|証|金額|明細)|受領証',h) and financial and not re.search(r'領収(書|証)(の|を|は|が|について|発行方法)|領収証貼付',h):
        return signal('transaction02','冒頭に領収書・領収証の表記と金額または税額の記載')
    if re.search(r'給与(?:等|支給)?(?:支払)?明細|給料明細|給与支給|賞与明細',h) and re.search(r'支給|手当|控除|差引|給与|保険料',body[15:]):
        return signal('transaction08','給与・賞与の明細見出しと支給等の内訳')
    if re.search(r'支払調書',h) and re.search(r'支払金額|源泉徴収税額|支払を受ける',body):
        return signal('transaction09','支払調書の見出しと金額・徴収欄')
    if re.search(r'控除証明書',h) and re.search(r'保険|金額|年度|契約|円',body):
        return signal('cert02','控除証明書の表記と対象年度や契約等の欄')
    if re.search(r'(?:お?見積(?:書|金額|番号)|quotation\b|estimate\s*#)',h) and financial and re.search(r'単価|有効期限|数量|納期|御中|見積番号',body):
        return signal('transaction11','見積見出しと金額、期限または単価等の欄')
    if re.search(r'請求書|invoice(?:no|date|#|number)',h) and financial and re.search(r'請求金額|お?支払期限|振込先|御中|金額|請求日|請求番号|invoiceno|duedate',body) and not re.search(r'請求書(の|を|は|について|作成|送付)',h):
        return signal('transaction03','請求書の表題と請求額、宛先、期限等の帳票欄')
    if re.search(r'利用(?:代金|料金|分)?明細|ご請求明細|ご利用代金|ご利用料金のお知らせ',h) and financial:
        return signal('transaction04','利用・請求内訳の見出しと金額')
    if re.search(r'振込(?:受付|依頼書.*控|金受取書)|送金(?:完了|受付)|お振り込みを受け付け',h) and financial:
        return signal('transaction07','送金受付、控えの文言と金額。着金は未確認')
    if re.search(r'振込依頼書|払込取扱票|納付書|払込用紙',h) and re.search(r'金額|口座|期限|収納|円|加入者',body):
        return signal('transaction06','納付・振込の用紙名と金額欄等。支払いの有無は未確認')
    if not report_like and financial and re.search(r'小計|お預(?:り|かり)|預り|お釣|おつり|レシート',body) and re.search(r'(?:税込)?合計|お買上|お買い上げ',body) and re.search(r'レジ|税率|軽減税率|お釣|おつり|お預り|内税|外税|現金|点数',body) and re.search(r'\d{2,}|¥|円',body):
        return signal('transaction01','小計または預りと合計、レジ特有の会計欄を確認')
    for k,heading,elements,why in [
      ('procedure07',r'薬の説明書|お薬のご案内|お薬の説明|お薬について',r'服用|用法|効能|回分|用量','薬の説明見出しと用法等の欄'),
      ('record08',r'履歴書|職務経歴書',r'学歴|職歴|資格|職務内容|職務要約','経歴書の表題と学歴または職務等の欄'),
      ('record03',r'(申込書|申し込み書|申請書)(?:\n|$|\(|令和|平成|20\d\d|[^\n]{0,6}宛)',r'申請者|氏名|申込者|連絡先|印鑑|ふりがな|フリガナ','申請・申込書の表題と記入項目。提出状態は未確認'),
      ('record09',r'届出書|申告書',r'届出者|申告者|氏名|提出先|税務署長','届出・申告の表題と申告者等の欄'),
      ('record04',r'契約書|覚書',r'第1条|甲[、及乙]|契約期間|契約者|契約番号','契約の表題と条項や契約者等の欄。締結は未確認'),
      ('meeting01',r'議事録|議事要旨|会議記録|議事概要',r'出席|議題|審議|報告事項|協議|採決|決定事項','会議記録の見出しと出席者や審議項目'),
      ('meeting03',r'議事次第|会議次第|式次第|日程表',r'開会|閉会|議題|挨拶|開催|時刻|議事|日時','会議や式次第の表題と進行項目'),
      ('meeting02',r'委員会資料|会議資料|審議資料|配布資料',r'委員会|審議事項|報告事項|議題|協議事項','配布・審議資料の明示と会議の項目'),
      ('material01',r'シラバス|授業計画書|授業概要',r'到達目標|授業計画|成績評価|授業の目的|科目名','シラバス等の表題と授業計画・評価等の項目'),
      ('plan01',r'研究計画書|調査計画書|研究計画調書',r'研究目的|研究方法|研究期間|調査方法|研究課題','研究・調査計画書の見出しと目的や期間等の欄'),
      ('notice02',r'募集要項|開催のお知らせ|開催案内|開催要項|ご案内|講演会|シンポジウム',r'参加費|参加申込|募集期間|開催日時|参加無料|申込期限|開場|参加方法','催事・募集の表題と参加・申込に固有の語'),
      ('notice07',r'送付状|送付のご案内|送付について',r'同封|送付いたし|ご査収|下記の書類','送付状の表記と同封・送付の文言'),
      ('notice08',r'アンケート|ご協力のお願い',r'回答期限|回答をお願い|回答方法|ご回答|調査へのご協力','アンケート等の表題と回答依頼'),
      ('procedure03',r'取扱説明書|操作マニュアル|ユーザーズガイド|user(?:’|\x27)?s?manual|instructionmanual',r'安全|手順|ご使用|使い方|操作方法|ご利用|目次|safety|instructions','説明書の表題と使用上の注意・操作の項目'),
      ('procedure04',r'手引き|手続きガイド|利用の手引|記入要領',r'手続|記入|届出|必要書類|提出|申請','制度・記入の手引と手続きの項目'),
      ('pub03',r'パンフレット|ご紹介|施設案内|学校案内|大学案内|会社案内|学部案内',r'アクセス|お問い合わせ|所在地|施設概要|会社概要|連絡先|交通案内|沿革','紹介・案内の見出しとアクセスや概要等の案内欄'),
      ('pub07',r'広報誌|会報|ニューズレター|ニュースレター|広報[^\n]{1,8}(?:号|\d月)',r'発行|編集|巻頭|目次|第\d+号|vol\.','定期刊行物の見出しと号数または発行情報'),
      ('pub05',r'ガイドマップ|案内図|アクセスマップ|構内図',r'凡例|現在地|徒歩|バス|駐車場|出入口','案内図の見出しと地図・交通の語'),
      ('pub06',r'製品カタログ|商品カタログ|総合カタログ|製品一覧|商品一覧',r'型番|型式|価格|規格|品番|仕様','カタログ・一覧の見出しと製品情報欄'),
      ('notice04',r'保証書|保証規定|保証規約|利用規約',r'保証期間|保証内容|販売店|第1条|適用範囲','保証・利用条件の明示と期間または条項'),
    ]:
        if re.search(heading,h) and re.search(elements,body):
            if k=='notice02' and (re.search('受講票|参加証|総会議案|活動予定|事業計画|議事録|実施報告',h) or not re.search('日時|日程|会場|場所|申込|開催日|開催要項|募集期間',body)):continue
            if k in ('record03','record09','record04','record08','record05','procedure07') and report_like:continue
            if re.search(r'(?:とは|について解説|書き方|作成方法|を作る|を作成|の例|の読み方|入力例|の書き方|の要約|の概要)',h[:100]):continue
            return signal(k,why)
    if photo and re.search(r'(エラーが発生|問題が発生|接続できません|認証に失敗|access denied|fatal error|error code)',txt[:800]) and re.search(r'再試行|キャンセル|閉じる|詳細|リトライ|retry|cancel|設定|ok\b',txt[:1600]):
        return signal('screen03','エラー文と再試行・キャンセル等の操作欄')
    if re.search(r'(?:^|\n)(?:議題|審議事項|協議事項)',body) and re.search(r'(?:開会|閉会|報告事項)',body) and re.search('会議|委員会|総会',h):
        return signal('meeting03','会議名、議題と開閉会等の並び','', '複合')


def prose_kind(txt,fmt):
    """Differentiate an original academic work, an analysis, a summary and a preserved dialogue."""
    head=txt[:800]
    t=txt[:5500]
    dense=compact(t)
    front=dense[:800]
    first=front.split('\n')[0][:125]
    dialog=len(re.findall(DIALOG,t))
    mark=re.search(r'(?:元の?会話記録|発言者[：:]|ユーザー(?:の)?(?:発言|質問)|conversation transcript|assistant(?:の)?(?:発言|回答)|対話記録|会話の記録|会話履歴|発話者)',t)
    dialogue_summary=bool(re.search(r'(?:会話|対話|チャット|やりとり|やり取り|議論)(?:全体)?(?:の|を|内容の|に関する)?(?:要点|概要|要約|整理|まとめ|流れ|経緯|サマリー|振り返り|アーカイブ)|(?:会話|対話)(?:記録|ログ)?.{0,22}(?:要約|整理|要点)',front))
    dialog_arch=bool(mark and (dialog>=2 or re.search('未収録・未確認事項|提供された画像・ファイル一覧|保存上の不足|会話参加者|会話の流れ',dense)))
    video=bool(re.search(r'動画(?:全体|の(?:中で|解説|主な|全体|テーマ|内容|ポイント|要約|概要|リンク|構成|長さ|詳細|タイトル|趣旨|流れ)|解説|メタデータ|情報|概要|タイトル|要約)|(?:この|本|当該|された|提供の|対象の|以下の|いただいた)動画|youtube(?:動画|リンク|上の動画)|動画url',front))
    vsummary=bool(re.search(r'要約|内容のまとめ|タイムライン|解説ドキュメント|内容を(?:整理|解説|まとめ)|タイムスタンプ|セクション構成|タイムコード|動画概要|動画の概要|動画全体の内容|動画情報|動画の主な|動画のポイント',dense[:2800]))
    vtimeline=len(re.findall(r'(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d)',t))>=3 and bool(re.search(r'動画|youtu\.?be|再生時間|全体構成',t))
    verify=bool(re.search('ファクトチェック|事実検証|真偽検証|報道検証|事実確認(?:レポート|報告書)|情報の真偽|根拠の検証',front[:360]) and re.search('一次情報|一次資料|判定|証拠|根拠|検証結果|誤り|誤情報|検証対象|裏付け',dense))
    article=bool(re.search('記事(?:全体)?(?:の(?:要約|内容|論点|概要|ポイント|中で|要点|タイトル)|について|は|を要約|要約|全体)|対象記事|元記事|ニュース記事|ブログ記事|提供された記事|ご提示いただいた記事|提示された(?:url|リンク)|プレスリリースの',front))
    asummary=bool(re.search(r'記事(?:全体)?(?:内容)?(?:を|の|に関する)?(?:要約|要点|概要|まとめ|ポイント)|(?:要約|まとめ|整理).{0,15}(?:記事|プレスリリース)|(?:プレスリリース|元資料|報告書|文献|論文)(?:の|を)(?:要約|要点|まとめ)|論文要約',dense[:1500]))
    doc_summary=bool(re.search(r'(?:資料|記事|論文|文書|テキスト|プレスリリース|報告書|url)(?:の内容)?を.{0,25}(?:要約|要点|まとめ|整理)',front))
    archival=bool(re.search(r'(?:元の?会話|対象会話範囲|会話(?:の)?(?:記録|履歴|ログ|アーカイブ|部分保全)|対話ログ|ユーザーと(?:ai|アシスタント)|会話全体のドキュメント化)',front))
    manual_request=bool(re.search(r'(?:要約|まとめ|説明|調査|整理|解説|確認)(?:して|をお願い|を行って).{0,9}(?:ください|くれ|お願い|下さい)|(?:ご質問|ご依頼)の',front[:200]))
    denied_summary=bool(re.search(r'(?:アクセス|取得|提供|表示|閲覧|要約)(?:することが|は|が)?(?:できません|できず|できな)|could not be accessed|unable to access|cannot access|can.t access',front))
    if dialog>=3 or (dialog_arch and (dialog>=1 or re.search(r'発言者:|元の?会話記録|対話記録|会話履歴',t)) and not re.search('会話の要約のみ|会話の収録なし',t)):

        values=[signal('log01','本文で複数の発言者の記録または元会話の収録を確認')]
        if dialogue_summary and re.search('要約|概要|まとめ|要点',front):
            values.append(signal('clip03','会話の要点・要約の節も収録','要約部分'))
        return values
    # Prompts asking for a summary or a failed attempt are not summaries.
    if denied_summary and (manual_request or video or article or asummary or vsummary):return []
    request=bool(re.search(r'(?:まとめ|要約|整理|調査|解説|ドキュメント化)(?:して|て|をお願い|を行って|を作成して).{0,7}(?:ください|くれ|下さい|お願い)',front[:260]))
    if request and not (vtimeline or re.search(r'(?m)^(?:#+[ ]*)?(?:要約|記事の要点|動画の概要|結論|調査結果|回答|まとめ)[:\s]|(?:要約|整理|まとめ|調査)(?:しました|したものです)',t[40:])):return []
    if archival and re.search(r'要約|まとめ|概要|全体像|議論の流れ|会話から|要点|論点|決定事項|話題|質問への回答|保全',dense) and not re.search(r'利用手順|設定方法|コンピュータの会話履歴',first):
        return [signal('clip03','元の対話に対して要点・まとめ・経緯を記録')]
    if verify:return [signal('report01','検証記事の見出しと根拠・一次資料・判定等の語を確認')]
    if dialogue_summary and re.search(r'ユーザー|アシスタント|やり取り|質問|応答|話題|依頼|回答|会話の経緯|議論の流れ|議論の内容',dense):
        return [signal('clip03','対話の要約・経緯等の明示と発言や依頼に関する記述')]
    if re.search('動画概要[（(]記事概要|動画ではなく記事|動画ではありません|動画無し',front):video=False
    if video and (vsummary or vtimeline) and not re.search(r'(?:動画を要約する方法|要約ツール|動画の作成方法)',first):
        return [signal('clip01','動画を特定する表現と、要約・構成・時刻の手掛かり')]
    if vtimeline and re.search(r'タイムライン|タイムスタンプ|タイムコード|セクション構成|動画の内容|概要|全体構成|再生時間',dense):
        return [signal('clip01','映像に関する見出しと複数の再生時刻、構成の記述')]
    if (article and asummary or doc_summary or re.search('^(?:記事全体の要約|記事の要約|論文の?要約|記事要約)',front)) and not (manual_request and not re.search('記事(?:全体)?の要約[:\\n]|要約[:\\n]',dense)) and not re.search('比較分析|真偽検証|ファクトチェック',first):
        return [signal('clip02','記事や資料を対象とした要約、要点整理を明示')]
    if re.search(r'(?:^|\n)\\documentclass',txt) and re.search(r'\\(?:input|include)\{',txt) and re.search(r'\\begin\{document\}',txt):
        return [signal('paper03','LaTeXの親文書宣言と外部原稿の読み込みを確認')] if re.search(r'\\(?:author|abstract|bibliography|cite)\b|論文|研究',txt) else []
    if fmt=='code' and re.search(r'(?:^|\n)\\(?:section|chapter)\{',txt) and re.search(r'\\(?:cite|ref|label)\{',txt) and not re.search('documentclass',txt):
        return [signal('paper02','独立した節・章の組版記法と引用・相互参照')]
    if fmt not in DECK:
        abstract=bool(re.search(r'\babstract\b|概要\s*[:—-]|あらまし|要旨\s*[:\n]|抄録|\\begin\{abstract\}',t))
        sections=sum(bool(re.search(rule,txt)) for rule in [
            r'(?:^|\n|\d+\.\s*)(?:[ #\d.]{0,10})(?:はじめに|序論|緒言|研究背景|研究の背景|introduction\b)',
            r'実験方法|研究方法|提案手法|実験条件|被験者|対象と方法|手法の提案|我々は|participants\b|methods\b|methodology\b',
            r'実験結果|結果と考察|実験[と・]評価|本研究では|本論文では|本稿では|evaluation\b|our (?:method|results)|results and discussion',
            r'参考文献|引用文献|\breferences\b|\\bibliography\b|\\begin\{thebibliography\}'])
        scholarly=bool(re.search(r'\bdoi\s*:|doi\.org/10\.|keywords?\s*[:—-]|index terms|キーワード\s*[:、]|(?:学会|大学)(?:誌|論文誌|紀要|研究科|工学部)|\b(?:university|proceedings)\b|所属[:：]|\\author\{',t))
        if not re.search('要約|論文の紹介|記事の|この動画|提供された|論文解説|論文を解説|投稿アーカイブ|元会話|テンプレート|記入例|template|サンプル原稿|入力例|雛形|論文について|論文に関する|論文を紹介|論文の概要|調査記録|文献紹介|ユーザー|ご提示|論文の分析|論文の要点|この論文|論文に基づ|仕様解説',front) and (
            (abstract and scholarly and sections>=1) or (scholarly and sections>=3) or
            (fmt=='pdf' and abstract and sections>=2 and re.search('研究|実験|we propose|提案',t))):
            return [signal('paper01','抄録・学術誌や所属・研究の節構成から複数の学術的特徴が一致')]
    if re.search(r'(?:^|\n)(?:[^\n]{0,40})(?:比較表|比較分析|比較レポート|比較検討|比較調査|比較評価|比較項目)',front) and re.search('比較項目|差異|共通点|相違点|評価項目|メリット|デメリット|長所|短所|比較結果|選定基準|[|｜].+[|｜]',dense):
        return [signal('report02','比較を掲げる表題と、項目ごとの違いや比較表の記述')]
    if re.search(r'(?:ニュース|報道|出来事)(?:の)?(?:整理|まとめ|概要|ダイジェスト|ヘッドライン|一覧|要約)|主要(?:な)?ニュース|時系列で(?:まとめ|整理)',front) and re.search(r'発表|報道|発生|ニュース|[0-9]月[0-9]+日',dense):
        return [signal('news01','出来事や報道を整理する見出しと発表・時期等の記録')]
    if re.search(r'仕様書|製品仕様|技術仕様|datasheet\b|data sheet\b',head) and re.search('規格|定格|寸法|仕様項目|適用範囲|動作条件|電気的|特性|absolute maximum|specifications|pin configuration',t):
        return [signal('procedure01','仕様の表題と定格・規格・動作条件等の欄')]
    if re.search('シラバス|授業の計画|開講科目',front) and re.search('単位数|履修|授業計画|到達目標|成績評価',dense):
        return [signal('material01','授業計画を表す語と単位・履修・評価等の欄')]
    if re.search(r'(?:第\d+回|講義|演習|研修|教材|練習問題|講座)',front) and re.search(r'本日の内容|本日の目標|学習目標|練習問題|演習問題|到達目標|次回の予定|授業の流れ|講義内容|本日の講義|提出課題|演習課題',dense):
        return [signal('material02','講義や演習の見出しと、目標・練習問題・課題等の記載')]
    if fmt in DECK:
        if re.search(r'講習|講義|研修会|授業|講座|カリキュラム|演習|受講生',front) and re.search(r'(?:第[0-9一二三四五六七八九十]+回|目標|分間|演習|学習|課題|受講|学期|講習|履修|教諭|研修|教材)',dense[20:]) and len(re.findall('【スライド',txt))>=2:
            return [signal('material02','授業や講習の明示と複数の教材スライド','', '複合')]
        if re.search('自己紹介|活動紹介|研究室紹介',front) and re.search('所属|略歴|専門|趣味|出身|プロフィール|主な活動',dense):
            return [signal('talk02','紹介用スライドの表題と略歴・所属等の項目')]
        if re.search('本発表|発表内容|発表の[流目]|本講演|講演概要|発表者|プレゼンテーション|ご清聴|ご静聴|thank you for your attention',txt) and len(txt)>150:
            return [signal('talk01','スライド内に発表・講演の構成または聴衆への結びを確認')]
        if re.search('研究の?背景|研究目的|研究の目的|研究概要|提案手法',txt) and re.search('結果|考察|実験|手法|今後の課題|まとめ',txt) and re.search('スライド|\f',txt):
            return [signal('talk01','複数スライドに研究の背景や目的と手法・結果を確認','', '複合')]
        return []
    if re.search('事業報告書|実施報告書|活動報告書|成果報告書|調査報告書',first) and re.search('実施内容|実施期間|活動内容|事業概要|活動経過|報告者|実施日時|実施場所|開催概要',dense):
        return [signal('report04','報告書の表題と実施内容や経過等の見出し')]
    if re.search('障害報告書|障害発生報告|インシデント報告書',front) and re.search('影響範囲|発生日時|再発防止|根本原因|復旧',dense):
        return [signal('report03','障害の報告見出しと発生・影響・復旧の項目')]
    if fmt in DIGITAL|{'pdf','code'}:
        if re.search(r'手順書|設定手順|操作手順|インストール手順|導入手順|使い方ガイド|セットアップ手順|操作マニュアル',front) and re.search(r'手順[12]|ステップ[12]|クリック|選択します|実行します|起動します|step[12]',dense):
            return [signal('procedure03','操作・導入の表題と順を追った操作説明')]
        if re.search('用語集|専門用語一覧|glossary',front) and re.search('意味|読み方|解説|定義|definition',dense):
            return [signal('index06','用語一覧の表題と意味・読み方・定義の欄')]
        if re.search(r'ライセンス条項|permission is hereby granted|redistribution and use in source and binary forms|apache license|gnu (?:lesser |affero )?general public license',t[:1600]) and re.search(r'特許|copyright|warranty|利用条件|terms and conditions|配布',t):
            return [signal('procedure06','利用許諾条項の標準文言と著作権・免責等の節')]
    if fmt in DIGITAL and len(t)>420:
        if re.search('技術解説|技術白書|技術的(?:な)?解説|仕組みと原理|技術(?:の)?概要|技術に関する解説',front) and re.search('動作原理|原理|アーキテクチャ|実装|性能|構成要素|技術的|応用例',dense):
            return [signal('report05','技術解説の表題と原理・実装・性能等の説明')]
        if re.search('技術的背景|技術的詳細|動作原理|アーキテクチャ|内部構造|基本原理|の仕組み|技術的側面|実装方法',dense) and re.search('技術|仕組み|アーキテクチャ|プロトコル|メカニズム|アルゴリズム|実装|動作原理|技術動向',front[:170]) and re.search('解説|技術概要|構造|設計|目次|はじめに|応用|仕組み|実装|動作原理',dense) and not article:
            return [signal('report05','技術や仕組みを掲げる表題と動作原理・構造等の説明','', '複合')]
        if re.search('調査[・と、]?整理(?:資料|記録|メモ)|調査記録|調査ノート|調査メモ|調査資料|調査と整理|追加調査メモ|情報整理資料|収集資料|調査経過',front) and re.search('取得結果|未確認|出典|参照|取得元|提供され|調査範囲|参考文献|会話|取得でき|調査対象|調査方法|確認でき|情報源|資料一覧',dense):
            return [signal('report08','調査・収集の記録と、出典・確認範囲・取得結果等の記載')]
        if re.search('提供された画像・ファイル一覧|提供された資料一覧|提供資料一覧|資料の取得状況|提供された情報一覧|提供されたファイル一覧',dense) and re.search('未確認|情報源|参考文献|出典|参照情報|追加調査|確認できた|取得状況',dense) and re.search('キーワード|調査|整理|まとめ|記録|概要|情報の出所',front) and not re.search('事実検証|比較分析',first):
            return [signal('report08','収集した資料の一覧と、出典や未確認点を整理する構成','', '複合')]
        if re.search('(?:調査|背景|動向|事例|戦略|構造|影響|多角的|詳細|実態|徹底|技術|市場|定量|比較)(?:的な|的|に関する|の)?分析|分析(?:報告書|レポート|と考察)|に関する(?:分析|考察)|の背景と課題|に関する調査レポート|の考察|をめぐる考察',first) and re.search('概要|目次|結論|展望|課題|分析|考察',dense[150:]) and not manual_request:
            return [signal('report06','事例・動向等を分析する表題と、論旨を展開する節構成','', '複合')]
        if re.search('記事のトピック|記事概要|記事の主要なポイント|記事のポイント|ご提示いただいた記事|対象記事|元記事の',front) and re.search('トピック|概要|内容|整理|ポイント|要点|まとめ|以下に|要約',front) and not re.search('批判的観点|反論と|検証結果',dense):
            return [signal('clip02','特定記事を明示した見出しと主要トピックの記述','', '複合')]
        if re.search('記事|投稿|資料|論点|技術|背景|分析|考察',front) and '批判的観点' in dense and '論点別解説' in dense:
            return [signal('report06','論点別の解説と批判的検討の両方を確認')]
        cues=sum(bool(re.search(p,dense)) for p in [
            '論点別解説|論点整理|主要な論点|多角的考察|背景と経緯',
            '批判的観点|批判的考察|反対意見|限界と課題|懸念点|反論と',
            '今後の展望|結論と提言|課題と展望|総合的な考察|示唆|今後の課題',
            '分析レポート|考察レポート|詳細な分析|分析と考察|背景と分析|多角的分析|に関する考察',
            '参考文献|出典一覧|関連情報|参照情報'])
        if cues>=3 or (cues>=2 and re.search('論点整理|批判的考察|分析レポート|に関する考察|詳細な分析|分析と考察',first)):
            return [signal('report06','論点、批判的検討、分析や展望など複数の節が対応','', '複合')]
        if article and re.search(r'記事の(?:内容|要点)|記事は.{0,40}について|記事の主な',dense[:350]) and re.search(r'要点|まとめ|概要|要約|内容を整理',dense[:1500]) and not re.search('考察|批判的観点|ファクトチェック',dense):
            return [signal('clip02','特定記事の内容紹介と要点の見出し','', '複合')]
    if len(t.strip())>45 and len(t.strip())<3600:
        lines=[s for s in t.splitlines() if s.strip()]
        if len(lines)>=3 and len(re.findall(r'(?m)^[^\n]{0,45}https?://',t))>=max(3,len(lines)*.65) and not re.search('参考文献|引用文献|出典',front):
            return [signal('index03','複数行にわたって参照先URLを列挙')]
    return []


def structured_kind(text,fmt,meth):
    t=text[:5400]
    first=t[:800]
    dense=compact(first)
    if meth=='dialog-json':
        return [signal('log01','会話データの発言者・メッセージ構造を抽出')]
    if meth=='notebook':
        return [signal('program05','計算ノートのセルと出力の構造を抽出')]
    if meth=='zip-members':
        return []
    if (fmt in TECH or meth in ('csv','tsv','plain','md')) and len(re.findall(DIALOG,t))>=3:
        return [signal('log01','別々の発言者に対応する複数の発言欄を抽出')]
    if meth=='html':
        if re.search('セッション|著者|author author|session session',first) and re.search('発表者|講演番号|登壇者|講演概要|発表番号|講演者|著者索引',t):
            return [signal('index01','講演セッション・著者見出しと発表者または講演番号を確認')]
        if re.search(r'著者(?:別|名)?(?:索引|一覧)|発表者(?:索引|一覧)|講演(?:一覧|番号|プログラム)|セッション一覧|author index|session index|index of authors',first):
            return [signal('index01','表示内容に著者・セッション・講演の索引見出し')]
        if re.search(r'パッケージ|package |class |クラス|interface |インタフェース|継承|module ',first) and re.search(r'method summary|メソッドの概要|メソッドの詳細|constructor summary|コンストラクタの|extends |クラス階層|すべてのクラス|既知の|subclasses|parameters:|package summary|パッケージの使用|functions|関数詳解',t):
            return [signal('procedure02','プログラムのクラスやパッケージの見出しと仕様・メソッド欄')]
        if re.search(r'(?:table of contents|目次|index)',first) and re.search('セッション|発表者|author index|proceedings|講演番号',t):
            return [signal('index01','講演や掲載論文を案内する目次と発表者等の記載')]
    if meth=='bib' and re.search(r'@(article|book|misc|inproceedings|incollection)\s*\{',t) and re.search(r'(title|author|journal)\s*=',t):
        return [signal('dataset05','文献データの種別と著者・書名等の項目')]
    if fmt in SHEETS or meth in ('csv','tsv','large-prefix'):
        if re.search('出席|学籍番号|学生番号|受講者|学生id',dense) and re.search('得点|成績|評点|評定|小テスト|点数|採点',dense):
            return [signal('record07','学生・受講者等の識別欄と採点・評価欄の組み合わせ')]
        if re.search('氏名|名前|name[,\t]|連絡先',first) and re.search('電話番号|メールアドレス|e-?mail|所属|住所',first) and re.search('名簿|連絡先一覧|氏名|電話番号|事業所名',dense):
            return [signal('index04','氏名・事業所名と連絡先等の列を確認')]
        if re.search('収入|入金|借方',dense) and re.search('支出|出金|貸方',dense) and re.search('日付|摘要|残高|科目|年月日',dense):
            return [signal('dataset04','入出金・収支等の列と日付や摘要等の欄')]
        if re.search('予算(?:書|額|案)',dense) and re.search('項目|金額|費目|内訳|科目|決算|増減',dense):
            return [signal('plan05','予算を示す表題・列と金額や科目欄')]
        if re.search('見積書|請求書|領収書|支給明細|領収証|請求明細',dense):
            hit=paper_kind(t)
            if hit:return [hit]
        if re.search('実験|試行|被験者|刺激|視野|視角|識別率|反応時間|subject[_ -]?id|trial[_ -]?id',first) and re.search('試行|反応時間|刺激|被験者|検出|正答|条件|trial|平均|標準偏差|結果',first):
            if re.search('平均|標準偏差|分散|合計|集計|=average\\(|=stdev',t):
                return [signal('lab04','実験の条件・結果項目と集計欄または集計式')]
            if len(re.findall('試行|反応時間|刺激|被験者|検出|正答|条件|trial|結果|実験|視野|識別率',first))>=2:
                return [signal('lab03','試行・刺激・実験結果など複数の欄と表構造を確認')]
        if re.search('文献|論文名|著者|出版年|doi[,\\t]|資料名|記事タイトル|書誌',first) and re.search('出典|発行|雑誌|出版社|出版年|url|巻号|書名|タイトル|論文名',first):
            return [signal('dataset05','資料や著者を識別する欄と、書誌・出典等の欄')]
        if re.search('タイムスタンプ|timestamp|time\\s*[,\\t]|seqno|測定時刻|記録時刻|計測時刻|経過時間',first) and re.search('温度|測定|出力|電圧|電流|加速度|緯度|経度|センサー|latitude|longitude|accel|gyro|temperature|pressure|voltage|xaxis|lux|speed|_ms\\b',first) and len(t.splitlines())>=3:
            return [signal('dataset01','時系列・連番欄と測定値やセンサーを示す項目')]
        if re.search('通知タイトル|notification title|notification text|通知内容|通知元',first) and re.search('受信|通知日時|アプリ|application|package|received|timestamp',first):
            return [signal('log03','通知内容と受信日時や発信アプリの欄')]
        if re.search('端末|システム|プロセス|log level|severity|eventid|eventtype|メッセージ|エラーコード',first) and re.search('timestamp|time[,\\t]|イベント|記録日時|ログ日時',first):
            return [signal('log04','時刻と機器やイベント、動作メッセージの欄')]
        if re.search('集計表|集計結果|集計値|クロス集計',dense) and re.search('件数|合計|割合|平均|人数|対象数|度数',dense):
            return [signal('dataset02','集計の表題と件数や割合等の欄')]
        if re.search('比較表|比較項目|比較対象',dense) and re.search('機能|価格|評価|製品|仕様|価格差|メリット',dense):
            return [signal('report02','比較項目と複数の評価観点がある表')]
        if 'http' in t and len(re.findall(r'(?m)^[^\n]{0,125}https?://',t))>=4 and re.search('url|リンク|タイトル|ウェブサイト|サイト名|チャンネル名',first):
            return [signal('index03','URLやサイトの見出しと繰り返す参照先の行')]
    if fmt in TECH:
        if meth=='plain' and len(re.findall(r'(?m)^[\w.-]+[><=~!]{1,2}\d+\.\d+',t))>=4:
            return [signal('config01','パッケージと依存バージョンの一覧を確認')]
        if meth=='json':
            props=set(re.findall(r'"([\w$]{1,44})"\s*:',text))
            if len(props & {'configHash'.lower(),'lastoutput','quarantine','ingest','scan','receipts','planhash','batchid','resultfileid','operation','schema','policyid'})>=4 or {'files','path','bytes','created_utc'}<=props:
                return [signal('generated04','自動処理の構成・出力先・進行状態または取得ファイルの一覧を示すJSON項目')]
            if len(props & {'mean','median','std','min','max','mrr','lo','hi','accuracy','variance','n_samples','precision','recall'})>=4:
                return [signal('dataset02','複数の統計量または評価指標をまとめた構造化データ')]
        if meth in ('plain','log','json','csv','tsv') and (re.search(r'^(?:#\s*)?(?:a fatal error has been detected|exception in thread|traceback \(most recent call last\))',first) or len(re.findall(r'(?m)^(?:[^\n]{0,36})\b(?:debug|warn|warning|error|info|trace)\b',t))>=4):
            return [signal('log04','実行時エラーの標準書式または複数行の動作ログ')]
        if re.search(r'^(?:\s*synthetic data|.*?synthetic (?:test |training )?(?:data|sample))',first) and re.search(r'seed|random|example|batch|input|output',t):
            return [signal('lab02','合成・試験データの明示と入力等の構造')]
        if meth=='xml':
            if re.search(r'<(?:linearlayout|relativelayout|framelayout|androidx\.|textview|constraintlayout)',t) and re.search('android:layout_',t):
                return [signal('program02','画面要素のXMLタグと配置属性')]
            if re.search(r'<resources[>\s]',t) and re.search(r'<(?:string|plurals|string-array)\b',t):
                return [signal('filepart05','文字列リソースを定義するXML要素')]
            if re.search(r'<(?:project|classpath|build|manifest)[\s>]',t) and re.search('application|dependency|dependencies|classpathentry|buildconfig|android:|sourcefolder|buildcommand',t):
                return [signal('config01','プロジェクト定義と依存関係・ビルド項目の記述')]
            if re.search(r'<(?:settings|preferences|configuration|property|option|map)[>\s]',first) and re.search(r'<(?:entry|setting|option|property|int|boolean|preference)\s',t):
                return [signal('config03','設定のXML要素と値を保持する項目')]
        if meth=='json' and re.search(r'"\$schema"\s*:',first) and re.search(r'"(?:definitions|properties|type|items)"\s*:',t):
            return [signal('dataset03','JSONのスキーマと項目の定義')]
        if meth in ('plain','csv','tsv','large-prefix','json'):
            lines=[s.strip() for s in t.splitlines() if s.strip()][:50]
            nums=re.compile(r'[\d,\s.+eE\-;\[\]()]+')
            if len(lines)>=6 and sum(bool(nums.fullmatch(a) and re.search(r'\d',a)) for a in lines)>=len(lines)*.88:
                return [signal('dataset03','ほぼ全行が数値・区切りからなる配列。測定目的は未推定')]
    return []


def archive_kinds(meta,txt):
    members=meta.get('extra',{}).get('members',[])
    names=[str(v.get('name',v.get('path',''))).casefold() for v in members if not v.get('directory')]
    names=[n for n in names if n and not n.startswith('__macosx/')]
    if any('messages/inbox/' in a or a.endswith('conversations.json') or a.endswith('message_1.json') for a in names):
        return [signal('archive01','会話・メッセージ書き出し特有の書庫内パスを確認','書庫内の一覧')]
    if any(n.endswith('androidmanifest.xml') for n in names) and any(n.endswith('classes.dex') for n in names):
        return [signal('bundle01','マニフェストと実行部品を含むアプリのパッケージ構成','書庫内の一覧')]
    ext={n.split('.')[-1] for n in names if '.' in n}
    if len(names)>=2 and ext & set('jpg jpeg gif png bmp heic txt pdf tex bib xml html htm xls xlsx doc docx ppt pptx csv wav mp4 py md svg json jav java h c cpp eps ipynb'.split()) and not ext & {'exe','dll','msi','apk','class','dex','pkg','so','jar','com','db','sqlite'}:
        return [signal('bundle02','複数の資料・素材を収録した書庫の目次','書庫内の一覧','複合')]
    return []


def candidate(row,body,metadata=None):
    fmt=row['format_code'];method=row['extractor']
    text=normalize(body)
    tags=[]
    def tag(*opts):
        for opt in opts:
            if opt not in tags:tags.append(opt)
    marks=[]
    if method=='zip-members':
        tag('surface.15','basis.06','capture.13')
        marks=archive_kinds(metadata or {},text)
    elif fmt in SHEETS or method in ('csv','tsv'):
        if text.strip():tag('basis.05','surface.07')
    elif fmt in DECK:
        if text.strip():tag('basis.03','surface.08')
    elif method=='dialog-json':
        tag('basis.03','surface.10','origin.09')
    elif method=='notebook':tag('basis.03','surface.13')
    elif method=='image-ocr':
        if text.strip():tag('basis.04')
    elif method.startswith('pdf-'):
        if text.strip():tag('basis.04' if method=='pdf-ocr' else 'basis.03')
    elif text.strip():tag('basis.03')
    if row['extraction_state'] not in ('ok','partial','structure'):
        return [],[],('抽出文字なし' if row['extraction_state']=='empty' else '未取得・状態を個別確認')
    if row['source_modified']!=row['modified_utc'] or not row['source_modified']:
        return [],[],'更新日時を照合できず保留'
    if method!='zip-members' and not text.strip():
        return [],['basis.07'] if row['extraction_state']=='structure' else [],'構造のみ。本文での判定は保留'
    if method in ('image-ocr','pdf-ocr') and (len(re.sub(r'\s','',text))<12 or row['ocr_score'] is None or row['ocr_score']<45):
        return [],tags,'OCRの信頼度または文字量が不足。種類は保留'
    if method=='zip-members':
        pass
    elif method in ('zip-mismatch','unrecognized') or text.count('\ufffd')>max(6,len(text)//70):
        return [],tags,'形式・文字コードを要確認'
    elif fmt in {'pdf','image'}:
        for i,page in enumerate(text.split('\n\f\n')[:6],1):
            if not page.strip():continue
            if i!=1 and len(marks)==0 and fmt!='pdf':break
            hit=paper_kind(page,fmt=='image')
            if hit:
                if fmt=='pdf':
                    labels=(metadata or {}).get('locations',[])
                    hit['position']=labels[i-1] if len(labels)>=i else ''
                if not any(v['id']==hit['id'] for v in marks):marks.append(hit)
            if len(marks)>=3:break
            if i>=1 and not (method in ('pdf-ocr','pdf-mixed') or not page.strip()):break
        if not marks and fmt=='pdf':marks=prose_kind(text,fmt)
    else:
        marks=structured_kind(text,fmt,method)
        if not marks and fmt in {'word','doc'}:
            one=paper_kind(text)
            if one:marks=[one]
        if not marks and fmt not in SHEETS and method not in ('csv','tsv','json','xml','log','large-prefix'):
            marks=prose_kind(text,fmt)
    if row['ocr_score'] is not None and row['ocr_score']<60 and method in ('image-ocr','pdf-ocr'):
        marks=[a for a in marks if a['strength']=='明示']
    for mark in marks:
        kind=mark['id']
        if kind in ('log01','clip03'):tag('surface.10')
        if kind in ('clip01','clip02') and ('http://' in text or 'https://' in text):tag('origin.07')
        if kind in ('paper01','paper02','paper03','lab03','lab04','plan01'):tag('area.01')
        if kind in ('material01','material02','material03'):tag('area.02')
        if kind in ('program01','program02','program03','program04','program05'):tag('surface.13')
        if kind in ('dataset01','dataset03'):tag('surface.14')
    if len(marks)>=2 and fmt=='pdf' and len({m['position'] for m in marks})>1:tag('contents.10')
    if marks and marks[0]['id'].startswith('paper') and re.search(r'(?mi)^\s*(?:[\[\(【]?\s*(?:草稿|初稿|draft(?:\s+version)?|執筆中|未定稿)\s*[\]\)】]?\s*(?:$|[:：]))',text[:400]):
        tag('stage.04')
    return marks,tags,('／'.join(m['why'] for m in marks) or '抽出範囲で種類を特定できる組み合わせなし')


def inspect_one(d,row):
    method=row['extractor'];key=row['file_key'];rec=row['record_id']
    sample=''.join(read_parts(d,rec,'body',0,MAX_CHARS))
    detail=None
    if method.startswith('pdf-'):
        detail={'locations':[x[0] for x in d.execute("SELECT label FROM content_locations WHERE record_id=? ORDER BY seq LIMIT 6",(rec,))]}
    if method=='zip-members' and row['meta_chars']<=8_000_000:
        detail=json.loads(''.join(read_parts(d,rec,'details')))
    marks,tags,explanation=candidate(row,sample,detail)
    if row['chars']:
        explanation+='。判定材料は先頭最大'+format(min(MAX_CHARS,row['chars']),',')+'字'
    return marks,tags,explanation


def review_reason(row,offered):
    """Metadata cannot establish which purpose dominates a composite document."""
    if offered & {'clip02','clip03','report05','report06','report08','procedure01'}:
        return '要約、解説、検証、考察などが併存し得るため、主な役割は要確認'
    if 'transaction02' in offered and row['extractor'] in ('pdf-ocr','pdf-mixed','image-ocr'):
        return '領収欄と別の帳票を兼ねる可能性があり、原本の見出しを要確認'
    if 'dataset03' in offered and row['extractor'] in ('plain','large-prefix','csv','tsv','json'):
        return '数値や項目の構造だけでは計測値、集計表、設定を区別できない'
    if row['extractor'] in ('image-ocr','pdf-ocr') and (row['ocr_score'] or 0)<65:
        return '文字認識の確度を原本で要確認'
    return ''


def merge(row,prior,marks,tags,reason,roles):
    """Use additional wording as a proposal. Existing kinds, tags and all manual data survive."""
    updated=deepcopy(prior)
    prior_kinds={k['id'] for k in prior['kinds']}
    offered={s['id'] for s in marks}
    manual=bool(row['revision'] or row['data'] is not None)
    judged=row['initial_status'] in ('調査候補','内容なし','判定保留') or bool(row['sample_id'])
    conflict=bool(prior_kinds and offered and not prior_kinds.intersection(offered))
    if manual:return '本人編集を保護',None,row['status']
    if prior_kinds.intersection({'dataset01','lab03','lab04','dataset02','dataset04','dataset05'}) and offered=={'dataset03'}:
        conflict=False
    # A broad label and a specific role can both be true. Offer the latter without
    # overriding metadata. The same applies to a dialogue and its attached summary.
    compatible=(
        ('generated03',{'filepart05','program02'}),
        ('log01',{'clip03'}),
        ('clip03',{'log01'}),
    )
    if conflict and any(old in prior_kinds and offered<=more for old,more in compatible):
        return '併記候補',None,row['status']
    if conflict:return '要照合',None,row['status']
    if row['extraction_state'] not in ('ok','partial','structure'):
        return '取得保留',None,row['status']
    if row['source_modified']!=row['modified_utc'] or not row['source_modified']:
        return '取得保留',None,row['status']
    status=row['initial_status']
    choice=row['initial_status']=='未分類' or row['initial_status']=='タグのみ'
    if judged and offered and not prior_kinds:return '要照合',None,row['status']
    if marks and not prior_kinds and choice:
        if review_reason(row,offered):
            return '要照合',None,row['status']
        for s in marks:
            k=s['id']
            updated['kinds'].append({'id':k,'position':s['position']})
            if roles[k] not in updated['roles']:updated['roles'].append(roles[k])
        status='本文候補' if row['extractor']!='zip-members' else '構造候補'
        action='種別を補足'
    elif offered.intersection(prior_kinds):
        action='元候補と合致' if offered.issubset(prior_kinds) else '併記候補'
    elif tags:action='確認範囲のみ'
    else:action='種別保留'
    # Only add compatible descriptive tags. These reflect acquisition, not human confirmation.
    existing={(x['axis'],x['opt']) for x in prior['tags']}
    for opt in tags:
        axis=opt.split('.')[0]
        if (axis,opt) in existing:continue
        if axis in ('area','stage','origin','capture') and any(s[0]==axis for s in existing):continue
        if axis=='basis' and any(s[0]==axis and s[1] in ('basis.10','basis.11') for s in existing):continue
        updated['tags'].append({'axis':axis,'opt':opt,'position':'','value':''})
    if status=='未分類' and any(t['axis'] not in ('basis','review') for t in updated['tags']):
        status='タグのみ'
        if not marks:action='特徴を補足'
    return action,updated if updated!=prior or status!=row['initial_status'] else None,status


def evaluate(d,row,run,tokens,roles,marks,tags,reason):
    key=row['file_key'];rec=row['record_id']
    prior=fields.original(d,row)
    original=dict(initial_status=row['initial_status'],frozen=prior,
                  current_status=row['status'],revision=row['revision'],summary=row['summary'])
    if row['data']:original['user_revision']=row['revision']
    action,projection,status=merge(row,prior,marks,tags,reason,roles)
    proposed={m['id'] for m in marks}
    if action=='要照合' and not prior['kinds'] and proposed:
        note=review_reason(row,proposed)
        if note:reason+='。'+note
    if action=='種別を補足':
        for (raw,) in d.execute('''SELECT after_json FROM review_samples
                WHERE file_key=? AND record_id=? AND after_json IS NOT NULL''',(key,rec)):
            check=json.loads(raw)
            if isinstance(check,dict) and 'independent' in check and not proposed.intersection(check['independent']):
                action,projection,status='要照合',None,row['status']
                reason+='。別の読取りによる判定と一致せず、確定を保留'
                break
    decision=d.execute('''INSERT INTO classification_log(run_id,file_key,record_id,rule_set,action,kinds_json,
         tags_json,reason,prior_json,saved_utc) VALUES(?,?,?,?,?,?,?,?,?,?)''',
         (run,key,rec,VERSION,action,dumps(marks),dumps(tags),reason,dumps(original),stamp())).lastrowid
    d.execute('INSERT OR REPLACE INTO classification_latest VALUES(?,?,?)',(key,decision,action))
    if projection is not None:
        if not inventory.update_current(d,key,row,tokens,projection,status):raise ValueError('Concurrent local edit')
        d.execute('INSERT OR REPLACE INTO new_baselines VALUES(?,?,?,?,?)',(key,rec,status,reason,dumps(projection)))
    elif not row['revision'] and row['data'] is None:
        if d.execute('DELETE FROM new_baselines WHERE file_key=?',(key,)).rowcount:
            inventory.update_current(d,key,row,tokens,prior,row['initial_status'])
    return action


SELECT="""SELECT f.*,c.revision,c.status,c.data,s.record_id,r.chars,r.meta_chars,r.extractor,
 r.extraction_state,r.source_modified,r.ocr_score,r.scope
 FROM content_sources s JOIN content_records r USING(record_id,file_key)
 JOIN files f USING(file_key) JOIN current c USING(file_key)
 LEFT JOIN inventory_status v USING(file_key)
 WHERE coalesce(v.availability,'listed')='listed'"""


def assess(d,run,preview=True):
    tokens=fields.load_tokens(d)
    roles=dict(d.execute('SELECT kind,default_role FROM kinds'))
    stats=collections.Counter()
    d.execute('BEGIN IMMEDIATE')
    try:
        store.start_run(d,run,'Versioned automatic classification')
        todo=SELECT+''' AND NOT EXISTS(SELECT 1 FROM classification_log q
          WHERE q.file_key=s.file_key AND q.record_id=s.record_id AND q.rule_set=?)
          ORDER BY s.file_key'''
        for row in d.execute(todo,(VERSION,)):
            action=evaluate(d,row,run,tokens,roles,*inspect_one(d,row))
            stats[action]+=1
        if not preview:d.commit()
        return dict(decisions=dict(stats),assessed=sum(stats.values()),committed=not preview,version=VERSION)
    finally:
        if d.in_transaction:d.rollback()
