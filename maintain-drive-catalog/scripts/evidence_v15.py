"""Conservative, explainable secondary classification (evidence-1.5). Reads only version-matched local text."""
from __future__ import annotations
import argparse
import collections
import json
import re
import unicodedata
from copy import deepcopy
from pathlib import Path
import body_store as store
from body_store import dumps, stamp, read_parts
import inventory
import local_fields as fields

VERSION = 'evidence-1.5'
MAX_CHARS = 18000
DIGITAL = {'doc', 'word', 'text'}
SHEETS = {'sheet', 'excel'}
PAPERS = {'pdf', 'image', 'word', 'doc'}
DECK = {'ppt', 'slide'}
TECH = {'code', 'data', 'text'}
BOUND = r'(?:^|\n)[^\n]{0,20}'
CASH = r'(?:合計|金額|お預|内税|外税|税抜|消費税|税込|小計|支払額|点数|円整|[¥￥][\d,]{2,}|[0-9,]{2,}円)'
EN_CURRENCY = r'(?:(?:us\$|ca\$|au\$|\$|€|£|¥|￥)\s*\d[\d,]*(?:\.\d{2})?|\b(?:usd|jpy|eur|gbp)\s*\d[\d,]*(?:\.\d{2})?|\d[\d,]+\.\d{2}\s*(?:usd|jpy|eur|gbp)\b)'
JDATE = r'(?:(?:19|20)\d{2}|令和\s*\d+|平成\s*\d+|昭和\s*\d+|r\s*\d+|h\s*\d+)\s*(?:[年./-]\s*\d{1,2}\s*[月./-]\s*\d{1,2}|年|\d{1,2}年)'
EXPLICIT_DATE_VAL = (
    r'(?:(?:19|20)\d{2}\s*[年./-]\s*\d{1,2}\s*[月./-]\s*\d{1,2}日?'
    r'|(?:令和|平成|昭和)\s*\d{1,2}\s*年\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?'
    r'|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+(?:19|20)\d{2}'
    r'|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(?:19|20)\d{2})'
)
INVOICE_REG_RE = re.compile(r'(?<![0-9a-z])t\d{13}(?!\d)')
DIALOG = r'(?m)^(?:#{1,6}\s*)?(?:user|assistant|ユーザ[ー]?|質問者|あなた|chatgpt|gemini|claude|回答者)(?:の発言|の質問|の回答| said)?(?:\s*[:：]|\s*$)'

HOWTO_GUARD = r'作成の?方法|記入例|書き方|請求書の発行方法|申請書の書き方|研究論文の|操作マニュアルの作成|how to write (?:an? )?(?:invoice|receipt)|invoice template|sample invoice'
REPORT_LIKE_RE = re.compile(
    r'ご提示|レポート|ファクトチェック|調査の概要|に関する分析|について解説|(?:記事|動画|会話)の要約|参考文献'
)
PUB_SCHOLARLY_GUARD_RE = re.compile(
    r'\babstract\b|参考文献|引用文献|doi\.org/10\.|arxiv:\s*\d{4}\.\d{4,5}'
)
VOUCHER_GUARD_RE = re.compile(
    r'領収[書証害畫]|請[求水]書|お?見積[書税]|給与(?:等|支給)?(?:支払)?明細|支払調書|納付書|振込依頼書|\b(?:tax\s+)?invoice\b|\bpayment\s+receipt\b'
)
PAPER_COMMENTARY_GUARD_RE = re.compile(
    r'要約|論文の紹介|記事の|この動画|提供された|論文解説|論文を解説|投稿アーカイブ|元会話'
    r'|テンプレート|記入例|template|サンプル原稿|入力例|雛形|論文について|論文に関する'
    r'|論文を紹介|論文の概要|調査記録|文献紹介|ユーザー|ご提示|論文の分析|論文の要点'
    r'|この論文|論文に基づ|仕様解説'
)
PUB_ID_RE = re.compile(
    r'doi\.org/10\.|\bdoi\s*:\s*10\.|arxiv:\s*\d{4}\.\d{4,5}'
    r'|issn\s*[:：]?\s*\d{4}-?\d{3}[\dx]'
    r'|proceedings\s+of\b|transactions\s+on\b'
    r'|©\s*(?:19|20)\d{2}\s*(?:ieee|acm|springer|elsevier|wiley|nature|aaai|acl|ipsj|ieice|the\s+authors?)'
    r'|vol\.\s*\d+[^\n]{0,40}pp\.\s*\d+'
)
DRAFT_RE = re.compile(
    r'(?mi)(?:^|[\[\(【\s])(?:草稿|初稿|未定稿|執筆中|査読前|投稿前|draft(?:\s+version)?|working\s+paper|pre-?submission\s+manuscript)(?:[\]\)】\s:：]|$)'
)
OBSOLETE_RE = re.compile(
    r'(?mi)(?:^|[\[\(【\s])(?:旧版|廃止版|obsolete|superseded|deprecated\s+version)(?:[\]\)】\s:：]|$)'
)

SUMMARY_KINDS = {'clip01', 'clip02', 'clip03'}
ANALYSIS_KINDS = {'report01', 'report02', 'report05', 'report06', 'report08'}
COMPOSITE_PROSE_KINDS = {'clip02', 'clip03', 'report05', 'report06', 'report08', 'procedure01'}


def signal(kind, reason, pos='', strength='明示', **extra):
    d = dict(id=kind, position=pos, why=reason, strength=strength)
    if extra:
        d.update(extra)
    return d


def normalize(x):
    return unicodedata.normalize('NFKC', x).casefold().replace('\r\n', '\n').replace('\r', '\n').replace('\u200b', '')


def compact(x):
    return re.sub(r'[ \t　\u3000・·\u00a0]+', '', x)


def _heading_match(pattern, h_strict, h_ext):
    """Match pattern in strict top-480 window, or as a standalone/line-start cue in 480..1800."""
    if re.search(pattern, h_strict):
        return True
    if len(h_ext) > len(h_strict):
        tail = h_ext[len(h_strict):]
        return bool(re.search(r'(?:^|\n)[^\n]{0,18}(?:' + pattern + r')', tail))
    return False


def _has_invoice_reg(t_compact):
    return bool(INVOICE_REG_RE.search(t_compact)) and bool(
        re.search(r'登録番号|適格請求書|消費税|対象額|8%|10%|税込|税抜|合計|金額', t_compact)
    )


def _english_voucher(txt, report_like):
    """Deterministic English voucher rules. Payment/settlement status remains strictly unknown."""
    if report_like:
        return None
    head = txt[:1800]
    body = txt[:4500]
    if re.search(HOWTO_GUARD, head[:240]):
        return None
    has_amt = bool(re.search(EN_CURRENCY, body))
    if not has_amt:
        return None
    if (
        re.search(r'\b(?:tax\s+|commercial\s+)?invoice\b', head)
        and re.search(r'\b(?:invoice\s*(?:no|#|number|date|id)|bill\s*to|amount\s*due|due\s*date|remit\s*to|subtotal|balance\s*due)\b', body)
        and not re.search(r'\b(?:how\s+to|about\s+the\s+invoice|invoice\s+template)\b', head[:240])
    ):
        return signal('transaction03', '英語の請求書表題と請求番号・期限・通貨金額の記載（支払状況は未確認）')
    if (
        re.search(r'\b(?:payment\s+|sales\s+|official\s+)?receipt\b', head)
        and re.search(r'\b(?:amount\s*paid|paid\s*(?:on|by|date)|receipt\s*(?:#|no|number|date)|payment\s*method|total\s*(?:paid|amount)?)\b', body)
        and not re.search(r'\b(?:how\s+to|receipt\s+policy|receipt\s+template)\b', head[:240])
    ):
        return signal('transaction02', '英語の領収書表題と金額・領収項目の記載（精算状況は未確認）')
    if (
        re.search(r'\b(?:billing|account|credit\s*card|card)\s+statement\b', head)
        and re.search(r'\b(?:statement\s*(?:period|date)|charges|previous\s*balance|new\s*balance|total\s*(?:charges|due)|transactions)\b', body)
    ):
        return signal('transaction04', '英語の請求・利用明細表題と期間・明細金額の記載')
    if (
        re.search(r'\b(?:quotation|price\s*estimate|cost\s*estimate|quote\s*(?:#|no|number))\b', head)
        and re.search(r'\b(?:valid\s*until|unit\s*price|qty|quantity|subtotal|total|expires?)\b', body)
    ):
        return signal('transaction11', '英語の見積書表題と単価・数量・通貨金額の記載')
    return None


def _brochure_kind(txt, t_compact, h_ext, report_like):
    """Structure and density based detector for flyers, brochures, event booklets, and catalogs."""
    if report_like or len(t_compact) < 120:
        return None
    sample_raw = txt[:4000] + ('\n' + txt[-1200:] if len(txt) > 4000 else '')
    sample_c = compact(sample_raw)
    if PUB_SCHOLARLY_GUARD_RE.search(sample_raw[:2500]) or VOUCHER_GUARD_RE.search(h_ext):
        return None
    lines = [s.strip() for s in txt[:4000].splitlines() if s.strip()]
    short_ratio = (sum(len(s) <= 28 for s in lines) / len(lines)) if lines else 0.0
    contact_cues = sum(bool(re.search(p, sample_raw)) for p in [
        r'\btel\b|電話|☎|0\d{1,4}-\d{1,4}-\d{3,4}',
        r'\bfax\b|ファックス|ファクス',
        r'営業時間|開館時間|受付時間|定休日|休館日',
        r'アクセス|徒歩\s*\d+\s*分|最寄[り]?駅|交通案内',
        r'お問い合わせ|お問合せ|問い合わせ先|お申し込み・お問い合わせ',
        r'https?://|www\.',
    ])
    # pub01: event/conference booklet
    event_cues = sum(bool(re.search(p, sample_c)) for p in [
        r'プログラム|タイムテーブル',
        r'会場案内|会場マップ|フロアマップ',
        r'基調講演|特別講演|招待講演',
        r'セッション|分科会|ポスター発表|口頭発表',
        r'協賛|後援|主催',
        r'展示案内|企業展示|ブース',
    ])
    time_marks = len(re.findall(r'(?<!\d)\d{1,2}:\d{2}(?!\d)', txt[:4500]))
    if event_cues >= 3 and time_marks >= 3 and len(t_compact) >= 250:
        return signal('pub01', '催事・大会のプログラム、会場案内、複数時刻等の冊子構成', '', '複合')
    # pub02: promotional flyer / campaign notice
    promo_cues = sum(bool(re.search(p, sample_c)) for p in [
        r'キャンペーン|セール',
        r'割引|\d+%off|\d+％off|半額',
        r'クーポン|特典|プレゼント',
        r'期間限定|今だけ|先着\d+',
        r'無料体験|入会金無料|特別価格|お得',
    ])
    if promo_cues >= 2 and (contact_cues >= 1 or re.search(r'[¥￥]\d|\d+円|期間', sample_c)) and (short_ratio >= 0.45 or contact_cues >= 2):
        return signal('pub02', '割引・キャンペーン等の販促表現と連絡先・短行構成', '', '複合')
    # pub06: product catalog / spec list without explicit "製品カタログ" heading
    cat_types = sum(bool(re.search(p, sample_c)) for p in [
        r'型番|品番|型式|商品コード',
        r'規格|寸法|サイズ|重量',
        r'定価|標準価格|希望小売価格|税込価格|本体価格',
        r'janコード|仕様一覧|ラインナップ',
    ])
    cat_hits = len(re.findall(r'型番|品番|型式|商品コード|定価|標準価格|希望小売価格|税込価格|本体価格|janコード', sample_c))
    if cat_types >= 2 and cat_hits >= 4 and re.search(r'[¥￥]\d[\d,]*|[\d,]+円', sample_c):
        return signal('pub06', '型番・規格・価格欄の反復出現から商品カタログ構成を確認', '', '複合')
    # pub03: institutional / facility / service brochure
    brochure_cues = sum(bool(re.search(p, sample_c)) for p in [
        r'施設概要|会社概要|法人概要|学校概要|大学概要',
        r'沿革|理念|ごあいさつ|ご挨拶',
        r'コース紹介|学部紹介|学科紹介|プログラム紹介|サービス案内|ご利用案内|館内案内|事業内容',
        r'特長|特徴|ポイント|魅力',
        r'入館料|利用料金|料金案内|アクセス|交通案内',
    ])
    if contact_cues >= 2 and brochure_cues >= 2 and len(lines) >= 6:
        return signal('pub03', '概要・紹介項目と複数の連絡先・アクセス案内ブロックを確認', '', '複合')
    return None


def paper_kind(txt, photo=False, extended_heading=True, allow_brochure=True):
    """Require a title-like signal and supporting features. Billing status remains unknown."""
    if not txt.strip():
        return None
    t = compact(txt)
    h = t[:480]
    h_ext = t[:1800] if extended_heading else h
    body = t[:4500]
    tail = t[-1200:] if len(t) > 4500 else ''
    body_plus_tail = body + '\n' + tail if tail else body
    if re.search(HOWTO_GUARD, h[:160]):
        return None
    report_like = bool(REPORT_LIKE_RE.search(h)) or (
        bool(REPORT_LIKE_RE.search(h_ext)) and not _has_invoice_reg(body)
    )
    has_inv_reg = _has_invoice_reg(body)
    financial = not report_like and (
        (bool(re.search(CASH, body)) and bool(re.search(r'(?:\d{2,}|税|¥|￥|円)', body)))
        or has_inv_reg
    )

    # Japanese vouchers (with OCR tolerance + expanded 1800-char heading window + T\d{13} support)
    if (
        _heading_match(r'領収(?:[書証害畫]|金額|明細)|受領[書証]', h, h_ext)
        and financial
        and not re.search(r'領収(?:[書証])(?:の|を|は|が|について|発行方法)|領収証貼付', h)
    ):
        has_date_or_reg = bool(re.search(JDATE, body)) or has_inv_reg
        mixed_voucher = bool(re.search(r'請[求水]書|納付書|払込取扱票|お?見[積税]書', h_ext))
        why = '冒頭〜見出し域に領収書・領収証の表記と金額または税額の記載'
        if has_inv_reg:
            why += '（適格請求書登録番号あり）'
        return signal('transaction02', why, strong_receipt=(has_date_or_reg and not mixed_voucher))

    if _heading_match(r'給与(?:等|支給)?(?:支払)?明細|給料明細|給与支給|賞与明細', h, h_ext) and re.search(r'支給|手当|控除|差引|給与|保険料', body[15:]):
        return signal('transaction08', '給与・賞与の明細見出しと支給等の内訳')

    if _heading_match(r'支払調書', h, h_ext) and re.search(r'支払金額|源泉徴収税額|支払を受ける', body):
        return signal('transaction09', '支払調書の見出しと金額・徴収欄')

    if _heading_match(r'控除証明書', h, h_ext) and re.search(r'保険|金額|年度|契約|円', body):
        return signal('cert02', '控除証明書の表記と対象年度や契約等の欄')

    if (
        _heading_match(r'(?:お?御?見[積税](?:書|金額|番号)|quotation\b|estimate\s*#)', h, h_ext)
        and financial
        and re.search(r'単価|有効期限|数量|納期|御中|見積番号|小計|合計', body)
    ):
        return signal('transaction11', '見積見出しと金額、期限または単価等の欄')

    if (
        _heading_match(r'請[求水]書|invoice(?:no|date|#|number)', h, h_ext)
        and financial
        and re.search(r'請求金額|お?支払期限|振込先|御中|金額|請求日|請求番号|登録番号|invoiceno|duedate', body)
        and not re.search(r'請求書(?:の|を|は|が|について|作成|送付)', h)
    ):
        why = '請求書の表題と請求額、宛先、期限等の帳票欄'
        if has_inv_reg:
            why += '（適格請求書登録番号あり）'
        return signal('transaction03', why)

    if _heading_match(r'(?:ご)?利用(?:代金|料金|分)?明細(?:書)?|ご請求明細|ご利用代金|ご利用料金のお知らせ|請求内訳|料金内訳|カード利用明細', h, h_ext) and financial:
        return signal('transaction04', '利用・請求内訳の見出しと金額')

    if _heading_match(r'振込(?:受付|依頼書.*控|金受取書)|送金(?:完了|受付)|お振り込みを受け付け', h, h_ext) and financial:
        return signal('transaction07', '送金受付、控えの文言と金額。着金は未確認')

    if _heading_match(r'振込依頼書|払込取扱票|納付書|払込用紙', h, h_ext) and re.search(r'金額|口座|期限|収納|円|加入者', body):
        return signal('transaction06', '納付・振込の用紙名と金額欄等。支払いの有無は未確認')

    if (
        not report_like
        and financial
        and re.search(r'小計|お預(?:り|かり)|預り|お釣|おつり|レシート', body)
        and re.search(r'(?:税込)?合計|お買上|お買い上げ', body)
        and (re.search(r'レジ|税率|軽減税率|お釣|おつり|お預り|内税|外税|現金|点数', body) or has_inv_reg)
        and re.search(r'\d{2,}|¥|￥|円', body)
    ):
        return signal('transaction01', '小計または預りと合計、レジ特有の会計欄を確認')

    # T\d{13} invoice registration anchor fallback when voucher cue appears anywhere in h_ext
    if has_inv_reg and not report_like:
        if re.search(r'領収(?:[書証]|金額)', h_ext) and not re.search(r'領収[書証](?:の|を|は|について)', h):
            return signal('transaction02', '適格請求書登録番号と領収表記・金額欄を確認', strong_receipt=True)
        if re.search(r'請求(?:書|金額|明細)', h_ext) and not re.search(r'請求書(?:の|を|は|について)', h):
            return signal('transaction03', '適格請求書登録番号と請求表記・金額欄を確認')
        if re.search(r'利用明細|ご利用明細|お買上|小計', h_ext):
            return signal('transaction04', '適格請求書登録番号と利用明細・金額欄を確認')

    # English vouchers
    en_hit = _english_voucher(txt, report_like)
    if en_hit:
        return en_hit

    for k, heading, elements, why in [
        ('procedure07', r'薬の説明書|お薬のご案内|お薬の説明|お薬について', r'服用|用法|効能|回分|用量', '薬の説明見出しと用法等の欄'),
        ('record08', r'履歴書|職務経歴書', r'学歴|職歴|資格|職務内容|職務要約', '経歴書の表題と学歴または職務等の欄'),
        ('record03', r'(申込書|申し込み書|申請書)(?:\n|$|\(|令和|平成|20\d\d|[^\n]{0,6}宛)', r'申請者|氏名|申込者|連絡先|印鑑|ふりがな|フリガナ', '申請・申込書の表題と記入項目。提出状態は未確認'),
        ('record09', r'届出書|申告書', r'届出者|申告者|氏名|提出先|税務署長', '届出・申告の表題と申告者等の欄'),
        ('record04', r'契約書|覚書', r'第1条|甲[、及乙]|契約期間|契約者|契約番号', '契約の表題と条項や契約者等の欄。締結は未確認'),
        ('meeting01', r'議事録|議事要旨|会議記録|議事概要', r'出席|議題|審議|報告事項|協議|採決|決定事項', '会議記録の見出しと出席者や審議項目'),
        ('meeting03', r'議事次第|会議次第|式次第|日程表', r'開会|閉会|議題|挨拶|開催|時刻|議事|日時', '会議や式次第の表題と進行項目'),
        ('meeting02', r'委員会資料|会議資料|審議資料|配布資料', r'委員会|審議事項|報告事項|議題|協議事項', '配布・審議資料の明示と会議の項目'),
        ('material01', r'シラバス|授業計画書|授業概要', r'到達目標|授業計画|成績評価|授業の目的|科目名', 'シラバス等の表題と授業計画・評価等の項目'),
        ('plan01', r'研究計画書|調査計画書|研究計画調書', r'研究目的|研究方法|研究期間|調査方法|研究課題', '研究・調査計画書の見出しと目的や期間等の欄'),
        ('notice02', r'募集要項|開催のお知らせ|開催案内|開催要項|ご案内|講演会|シンポジウム', r'参加費|参加申込|募集期間|開催日時|参加無料|申込期限|開場|参加方法', '催事・募集の表題と参加・申込に固有の語'),
        ('notice07', r'送付状|送付のご案内|送付について', r'同封|送付いたし|ご査収|下記の書類', '送付状の表記と同封・送付の文言'),
        ('notice08', r'アンケート|ご協力のお願い', r'回答期限|回答をお願い|回答方法|ご回答|調査へのご協力', 'アンケート等の表題と回答依頼'),
        ('procedure03', r'取扱説明書|操作マニュアル|ユーザーズガイド|user(?:’|\x27)?s?manual|instructionmanual', r'安全|手順|ご使用|使い方|操作方法|ご利用|目次|safety|instructions', '説明書の表題と使用上の注意・操作の項目'),
        ('procedure04', r'手引き|手続きガイド|利用の手引|記入要領', r'手続|記入|届出|必要書類|提出|申請', '制度・記入の手引と手続きの項目'),
        ('pub03', r'パンフレット|ご紹介|施設案内|学校案内|大学案内|会社案内|学部案内', r'アクセス|お問い合わせ|所在地|施設概要|会社概要|連絡先|交通案内|沿革|tel|営業時間', '紹介・案内の見出しとアクセスや概要等の案内欄'),
        ('pub07', r'広報誌|会報|ニューズレター|ニュースレター|広報[^\n]{1,8}(?:号|\d月)', r'発行|編集|巻頭|目次|第\d+号|vol\.', '定期刊行物の見出しと号数または発行情報'),
        ('pub05', r'ガイドマップ|案内図|アクセスマップ|構内図', r'凡例|現在地|徒歩|バス|駐車場|出入口', '案内図の見出しと地図・交通の語'),
        ('pub06', r'製品カタログ|商品カタログ|総合カタログ|製品一覧|商品一覧', r'型番|型式|価格|規格|品番|仕様', 'カタログ・一覧の見出しと製品情報欄'),
        ('notice04', r'保証書|保証規定|保証規約|利用規約', r'保証期間|保証内容|販売店|第1条|適用範囲', '保証・利用条件の明示と期間または条項'),
    ]:
        search_body = body_plus_tail if k in ('pub03', 'pub05', 'pub06', 'pub07') else body
        if _heading_match(heading, h, h_ext) and re.search(elements, search_body):
            if k == 'notice02' and (
                re.search('受講票|参加証|総会議案|活動予定|事業計画|議事録|実施報告', h)
                or not re.search('日時|日程|会場|場所|申込|開催日|開催要項|募集期間', body)
            ):
                continue
            if k in ('record03', 'record09', 'record04', 'record08', 'record05', 'procedure07') and report_like:
                continue
            if re.search(r'(?:とは|について解説|書き方|作成方法|を作る|を作成|の例|の読み方|入力例|の書き方|の要約|の概要)', h[:100]):
                continue
            return signal(k, why)

    if photo and re.search(r'(エラーが発生|問題が発生|接続できません|認証に失敗|access denied|fatal error|error code)', txt[:800]) and re.search(r'再試行|キャンセル|閉じる|詳細|リトライ|retry|cancel|設定|ok\b', txt[:1600]):
        return signal('screen03', 'エラー文と再試行・キャンセル等の操作欄')

    if re.search(r'(?:^|\n)(?:議題|審議事項|協議事項)', body) and re.search(r'(?:開会|閉会|報告事項)', body) and re.search('会議|委員会|総会', h_ext):
        return signal('meeting03', '会議名、議題と開閉会等の並び', '', '複合')

    # Check transaction12 (booking/order/delivery/ticket confirmation) when not a payment receipt/invoice/ledger/commentary/terms
    if (
        not report_like
        and not re.search(r'領収[書証害畫]|請[求水]書|お?見積[書税]|約款|規定集|ニュース解説|レポート', h[:260])
        and (
            (_heading_match(r'ご予約(?:確認|完了|内容)|予約確認書|注文(?:確認|完了|内容|詳細)|発送(?:完了|のお知らせ|案内)|配送(?:予定|状況|案内)|eチケット|航空券.*控え|搭乗券|宿泊予約|チケット(?:購入|予約|発券)|2次元バーコード取得|ご購入頂きありがと|ご注文ありがと', h[:360], h_ext[:600])
             and re.search(r'予約番号|確認番号|注文番号|お届け|配送|発送|チェックイン|チェックアウト|便名|座席|搭乗|ホテル|宿泊|公演|開演|乗車|出発|到着|数量|配送先|小計|注文サマリー', body))
            or (re.search(r'(?:予約番号|確認番号|注文番号|オーダー番号|tracking\s*#?|order\s*(?:id|#|no|number)|booking\s*(?:ref|id|#|no|number))\s*[:：]?\s*[a-z0-9\-]{4,}', h_ext[:1200])
                and re.search(r'チェックイン|宿泊|便名|搭乗|配送|発送|お届け|発送済|注文日|注文内容|保安検査|ホテル|flight|hotel|delivery|shipping|order\s+summary|your\s+order', body))
        )
    ):
        return signal('transaction12', '予約・注文・配送・チケット控えの表題または管理番号と取引明細')

    # Density/structure-based brochure / flyer / catalog fallback (PDF/image only)
    if allow_brochure:
        pub_hit = _brochure_kind(txt, t, h_ext, report_like)
        if pub_hit:
            return pub_hit
        # Cautious flyer / venue / store guide widening (requires strong contact/venue cues)
        venue_cues = sum(bool(re.search(p, body)) for p in [
            r'〒\d{3}-\d{4}',
            r'(?:tel|fax|電話)[:：]?\s*0\d{1,4}[\-ー]\d{1,4}[\-ー]\d{3,4}',
            r'営業時間|受付時間|開館時間|定休日',
            r'アクセス|最寄[り]?駅|徒歩\s*\d+\s*分|駐車場',
            r'会場|開催日時|参加費|参加無料|定員|主催|共催',
        ])
        if venue_cues >= 3 and not re.search(r'議事録|領収|請求|履歴書|契約書|シラバス|重要事項等説明書|約款|フロアマップ|打合せ|打ち合わせ|会員証の送付', h[:360]):
            if re.search(r'開催日時|会場|参加費|定員|主催|共催', body) and not re.search(r'理事との打合せ|打合せ|会議', h[:360]):
                return signal('notice02', '開催日時・会場・主催・参加案内など複数の催事項目を確認', '', '複合')
            if re.search(r'パンフレット|ガイド|案内|施設|観光|紹介|マップ', h[:360]) and not re.search(r'アプリ利用規約|アンインストール|重要事項', body[:600]):
                return signal('pub03', '所在地・連絡先・営業時間・アクセスなど複数の施設/案内項目を確認', '', '複合')
    return None


def _is_paper01(txt, t, front, fmt):
    """Detect original academic papers (Japanese + international + arXiv), excluding commentaries/summaries."""
    if fmt in DECK or PAPER_COMMENTARY_GUARD_RE.search(front):
        return False
    head_abs = t[:3500]
    abstract = bool(re.search(r'\babstract\b|概要\s*[:—-]|あらまし|要旨\s*[:\n]|抄録|\\begin\{abstract\}', head_abs))
    sections = sum(bool(re.search(rule, txt)) for rule in [
        r'(?:^|\n|\d+\.\s*)(?:[ #\d.]{0,10})(?:はじめに|序論|緒言|研究背景|研究の背景|introduction\b)',
        r'(?:^|\n|\d+\.\s*)(?:[ #\d.]{0,10})(?:関連研究|先行研究|related\s+work\b|background\b)',
        r'実験方法|研究方法|提案手法|実験条件|被験者|対象と方法|手法の提案|我々は|\bparticipants\b|\bmethods?\b|\bmethodology\b|materials\s+and\s+methods|experimental\s+setup|proposed\s+(?:method|approach|model)',
        r'実験結果|結果と考察|実験[と・]評価|本研究では|本論文では|本稿では|\bevaluation\b|\bexperiments?\b|\bresults?\b|\bdiscussion\b|\bconclusions?\b|our\s+(?:method|results)|results\s+and\s+discussion',
        r'参考文献|引用文献|\breferences\b|\\bibliography\b|\\begin\{thebibliography\}|\backnowledgm?ents?\b',
    ])
    pub_id = bool(PUB_ID_RE.search(t))
    scholarly = pub_id or bool(re.search(
        r'keywords?\s*[:—-]|index\s+terms|キーワード\s*[:、]|(?:学会|大学)(?:誌|論文誌|紀要|研究科|工学部)'
        r'|\b(?:university|proceedings|ieee|acm|springer|elsevier|nature|plos|mdpi|preprint|journal\s+of|department\s+of|institute\s+of\s+technology)\b'
        r'|所属[:：]|\\author\{|corresponding\s+author',
        t,
    ))
    if abstract and scholarly and sections >= 1:
        return True
    if scholarly and sections >= 3:
        return True
    if fmt == 'pdf' and pub_id and (abstract or sections >= 2):
        return True
    if fmt == 'pdf' and abstract and sections >= 2 and re.search(r'研究|実験|we\s+propose|this\s+paper|in\s+this\s+paper|提案', t):
        return True
    return False


def prose_kind(txt, fmt):
    """Differentiate original academic works, standalone docs, and orthogonal multi-facet prose."""
    head = txt[:800]
    t = txt[:5500]
    dense = compact(t)
    front = dense[:800]
    front_ext = dense[:1800]
    first = front.split('\n')[0][:125]

    dialog = len(re.findall(DIALOG, t))
    mark = re.search(r'(?:元の?会話記録|発言者[：:]|ユーザー(?:の)?(?:発言|質問)|conversation transcript|assistant(?:の)?(?:発言|回答)|対話記録|会話の記録|会話履歴|発話者)', t)
    dialogue_summary = bool(re.search(
        r'(?:会話|対話|チャット|やりとり|やり取り|議論)(?:全体)?(?:の|を|内容の|に関する)?(?:要点|概要|要約|整理|まとめ|流れ|経緯|サマリー|振り返り|アーカイブ)|(?:会話|対話)(?:記録|ログ)?.{0,22}(?:要約|整理|要点)',
        front,
    ))
    dialog_arch = bool(mark and (dialog >= 2 or re.search('未収録・未確認事項|提供された画像・ファイル一覧|保存上の不足|会話参加者|会話の流れ', dense)))
    video = bool(re.search(
        r'動画(?:全体|の(?:中で|解説|主な|全体|テーマ|内容|ポイント|要約|概要|リンク|構成|長さ|詳細|タイトル|趣旨|流れ)|解説|メタデータ|情報|概要|タイトル|要約)|(?:この|本|当該|された|提供の|対象の|以下の|いただいた)動画|youtube(?:動画|リンク|上の動画)|動画url',
        front,
    ))
    if re.search('動画概要[（(]記事概要|動画ではなく記事|動画ではありません|動画無し', front):
        video = False
    vsummary = bool(re.search(
        r'要約|内容のまとめ|タイムライン|解説ドキュメント|内容を(?:整理|解説|まとめ)|タイムスタンプ|セクション構成|タイムコード|動画概要|動画の概要|動画全体の内容|動画情報|動画の主な|動画のポイント',
        dense[:2800],
    ))
    vtimeline = len(re.findall(r'(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d)', t)) >= 3 and bool(re.search(r'動画|youtu\.?be|再生時間|全体構成', t))
    verify = bool(
        re.search(r'ファクトチェック|事実検証|真偽検証|報道検証|事実確認(?:レポート|報告書)|情報の真偽|根拠の検証|主張の検証|真偽の検証|fact[- ]?check', front_ext[:1200])
        and re.search(r'一次情報|一次資料|判定|証拠|根拠|検証結果|誤り|誤情報|検証対象|裏付け|正確|不正確|事実と異なる', dense)
    )
    article = bool(re.search(
        r'記事(?:全体)?(?:の(?:要約|内容|論点|概要|ポイント|中で|要点|タイトル)|について|は|を要約|要約|全体)|対象記事|元記事|ニュース記事|ブログ記事|提供された記事|ご提示いただいた記事|提示された(?:url|リンク)|プレスリリースの',
        front,
    ))
    asummary = bool(re.search(
        r'記事(?:全体)?(?:内容)?(?:を|の|に関する)?(?:要約|要点|概要|まとめ|ポイント)|(?:要約|まとめ|整理).{0,15}(?:記事|プレスリリース)|(?:プレスリリース|元資料|報告書|文献|論文)(?:の|を)(?:要約|要点|まとめ)|論文要約',
        dense[:1500],
    ))
    doc_summary = bool(re.search(r'(?:資料|記事|論文|文書|テキスト|プレスリリース|報告書|url)(?:の内容)?を.{0,25}(?:要約|要点|まとめ|整理)', front))
    archival = bool(re.search(r'(?:元の?会話|対象会話範囲|会話(?:の)?(?:記録|履歴|ログ|アーカイブ|部分保全)|対話ログ|ユーザーと(?:ai|アシスタント)|会話全体のドキュメント化)', front))
    manual_request = bool(re.search(r'(?:要約|まとめ|説明|調査|整理|解説|確認)(?:して|をお願い|を行って).{0,9}(?:ください|くれ|お願い|下さい)|(?:ご質問|ご依頼)の', front[:200]))
    denied_summary = bool(re.search(r'(?:アクセス|取得|提供|表示|閲覧|要約)(?:することが|は|が)?(?:できません|できず|できな)|could not be accessed|unable to access|cannot access|can.t access', front))

    # Original dialogue log check (still allows orthogonal co-assignment with summary/analysis facets)
    has_log01 = bool(
        dialog >= 3
        or (dialog_arch and (dialog >= 1 or re.search(r'発言者:|元の?会話記録|対話記録|会話履歴', t)) and not re.search('会話の要約のみ|会話の収録なし', t))
    )

    # Prompts asking for a summary or a failed attempt are not results (unless full dialogue log exists).
    if not has_log01:
        if denied_summary and (manual_request or video or article or asummary or vsummary):
            return []
        request = bool(re.search(r'(?:まとめ|要約|整理|調査|解説|ドキュメント化)(?:して|て|をお願い|を行って|を作成して).{0,7}(?:ください|くれ|下さい|お願い)', front[:260]))
        if request and not (vtimeline or re.search(r'(?m)^(?:#+[ ]*)?(?:要約|記事の要点|動画の概要|結論|調査結果|回答|まとめ)[:\s]|(?:要約|整理|まとめ|調査)(?:しました|したものです)', t[40:])):
            return []

    # Standalone non-composite forms: LaTeX sources, academic papers, and slide decks.
    if re.search(r'(?:^|\n)\\documentclass', txt) and re.search(r'\\(?:input|include)\{', txt) and re.search(r'\\begin\{document\}', txt):
        return [signal('paper03', 'LaTeXの親文書宣言と外部原稿の読み込みを確認')] if re.search(r'\\(?:author|abstract|bibliography|cite)\b|論文|研究', txt) else []
    if fmt == 'code' and re.search(r'(?:^|\n)\\(?:section|chapter)\{', txt) and re.search(r'\\(?:cite|ref|label)\{', txt) and not re.search('documentclass', txt):
        return [signal('paper02', '独立した節・章の組版記法と引用・相互参照')]
    if not has_log01 and _is_paper01(txt, t, front, fmt):
        return [signal('paper01', '抄録・出版識別子や所属・研究の節構成から複数の学術的特徴が一致')]
    if fmt in DECK:
        if re.search('シラバス|授業の計画|開講科目', front) and re.search('単位数|履修|授業計画|到達目標|成績評価', dense):
            return [signal('material01', '授業計画を表す語と単位・履修・評価等の欄')]
        # Guard material02 against internal work/project schedules & task tables
        internal_schedule = bool(re.search(r'工程表|タスク一覧|進捗管理|スケジュール表|作業項目|マイルストーン|締切一覧|業務日程|年間予定表|担当者[:：]', dense))
        if not internal_schedule and re.search(r'(?:第\d+回|講義|演習|研修|教材|練習問題|講座)', front) and re.search(r'本日の内容|本日の目標|学習目標|練習問題|演習問題|到達目標|次回の予定|授業の流れ|講義内容|本日の講義|提出課題|演習課題', dense):
            return [signal('material02', '講義や演習の見出しと、目標・練習問題・課題等の記載')]
        if not internal_schedule and re.search(r'講習|講義|研修会|授業|講座|カリキュラム|演習|受講生', front) and re.search(r'(?:第[0-9一二三四五六七八九十]+回|目標|分間|演習|学習|課題|受講|学期|講習|履修|教諭|研修|教材)', dense[20:]) and len(re.findall('【スライド', txt)) >= 2:
            return [signal('material02', '授業や講習の明示と複数の教材スライド', '', '複合')]
        if re.search('自己紹介|活動紹介|研究室紹介', front) and re.search('所属|略歴|専門|趣味|出身|プロフィール|主な活動', dense):
            return [signal('talk02', '紹介用スライドの表題と略歴・所属等の項目')]
        if re.search('本発表|発表内容|発表の[流目]|本講演|講演概要|発表者|プレゼンテーション|ご清聴|ご静聴|thank you for your attention', txt) and len(txt) > 150:
            return [signal('talk01', 'スライド内に発表・講演の構成または聴衆への結びを確認')]
        if re.search('研究の?背景|研究目的|研究の目的|研究概要|提案手法', txt) and re.search('結果|考察|実験|手法|今後の課題|まとめ', txt) and re.search('スライド|\f', txt):
            return [signal('talk01', '複数スライドに研究の背景や目的と手法・結果を確認', '', '複合')]
        return []

    # === Orthogonal Multi-Facet Detection ===
    log_marks = []
    summary_marks = []
    analysis_marks = []

    # Facet 1: Preserved dialogue log
    if has_log01:
        log_marks.append(signal('log01', '本文で複数の発言者の記録または元会話の収録を確認', '対話部分'))

    # Facet 2: Summary facet (clip01 / clip02 / clip03)
    if video and (vsummary or vtimeline) and not re.search(r'(?:動画を要約する方法|要約ツール|動画の作成方法)', first):
        summary_marks.append(signal('clip01', '動画を特定する表現と、要約・構成・時刻の手掛かり', '要約部分'))
    elif vtimeline and re.search(r'タイムライン|タイムスタンプ|タイムコード|セクション構成|動画の内容|概要|全体構成|再生時間', dense):
        summary_marks.append(signal('clip01', '映像に関する見出しと複数の再生時刻、構成の記述', '要約部分'))

    if (
        (article and asummary or doc_summary or re.search(r'^(?:記事全体の要約|記事の要約|論文の?要約|記事要約)', front))
        and not (manual_request and not re.search(r'記事(?:全体)?の要約[:\n]|要約[:\n]', dense))
        and not re.search(r'比較分析|真偽検証|ファクトチェック', first)
    ):
        summary_marks.append(signal('clip02', '記事や資料を対象とした要約、要点整理を明示', '要約部分'))
    elif fmt in DIGITAL and len(t) > 420:
        if re.search(r'記事のトピック|記事概要|記事の主要なポイント|記事のポイント|ご提示いただいた記事|対象記事|元記事の', front) and re.search(r'トピック|概要|内容|整理|ポイント|要点|まとめ|以下に|要約', front) and not re.search(r'批判的観点|反論と|検証結果', dense):
            summary_marks.append(signal('clip02', '特定記事を明示した見出しと主要トピックの記述', '要約部分', '複合'))
        elif article and re.search(r'記事の(?:内容|要点)|記事は.{0,40}について|記事の主な', dense[:350]) and re.search(r'要点|まとめ|概要|要約|内容を整理', dense[:1500]) and not re.search(r'考察|批判的観点|ファクトチェック', dense):
            summary_marks.append(signal('clip02', '特定記事の内容紹介と要点の見出し', '要約部分', '複合'))

    # clip03: dialogue summary / archive summary
    # Rule 2 (evidence-1.5): when clip01 fired explicitly and no dialogue log exists, suppress clip03
    # unless explicit multi-speaker conversation cues appear (avoid generic archival boilerplate overlap).
    clip01_explicit = any(m['id'] == 'clip01' and m['strength'] == '明示' for m in summary_marks)
    clip03_explicit = False
    if has_log01:
        if dialogue_summary and re.search(r'要約|概要|まとめ|要点', front):
            summary_marks.append(signal('clip03', '会話の要点・要約の節も収録', '要約部分'))
            clip03_explicit = True
    else:
        allow_clip03_archival = archival and (
            not clip01_explicit
            or bool(dialogue_summary and re.search(r'ユーザー|アシスタント|やり取り|発言者', dense))
        )
        if allow_clip03_archival and re.search(r'要約|まとめ|概要|全体像|議論の流れ|会話から|要点|論点|決定事項|話題|質問への回答|保全', dense) and not re.search(r'利用手順|設定方法|コンピュータの会話履歴', first):
            summary_marks.append(signal('clip03', '元の対話に対して要点・まとめ・経緯を記録', '要約部分'))
            clip03_explicit = True
        elif dialogue_summary and re.search(r'ユーザー|アシスタント|やり取り|質問|応答|話題|依頼|回答|会話の経緯|議論の流れ|議論の内容', dense):
            summary_marks.append(signal('clip03', '対話の要約・経緯等の明示と発言や依頼に関する記述', '要約部分'))
            clip03_explicit = True

    # Facet 3: Analysis / Verification / Technical Explanation / Research Synthesis
    if verify:
        analysis_marks.append(signal('report01', '検証記事の見出しと根拠・一次資料・判定等の語を確認', '検証部分'))

    if re.search(r'(?:^|\n)(?:[^\n]{0,40})(?:比較表|比較分析|比較レポート|比較検討|比較調査|比較評価|比較項目)', front) and re.search(r'比較項目|差異|共通点|相違点|評価項目|メリット|デメリット|長所|短所|比較結果|選定基準|[|｜].+[|｜]', dense):
        analysis_marks.append(signal('report02', '比較を掲げる表題と、項目ごとの違いや比較表の記述', '比較部分'))

    if re.search(r'仕様書|製品仕様|技術仕様|datasheet\b|data sheet\b', head) and re.search(r'規格|定格|寸法|仕様項目|適用範囲|動作条件|電気的|特性|absolute maximum|specifications|pin configuration', t):
        analysis_marks.append(signal('procedure01', '仕様の表題と定格・規格・動作条件等の欄', '仕様部分'))

    if fmt in DIGITAL and len(t) > 420:
        if re.search(r'技術解説|技術白書|技術的(?:な)?解説|仕組みと原理|技術(?:の)?概要|技術に関する解説', front) and re.search(r'動作原理|原理|アーキテクチャ|実装|性能|構成要素|技術的|応用例', dense):
            analysis_marks.append(signal('report05', '技術解説の表題と原理・実装・性能等の説明', '解説・考察部分'))
        elif re.search(r'技術的背景|技術的詳細|動作原理|アーキテクチャ|内部構造|基本原理|の仕組み|技術的側面|実装方法', dense) and re.search(r'技術|仕組み|アーキテクチャ|プロトコル|メカニズム|アルゴリズム|実装|動作原理|技術動向', front[:170]) and re.search(r'解説|技術概要|構造|設計|目次|はじめに|応用|仕組み|実装|動作原理', dense) and not article:
            analysis_marks.append(signal('report05', '技術や仕組みを掲げる表題と動作原理・構造等の説明', '解説・考察部分', '複合'))

        if re.search(r'調査[・と、]?整理(?:資料|記録|メモ)|調査記録|調査ノート|調査メモ|調査資料|調査と整理|追加調査メモ|情報整理資料|収集資料|調査経過', front_ext[:1000]) and re.search(r'取得結果|未確認|出典|参照|取得元|提供され|調査範囲|参考文献|会話|取得でき|調査対象|調査方法|確認でき|情報源|資料一覧', dense):
            analysis_marks.append(signal('report08', '調査・収集の記録と、出典・確認範囲・取得結果等の記載', '調査整理部分'))
        elif re.search(r'提供された画像・ファイル一覧|提供された資料一覧|提供資料一覧|資料の取得状況|提供された情報一覧|提供されたファイル一覧', dense) and re.search(r'未確認|情報源|参考文献|出典|参照情報|追加調査|確認できた|取得状況', dense) and re.search(r'キーワード|調査|整理|まとめ|記録|概要|情報の出所|調査結果|検証', front_ext[:1000]):
            analysis_marks.append(signal('report08', '収集した資料の一覧と、出典や未確認点を整理する構成', '調査整理部分', '複合'))

        if re.search(r'記事|投稿|資料|論点|技術|背景|分析|考察', front) and '批判的観点' in dense and '論点別解説' in dense:
            analysis_marks.append(signal('report06', '論点別の解説と批判的検討の両方を確認', '解説・考察部分'))
        else:
            cues = sum(bool(re.search(p, dense)) for p in [
                r'論点別解説|論点整理|主要な論点|多角的考察|背景と経緯',
                r'批判的観点|批判的考察|反対意見|限界と課題|懸念点|反論と',
                r'今後の展望|結論と提言|課題と展望|総合的な考察|示唆|今後の課題',
                r'分析レポート|考察レポート|詳細な分析|分析と考察|背景と分析|多角的分析|に関する考察',
                r'参考文献|出典一覧|関連情報|参照情報',
            ])
            if re.search(r'(?:調査|背景|動向|事例|戦略|構造|影響|多角的|詳細|実態|徹底|技術|市場|定量|比較)(?:的な|的|に関する|の)?分析|分析(?:報告書|レポート|と考察)|に関する(?:分析|考察)|の背景と課題|に関する調査レポート|の考察|をめぐる考察', first) and re.search(r'概要|目次|結論|展望|課題|分析|考察', dense[150:]) and not manual_request:
                analysis_marks.append(signal('report06', '事例・動向等を分析する表題と、論旨を展開する節構成', '解説・考察部分', '複合'))
            elif cues >= 3 or (cues >= 2 and re.search(r'論点整理|批判的考察|分析レポート|に関する考察|詳細な分析|分析と考察', first)):
                analysis_marks.append(signal('report06', '論点、批判的検討、分析や展望など複数の節が対応', '解説・考察部分', '複合'))

    # Assemble orthogonal facets (max 3; avoid redundant clip03 when clip01/clip02 already explains the summary unless dialogue log/archive is explicit)
    if len(summary_marks) > 1:
        ids = {m['id'] for m in summary_marks}
        if 'clip01' in ids and 'clip03' in ids and not (has_log01 or archival):
            summary_marks = [m for m in summary_marks if m['id'] != 'clip03']
        elif 'clip02' in ids and 'clip03' in ids and not (has_log01 or archival):
            summary_marks = [m for m in summary_marks if m['id'] != 'clip03']
    # If verify (report01) fired explicitly, avoid noisy clip03 from generic archival boilerplate unless dialogue_summary is explicit
    if any(m['id'] == 'report01' for m in analysis_marks) and any(m['id'] == 'clip03' for m in summary_marks):
        if not (has_log01 or dialogue_summary):
            summary_marks = [m for m in summary_marks if m['id'] != 'clip03']

    # If an explicit summary (clip01/02/03) already matched, only co-assign explicit ('明示') analysis facets
    # to avoid attaching weak multi-cue 'report05'/'report06' onto straightforward single-purpose summaries.
    has_explicit_summary = any(m['strength'] == '明示' for m in summary_marks)
    if has_explicit_summary:
        analysis_marks = [m for m in analysis_marks if m['strength'] == '明示']

    # Check non-composite prose forms (news01, plan06, notice09, material01/02, report04/03, procedure03/06, index06, transaction12, note05)
    # when primary log/summary/verify/comparison facets did not already match (preserving precedence).
    primary_hit = bool(log_marks or summary_marks or any(m['id'] in ('report01', 'report02', 'procedure01') for m in analysis_marks))
    if not primary_hit:
        if re.search(r'(?:ニュース|報道|出来事)(?:の)?(?:整理|まとめ|概要|ダイジェスト|ヘッドライン|一覧|要約)|主要(?:な)?ニュース|時系列で(?:まとめ|整理)', front) and re.search(r'発表|報道|発生|ニュース|[0-9]月[0-9]+日', dense):
            return [signal('news01', '出来事や報道を整理する見出しと発表・時期等の記録')]
        # plan06 MUST be checked before material02; anchor strictly to title/first 200 chars (avoid prose mentions)
        title200 = compact(txt[:220])
        is_report_or_article = bool(re.search(r'目次.{0,220}参考文献|レビュー解説|ポスト調査|提案します', dense[:1200]))
        if (
            not is_report_or_article
            and not re.search(r'シラバス|授業計画書|議事次第|式次第|会議次第|領収書|請求書|支払予定表|お支払明細|使用許可|転記を忘れず', dense[:400])
            and (
                (re.search(r'(?:^|\n)(?:[#*・\s]*)(?:.*?(?:スケジュール表|工程表|タスク一覧|タスク管理表?|作業スケジュール|実施スケジュール|年間計画|月間予定|予定表|チェックリスト|todoリスト|マイルストーン表|ガントチャート|進行表))', txt[:240])
                 and re.search(r'期限|締切|担当|進捗|完了|開始|終了|日程|工程|項目|\[[ xX]\]|\d{1,2}/\d{1,2}|\d{1,2}月\d{1,2}日|phase\s*\d|q[1-4]', dense))
                or (len(re.findall(r'(?m)^\s*(?:[-*・]\s*)?\[[ xX]\]\s+\S', txt[:4000])) >= 4)
            )
        ):
            return [signal('plan06', '予定表・工程表・タスク一覧・チェックリストの見出しと日程・担当・状態項目')]
        # notice09: internal policy / rules / guideline anchored strictly to title/first 240 chars
        rule_cues = sum(bool(re.search(p, dense)) for p in [
            r'第\d+条', r'附則', r'制定|改定', r'目的', r'適用範囲', r'遵守', r'禁止事項', r'管理責任|責任者',
        ])
        if (
            not re.search(r'契約書|覚書|秘密保持契約|保証書|保証規定|利用規約|名簿|事務連絡|検討資料|事例集|会議\s*資料|slack', dense[:400])
            and re.search(r'規程|規定|方針|ガイドライン|ポリシー|取扱基準|運用ルール|行動規範|安全基準|倫理指針|管理規則|実施要領', title200)
            and rule_cues >= 2
        ):
            return [signal('notice09', '規程・方針・ガイドラインの表題と条文・目的・適用範囲等の規定項目')]
        # transaction12: booking / order / delivery / ticket confirmation in digital docs
        if (
            not re.search(r'領収[書証害畫]|請[求水]書|お?見積[書税]|約款|規定集|ニュース解説|レポート', dense[:260])
            and re.search(r'ご予約(?:確認|完了|内容)|予約確認書|注文(?:確認|完了|内容)|発送(?:完了|案内)|配送案内|eチケット|航空券|宿泊予約|チケット(?:購入|予約)|ご購入頂きありがと|ご注文ありがと', title200)
            and re.search(r'予約番号|確認番号|注文番号|お届け|配送|発送|チェックイン|便名|座席|宿泊|ホテル|数量|金額|公演|日時', dense)
        ):
            return [signal('transaction12', '予約・注文・配送・チケット控えの表題と管理番号・取引明細')]
        if re.search('シラバス|授業の計画|開講科目', front) and re.search('単位数|履修|授業計画|到達目標|成績評価', dense):
            return [signal('material01', '授業計画を表す語と単位・履修・評価等の欄')]
        internal_schedule = bool(re.search(r'工程表|タスク一覧|進捗管理|スケジュール表|作業項目|マイルストーン|締切一覧|業務日程|年間予定表|担当者[:：]', dense))
        if not internal_schedule and re.search(r'(?:第\d+回|講義|演習|研修|教材|練習問題|講座)', front) and re.search(r'本日の内容|本日の目標|学習目標|練習問題|演習問題|到達目標|次回の予定|授業の流れ|講義内容|本日の講義|提出課題|演習課題', dense):
            return [signal('material02', '講義や演習の見出しと、目標・練習問題・課題等の記載')]
        if re.search('事業報告書|実施報告書|活動報告書|成果報告書|調査報告書', first) and re.search('実施内容|実施期間|活動内容|事業概要|活動経過|報告者|実施日時|実施場所|開催概要', dense):
            return [signal('report04', '報告書の表題と実施内容や経過等の見出し')]
        if re.search('障害報告書|障害発生報告|インシデント報告書', front) and re.search('影響範囲|発生日時|再発防止|根本原因|復旧', dense):
            return [signal('report03', '障害の報告見出しと発生・影響・復旧の項目')]
        if fmt in DIGITAL | {'pdf', 'code'}:
            if re.search(r'手順書|設定手順|操作手順|インストール手順|導入手順|使い方ガイド|セットアップ手順|操作マニュアル', front) and re.search(r'手順[12]|ステップ[12]|クリック|選択します|実行します|起動します|step[12]', dense):
                return [signal('procedure03', '操作・導入の表題と順を追った操作説明')]
            if re.search('用語集|専門用語一覧|glossary', front) and re.search('意味|読み方|解説|定義|definition', dense):
                return [signal('index06', '用語一覧の表題と意味・読み方・定義の欄')]
            if re.search(r'ライセンス条項|permission is hereby granted|redistribution and use in source and binary forms|apache license|gnu (?:lesser |affero )?general public license', t[:1600]) and re.search(r'特許|copyright|warranty|利用条件|terms and conditions|配布', t):
                return [signal('procedure06', '利用許諾条項の標準文言と著作権・免責等の節')]

    # Combine facets in stable priority: log -> summary -> analysis (capped at 3)
    combined = []
    seen = set()
    # If multiple analysis marks fired, prefer explicit strength and keep at most 2 analysis marks
    if len(analysis_marks) > 2:
        analysis_marks.sort(key=lambda m: (0 if m['strength'] == '明示' else 1))
        analysis_marks = analysis_marks[:2]
    for group in (log_marks, summary_marks[:2], analysis_marks):
        for m in group:
            if m['id'] not in seen:
                seen.add(m['id'])
                combined.append(m)
            if len(combined) >= 3:
                break
        if len(combined) >= 3:
            break

    if combined:
        if len(combined) == 1:
            combined[0]['position'] = ''
        return combined

    if len(t.strip()) > 45 and len(t.strip()) < 3600:
        lines = [s for s in t.splitlines() if s.strip()]
        if len(lines) >= 3 and len(re.findall(r'(?m)^[^\n]{0,45}https?://', t)) >= max(3, len(lines) * 0.65) and not re.search('参考文献|引用文献|出典', front):
            return [signal('index03', '複数行にわたって参照先URLを列挙')]

    # Rule 5/6 (evidence-1.5): low-noise fallbacks for uncaptured prose documents
    if not has_log01:
        # note05: strictly standalone AI prompt or explicit single-shot AI output preamble (never articles *about* AI)
        if fmt in DIGITAL | {'pdf'} and len(t.strip()) >= 120:
            is_article_about_ai = bool(re.search(r'目次.{0,300}参考文献|本レポートでは|本ドキュメントでは|についての解説|に関する解説', dense[:1000]))
            has_prompt_marker = bool(re.search(
                r'(?m)(?:^(?:#{1,4}\s*)?(?:system\s*prompt|システムプロンプト|rephrased\s+prompt|プロンプト)\s*[:：\n]|^\s*regarding your request,\s*here is the english rephrase of your prompt|あなたは.{0,30}(?:専門家|アシスタント|エンジニア|編集者|ライター|博士|翻訳者)|以下の(?:指示|条件|ルール|手順|プロンプト)(?:に従って|に基づき)|出力形式\s*[:：]|制約条件\s*[:：])',
                t[:2000],
            ))
            has_ai_preamble = bool(re.search(
                r'^\s*ご提示いただいた(?:記事|資料|情報|ニュース|url|内容|テキスト|プロンプト|動画)',
                t[:120],
            ))
            if (not is_article_about_ai and has_prompt_marker) or has_ai_preamble:
                return [signal('note05', '単発のAIプロンプト指示構造または生成AI出力の控えを確認')]

        # clip04: cautious saved web article / excerpt widening (chars >= 300, excluding login/cookie boilerplate & reports/prompts)
        if fmt in DIGITAL | {'pdf'} and len(t.strip()) >= 300:
            is_structured_report = bool(re.search(r'目次.{0,300}参考文献|デザイン案資料|リニューアルデザイン|rephrased\s+prompt|english\s+rephrase\s+of\s+your\s+prompt', dense[:1200]))
            if (
                not is_structured_report
                and re.search(r'https?://\S+', txt[:2500])
                and re.search(r'ブックマーク記事|元記事|ニュース記事|ブログ記事|記事の本文|blog|article|news|crawl4ai', front[:500])
                and not re.search(r'cookie|ログイン|サインイン|パスワードを忘れた', front[:200])
                and len(re.findall(r'[。．.!?\n]', t[:1500])) >= 4
            ):
                return [signal('clip04', '参照URLと記事・投稿の文脈を持つWeb記事/引用抜粋', '', '複合')]

        # note06: general memo / outline / draft fallback ONLY when line 1-3 explicitly marks it as a memo (never report TOCs)
        if fmt in DIGITAL | {'pdf'} and len(t.strip()) >= 150:
            is_report = bool(re.search(r'目次|参考文献|マニュアル|取扱説明書|撮影時', dense[:600]))
            memo_hdr = bool(re.search(r'^\s*(?:#{1,3}\s*)?(?:メモ|ノート|備忘録?|雑記|下書き|構成案|アイデア|振り返り|気づき|[^\n]{0,20}(?:メモ|備忘録?|雑記|下書き|構成案))(?:[\s:：\n]|$)', txt[:100]))
            has_struct = (
                len(re.findall(r'(?m)^\s*(?:[-*•・●○◆◇■□]|\d+[.)．、])\s+\S', txt[:2500])) >= 3
                or len(re.findall(r'(?m)^#{1,4}\s+\S', txt[:2500])) >= 2
            )
            if not is_report and memo_hdr and has_struct:
                return [signal('note06', 'メモ・備忘・構成案等の見出しと箇条書き/節構造を確認', '', '複合')]
    return []


def structured_kind(text, fmt, meth):
    t = text[:5400]
    first = t[:800]
    dense = compact(first)
    if meth == 'dialog-json':
        return [signal('log01', '会話データの発言者・メッセージ構造を抽出')]
    if meth == 'notebook':
        return [signal('program05', '計算ノートのセルと出力の構造を抽出')]
    if meth == 'zip-members':
        return []
    if (fmt in TECH or meth in ('csv', 'tsv', 'plain', 'md')) and len(re.findall(DIALOG, t)) >= 3:
        return [signal('log01', '別々の発言者に対応する複数の発言欄を抽出')]
    if meth == 'html':
        if re.search('セッション|著者|author author|session session', first) and re.search('発表者|講演番号|登壇者|講演概要|発表番号|講演者|著者索引', t):
            return [signal('index01', '講演セッション・著者見出しと発表者または講演番号を確認')]
        if re.search(r'著者(?:別|名)?(?:索引|一覧)|発表者(?:索引|一覧)|講演(?:一覧|番号|プログラム)|セッション一覧|author index|session index|index of authors', first):
            return [signal('index01', '表示内容に著者・セッション・講演の索引見出し')]
        if re.search(r'パッケージ|package |class |クラス|interface |インタフェース|継承|module ', first) and re.search(r'method summary|メソッドの概要|メソッドの詳細|constructor summary|コンストラクタの|extends |クラス階層|すべてのクラス|既知の|subclasses|parameters:|package summary|パッケージの使用|functions|関数詳解', t):
            return [signal('procedure02', 'プログラムのクラスやパッケージの見出しと仕様・メソッド欄')]
        if re.search(r'(?:table of contents|目次|index)', first) and re.search('セッション|発表者|author index|proceedings|講演番号', t):
            return [signal('index01', '講演や掲載論文を案内する目次と発表者等の記載')]
    if meth == 'bib' and re.search(r'@(article|book|misc|inproceedings|incollection)\s*\{', t) and re.search(r'(title|author|journal)\s*=', t):
        return [signal('dataset05', '文献データの種別と著者・書名等の項目')]
    if fmt in SHEETS or meth in ('csv', 'tsv', 'large-prefix'):
        if re.search('出席|学籍番号|学生番号|受講者|学生id', dense) and re.search('得点|成績|評点|評定|小テスト|点数|採点', dense):
            return [signal('record07', '学生・受講者等の識別欄と採点・評価欄の組み合わせ')]
        if re.search('氏名|名前|name[,\t]|連絡先', first) and re.search('電話番号|メールアドレス|e-?mail|所属|住所', first) and re.search('名簿|連絡先一覧|氏名|電話番号|事業所名', dense):
            return [signal('index04', '氏名・事業所名と連絡先等の列を確認')]
        if re.search('収入|入金|借方', dense) and re.search('支出|出金|貸方', dense) and re.search('日付|摘要|残高|科目|年月日', dense):
            return [signal('dataset04', '入出金・収支等の列と日付や摘要等の欄')]
        if re.search('予算(?:書|額|案)', dense) and re.search('項目|金額|費目|内訳|科目|決算|増減', dense):
            return [signal('plan05', '予算を示す表題・列と金額や科目欄')]
        if re.search('見積書|請求書|領収書|支給明細|領収証|請求明細', dense):
            hit = paper_kind(t, extended_heading=False, allow_brochure=False)
            if hit:
                return [hit]
        if re.search('実験|試行|被験者|刺激|視野|視角|識別率|反応時間|subject[_ -]?id|trial[_ -]?id', first) and re.search('試行|反応時間|刺激|被験者|検出|正答|条件|trial|平均|標準偏差|結果', first):
            if re.search(r'平均|標準偏差|分散|合計|集計|=average\(|=stdev', t):
                return [signal('lab04', '実験の条件・結果項目と集計欄または集計式')]
            if len(re.findall('試行|反応時間|刺激|被験者|検出|正答|条件|trial|結果|実験|視野|識別率', first)) >= 2:
                return [signal('lab03', '試行・刺激・実験結果など複数の欄と表構造を確認')]
        if re.search(r'文献|論文名|著者|出版年|doi[,\t]|資料名|記事タイトル|書誌', first) and re.search('出典|発行|雑誌|出版社|出版年|url|巻号|書名|タイトル|論文名', first):
            return [signal('dataset05', '資料や著者を識別する欄と、書誌・出典等の欄')]
        if re.search(r'タイムスタンプ|timestamp|time\s*[,\t]|seqno|測定時刻|記録時刻|計測時刻|経過時間', first) and re.search(r'温度|測定|出力|電圧|電流|加速度|緯度|経度|センサー|latitude|longitude|accel|gyro|temperature|pressure|voltage|xaxis|lux|speed|_ms\b', first) and len(t.splitlines()) >= 3:
            return [signal('dataset01', '時系列・連番欄と測定値やセンサーを示す項目')]
        if re.search('通知タイトル|notification title|notification text|通知内容|通知元', first) and re.search('受信|通知日時|アプリ|application|package|received|timestamp', first):
            return [signal('log03', '通知内容と受信日時や発信アプリの欄')]
        if re.search(r'端末|システム|プロセス|log level|severity|eventid|eventtype|メッセージ|エラーコード', first) and re.search(r'timestamp|time[,\t]|イベント|記録日時|ログ日時', first):
            return [signal('log04', '時刻と機器やイベント、動作メッセージの欄')]
        if re.search('集計表|集計結果|集計値|クロス集計', dense) and re.search('件数|合計|割合|平均|人数|対象数|度数', dense):
            return [signal('dataset02', '集計の表題と件数や割合等の欄')]
        if re.search('比較表|比較項目|比較対象', dense) and re.search('機能|価格|評価|製品|仕様|価格差|メリット', dense):
            return [signal('report02', '比較項目と複数の評価観点がある表')]
        if 'http' in t and len(re.findall(r'(?m)^[^\n]{0,125}https?://', t)) >= 4 and re.search('url|リンク|タイトル|ウェブサイト|サイト名|チャンネル名', first):
            return [signal('index03', 'URLやサイトの見出しと繰り返す参照先の行')]
    if fmt in TECH:
        if meth == 'plain' and len(re.findall(r'(?m)^[\w.-]+[><=~!]{1,2}\d+\.\d+', t)) >= 4:
            return [signal('config01', 'パッケージと依存バージョンの一覧を確認')]
        if meth == 'json':
            props = set(re.findall(r'"([\w$]{1,44})"\s*:', text))
            if len(props & {'confighash', 'lastoutput', 'quarantine', 'ingest', 'scan', 'receipts', 'planhash', 'batchid', 'resultfileid', 'operation', 'schema', 'policyid'}) >= 4 or {'files', 'path', 'bytes', 'created_utc'} <= props:
                return [signal('generated04', '自動処理の構成・出力先・進行状態または取得ファイルの一覧を示すJSON項目')]
            if len(props & {'mean', 'median', 'std', 'min', 'max', 'mrr', 'lo', 'hi', 'accuracy', 'variance', 'n_samples', 'precision', 'recall'}) >= 4:
                return [signal('dataset02', '複数の統計量または評価指標をまとめた構造化データ')]
        if meth in ('plain', 'log', 'json', 'csv', 'tsv') and (re.search(r'^(?:#\s*)?(?:a fatal error has been detected|exception in thread|traceback \(most recent call last\))', first) or len(re.findall(r'(?m)^(?:[^\n]{0,36})\b(?:debug|warn|warning|error|info|trace)\b', t)) >= 4):
            return [signal('log04', '実行時エラーの標準書式または複数行の動作ログ')]
        if re.search(r'^(?:\s*synthetic data|.*?synthetic (?:test |training )?(?:data|sample))', first) and re.search(r'seed|random|example|batch|input|output', t):
            return [signal('lab02', '合成・試験データの明示と入力等の構造')]
        if meth == 'xml':
            if re.search(r'<(?:linearlayout|relativelayout|framelayout|androidx\.|textview|constraintlayout)', t) and re.search('android:layout_', t):
                return [signal('program02', '画面要素のXMLタグと配置属性')]
            if re.search(r'<resources[>\s]', t) and re.search(r'<(?:string|plurals|string-array)\b', t):
                return [signal('filepart05', '文字列リソースを定義するXML要素')]
            # Disambiguate AndroidManifest (app runtime config -> config03) vs build/dependency XML (config01)
            if re.search(r'<manifest[\s>]', t) and re.search(r'android:|uses-permission|<application[\s>]', t):
                return [signal('config03', 'アプリの動作設定・構成要素を定義するマニフェストXML')]
            if re.search(r'<(?:project|classpath|build)[\s>]', t) and re.search(r'dependency|dependencies|classpathentry|buildconfig|sourcefolder|buildcommand|target\s+name=|property\s+name=|artifactid|groupid|projectdescription', t):
                return [signal('config01', 'プロジェクト定義と依存関係・ビルド項目の記述')]
            if re.search(r'<(?:settings|preferences|configuration|option|map)[>\s]', first) and re.search(r'<(?:entry|setting|option|property|int|boolean|preference)\s', t) and not re.search(r'<project[\s>]', first):
                return [signal('config03', '設定のXML要素と値を保持する項目')]
        if meth == 'json' and re.search(r'"\$schema"\s*:', first) and re.search(r'"(?:definitions|properties|type|items)"\s*:', t):
            return [signal('dataset03', 'JSONのスキーマと項目の定義')]
        if meth in ('plain', 'csv', 'tsv', 'large-prefix', 'json'):
            lines = [s.strip() for s in t.splitlines() if s.strip()][:50]
            nums = re.compile(r'[\d,\s.+eE\-;\[\]()]+')
            if len(lines) >= 6 and sum(bool(nums.fullmatch(a) and re.search(r'\d', a)) for a in lines) >= len(lines) * 0.88:
                return [signal('dataset03', 'ほぼ全行が数値・区切りからなる配列。測定目的は未推定')]
        # dataset06 (evidence-1.5): unclassified structured data export (JSON/XML/YAML/TOML/CSV/TSV)
        if fmt in {'data', 'text'} and meth in ('json', 'xml', 'csv', 'tsv', 'plain', 'large-prefix') and len(t.strip()) >= 100:
            s_strip = t.lstrip()
            is_json_obj = meth == 'json' and s_strip[:1] in ('{', '[') and t.count(':') >= 2
            is_xml_doc = meth == 'xml' and s_strip.startswith('<') and '</' in t
            is_csv_tbl = meth in ('csv', 'tsv') and len(t.splitlines()) >= 3 and (t.splitlines()[0].count(',') >= 2 or t.splitlines()[0].count('\t') >= 2)
            is_yaml_like = meth == 'plain' and s_strip.startswith('---\n') and len(re.findall(r'(?m)^[a-z0-9_.-]+:\s*', t[:1200])) >= 3
            if is_json_obj or is_xml_doc or is_csv_tbl or is_yaml_like:
                return [signal('dataset06', '用途未特定の構造化データ出力・エクスポート（設定/測定値以外）')]
    return []


def archive_kinds(meta, txt):
    members = meta.get('extra', {}).get('members', [])
    names = [str(v.get('name', v.get('path', ''))).casefold() for v in members if not v.get('directory')]
    names = [n for n in names if n and not n.startswith('__macosx/')]
    if any('messages/inbox/' in a or a.endswith('conversations.json') or a.endswith('message_1.json') for a in names):
        return [signal('archive01', '会話・メッセージ書き出し特有の書庫内パスを確認', '書庫内の一覧')]
    if any(n.endswith('androidmanifest.xml') for n in names) and any(n.endswith('classes.dex') for n in names):
        return [signal('bundle01', 'マニフェストと実行部品を含むアプリのパッケージ構成', '書庫内の一覧')]
    ext = {n.split('.')[-1] for n in names if '.' in n}
    if len(names) >= 2 and ext & set('jpg jpeg gif png bmp heic txt pdf tex bib xml html htm xls xlsx doc docx ppt pptx csv wav mp4 py md svg json jav java h c cpp eps ipynb'.split()) and not ext & {'exe', 'dll', 'msi', 'apk', 'class', 'dex', 'pkg', 'so', 'jar', 'com', 'db', 'sqlite'}:
        return [signal('bundle02', '複数の資料・素材を収録した書庫の目次', '書庫内の一覧', '複合')]
    return []


def _extract_deterministic_tags(row, text, marks, metadata, tag):
    """Populate high-confidence deterministic tags without exposing raw values or PII."""
    fmt = row['format_code']
    method = row['extractor']
    kind_ids = {m['id'] for m in marks}
    head800 = text[:800]
    head3500 = text[:3500]
    tail500 = text[-500:] if len(text) > 800 else ''
    dense3500 = compact(head3500)
    report_like = bool(REPORT_LIKE_RE.search(compact(head800)))

    # 1. stage (single highest-priority deterministic stage tag)
    stage_opt = None
    if OBSOLETE_RE.search(head800):
        stage_opt = 'stage.09'
    elif DRAFT_RE.search(head800) or (tail500 and DRAFT_RE.search(tail500)):
        stage_opt = 'stage.04'
    elif kind_ids & {'paper02', 'paper03'} and not PUB_ID_RE.search(text[:5500]):
        stage_opt = 'stage.04'
    elif (kind_ids & {'paper01', 'pub07', 'pub01'}) and PUB_ID_RE.search(text[:5500]):
        stage_opt = 'stage.08'
    if stage_opt:
        tag(stage_opt)

    # 2. self.07 (reference literature ONLY: non-editable PDF + paper01 + stage.08 + no .tex sibling)
    if (
        fmt == 'pdf'
        and 'paper01' in kind_ids
        and stage_opt == 'stage.08'
        and not (metadata or {}).get('has_tex_sibling', False)
    ):
        tag('self.07')

    # 3. date (explicit labeled date patterns only; option ID only, never raw value)
    if re.search(r'(?:発行日|発行年月日|作成日|発出日|invoice\s*date|issue\s*date|date\s+of\s+issue|statement\s*date)\s*[:：]?\s*[^\n]{0,16}' + EXPLICIT_DATE_VAL, head3500):
        tag('date.04')
    if re.search(r'(?:取引日|ご利用日|利用日|購入日|決済日|支払日|お買上日|領収日|transaction\s*date|purchase\s*date|payment\s*date)\s*[:：]?\s*[^\n]{0,16}' + EXPLICIT_DATE_VAL, head3500):
        tag('date.03')
    if (kind_ids & {'meeting01', 'meeting02', 'meeting03', 'notice02', 'pub01', 'report04'}) and re.search(r'(?:開催日|開催日時|会議日時|実施日時|meeting\s*date|event\s*date)\s*[:：]?\s*[^\n]{0,16}' + EXPLICIT_DATE_VAL, head3500):
        tag('date.06')
    if (kind_ids & {'cert02', 'transaction08', 'transaction09', 'plan05'}) and re.search(r'(?:対象年度|対象年|(?:令和|平成|昭和)\s*\d{1,2}\s*年度分|(?:19|20)\d{2}\s*年度分)', head3500):
        tag('date.01')
    # EXIF capture date for image-ocr
    if method == 'image-ocr' and isinstance(metadata, dict):
        img_meta = (metadata.get('extra') or {}).get('image') if isinstance(metadata.get('extra'), dict) else None
        if isinstance(img_meta, dict):
            exif_date = str(img_meta.get('date') or img_meta.get('taken_at') or '')
            if re.search(r'(?:19|20)\d{2}[:/-]\d{2}[:/-]\d{2}', exif_date):
                tag('date.07')

    # 4. sensitive (reason codes ONLY; never store raw matched values)
    is_code_example = fmt == 'code' or bool(re.search(r'\b(?:example|sample|dummy|placeholder|your_api_key|your_secret)\b', head3500))
    if not is_code_example and not report_like:
        if re.search(r'-----begin (?:rsa |ec |openssh |dsa )?private key-----|aws_secret_access_key\s*[:=]|client_secret\s*[:=]\s*["\']?[a-z0-9_\-]{12,}|ログインパスワード|パスワード一覧', head3500):
            tag('sensitive.09')
    if not report_like and not re.search(r'制度|概要|手続きガイド|申請方法|について解説|書き方|とは', head800):
        if re.search(r'マイナンバー|個人番号(?:通知|カード)|基礎年金番号|運転免許証番号|旅券番号|パスポート番号', head3500):
            tag('sensitive.03')
        if re.search(r'(?:口座番号\s*[:：]?\s*\d{6,8}|(?:普通|当座)\s*\d{7}|源泉徴収票|確定申告書|支払調書)', dense3500):
            tag('sensitive.04')
        if re.search(r'処方箋|お薬手帳|診断書|診療明細書|検査結果報告書|健康診断結果', dense3500):
            tag('sensitive.05')
        if re.search(r'秘密保持契約|機密保持契約|non-?disclosure\s+agreement|社外秘|部外秘|\bconfidential\b', head800):
            tag('sensitive.08')
        if re.search(r'関係者限り|取扱厳重注意|厳秘|極秘|restricted\s+distribution|do\s+not\s+distribute', head800):
            tag('sensitive.11')

    # 5. party (limited role codes ONLY; never personal names or party.02)
    if kind_ids & {'transaction02', 'transaction03', 'transaction04', 'transaction07', 'transaction08', 'transaction09', 'transaction11', 'cert02'}:
        if _has_invoice_reg(dense3500) or re.search(r'発行元|発行者|適格請求書発行事業者|issued\s+by|(?:株式会社|有限会社|合同会社|一般社団法人|国立大学法人)|\b(?:inc|ltd|llc|corp)\.?(?=\s|$|,)', head3500):
            tag('party.01')
    if kind_ids & {'transaction01', 'transaction02'}:
        if re.search(r'店舗名|お買上店|お買い上げ店舗|レジ|ストア|ショップ|スーパー|ドラッグ|書店', dense3500):
            tag('party.06')
    if kind_ids & {'notice02', 'pub01', 'meeting02', 'meeting03'}:
        if re.search(r'(?:^|\n)[^\n]{0,10}(?:主催|共催)\s*[:：]|\b(?:organized|hosted)\s+by\b', head3500):
            tag('party.08')
    if kind_ids & {'transaction04', 'notice04'}:
        if re.search(r'対象サービス|ご利用サービス|契約サービス|プラン名|\bsubscription\b|\bservice\s+name\b', head3500):
            tag('party.12')


def _pdf_windows(text):
    """Build inspection windows for PDFs: page-split when \\f exists, else overlapping 2,200-char windows."""
    if '\f' in text:
        return [(i, page) for i, page in enumerate(text.split('\n\f\n')[:6], 1)]
    if len(text) <= 2200:
        return [(1, text)]
    windows = []
    starts = (0, 1800, 3800)
    for idx, start in enumerate(starts, 1):
        if start >= len(text):
            break
        windows.append((idx, text[start:start + 2200]))
    return windows


def candidate(row, body, metadata=None):
    fmt = row['format_code']
    method = row['extractor']
    text = normalize(body)
    tags = []

    def tag(*opts):
        for opt in opts:
            if opt not in tags:
                tags.append(opt)

    marks = []
    if method == 'zip-members':
        tag('surface.15', 'basis.06', 'capture.13')
        marks = archive_kinds(metadata or {}, text)
    elif fmt in SHEETS or method in ('csv', 'tsv'):
        if text.strip():
            tag('basis.05', 'surface.07')
    elif fmt in DECK:
        if text.strip():
            tag('basis.03', 'surface.08')
    elif method == 'dialog-json':
        tag('basis.03', 'surface.10', 'origin.09')
    elif method == 'notebook':
        tag('basis.03', 'surface.13')
    elif method == 'image-ocr':
        if text.strip():
            tag('basis.04')
    elif method.startswith('pdf-') or method == 'drive-mcp-text':
        if text.strip():
            tag('basis.04' if method == 'pdf-ocr' else 'basis.03')
    elif text.strip():
        tag('basis.03')

    if row['extraction_state'] not in ('ok', 'partial', 'structure'):
        return [], [], ('抽出文字なし' if row['extraction_state'] == 'empty' else '未取得・状態を個別確認')
    if row['source_modified'] != row['modified_utc'] or not row['source_modified']:
        return [], [], '更新日時を照合できず保留'
    if method != 'zip-members' and not text.strip():
        return [], ['basis.07'] if row['extraction_state'] == 'structure' else [], '構造のみ。本文での判定は保留'
    if method in ('image-ocr', 'pdf-ocr') and (len(re.sub(r'\s', '', text)) < 12 or row['ocr_score'] is None or row['ocr_score'] < 45):
        return [], tags, 'OCRの信頼度または文字量が不足。種類は保留'

    if method == 'zip-members':
        pass
    elif method in ('zip-mismatch', 'unrecognized') or text.count('\ufffd') > max(6, len(text) // 70):
        return [], tags, '形式・文字コードを要確認'
    elif fmt in {'pdf', 'image'}:
        has_ff = '\f' in text
        windows = _pdf_windows(text) if fmt == 'pdf' else [(i, p) for i, p in enumerate(text.split('\n\f\n')[:6], 1)]
        labels = (metadata or {}).get('locations', [])
        for i, page in windows:
            if not page.strip():
                continue
            if i != 1 and len(marks) == 0 and fmt != 'pdf':
                break
            hit = paper_kind(page, fmt == 'image')
            if hit:
                if fmt == 'pdf':
                    hit['position'] = labels[i - 1] if (has_ff and len(labels) >= i) else ''
                if not any(v['id'] == hit['id'] for v in marks):
                    marks.append(hit)
            if len(marks) >= 3:
                break
            # For paged PDFs without OCR/mixed, allow checking up to page 3 when page 1 had no hit (e.g. cover page)
            if has_ff and i >= 1 and not (method in ('pdf-ocr', 'pdf-mixed') or (fmt == 'pdf' and not marks and i < 3)):
                break
        if not marks and fmt == 'pdf':
            marks = prose_kind(text, fmt)
    else:
        marks = structured_kind(text, fmt, method)
        if not marks and fmt in {'word', 'doc'}:
            one = paper_kind(text, extended_heading=False, allow_brochure=False)
            if one:
                marks = [one]
        if not marks and fmt not in SHEETS and method not in ('csv', 'tsv', 'json', 'xml', 'log', 'large-prefix'):
            marks = prose_kind(text, fmt)

    if row['ocr_score'] is not None and row['ocr_score'] < 60 and method in ('image-ocr', 'pdf-ocr'):
        marks = [a for a in marks if a['strength'] == '明示']

    for mark in marks:
        kind = mark['id']
        if kind in ('log01', 'clip03'):
            tag('surface.10')
        if kind in ('clip01', 'clip02') and ('http://' in text or 'https://' in text):
            tag('origin.07')
        if kind in ('paper01', 'paper02', 'paper03', 'lab03', 'lab04', 'plan01'):
            tag('area.01')
        if kind in ('material01', 'material02', 'material03'):
            tag('area.02')
        if kind in ('program01', 'program02', 'program03', 'program04', 'program05'):
            tag('surface.13')
        if kind in ('dataset01', 'dataset03'):
            tag('surface.14')

    if len(marks) >= 2 and fmt == 'pdf' and len({m['position'] for m in marks if m['position']}) > 1:
        tag('contents.10')

    _extract_deterministic_tags(row, text, marks, metadata, tag)

    return marks, tags, ('／'.join(m['why'] for m in marks) or '抽出範囲で種類を特定できる組み合わせなし')


def _strip_internal_fields(marks):
    """Strip internal helper flags before serializing into classification_log."""
    return [dict(id=m['id'], position=m['position'], why=m['why'], strength=m['strength']) for m in marks]


def inspect_one(d, row, tex_parents=None):
    method = row['extractor']
    rec = row['record_id']
    sample = ''.join(read_parts(d, rec, 'body', 0, MAX_CHARS))
    detail = None
    if method.startswith('pdf-'):
        detail = {
            'locations': [x[0] for x in d.execute("SELECT label FROM content_locations WHERE record_id=? ORDER BY seq LIMIT 6", (rec,))],
            'has_tex_sibling': bool(tex_parents and row['parent_id'] in tex_parents),
        }
    elif method == 'drive-mcp-text' and row['format_code'] == 'pdf':
        detail = {
            'locations': [],
            'has_tex_sibling': bool(tex_parents and row['parent_id'] in tex_parents),
        }
    elif method == 'zip-members' and row['meta_chars'] <= 8_000_000:
        detail = json.loads(''.join(read_parts(d, rec, 'details')))
    elif method == 'image-ocr' and 0 < row['meta_chars'] <= 200_000:
        try:
            detail = json.loads(''.join(read_parts(d, rec, 'details')))
        except Exception:
            detail = None
    marks, tags, explanation = candidate(row, sample, detail)
    if row['chars']:
        explanation += '。判定材料は先頭最大' + format(min(MAX_CHARS, row['chars']), ',') + '字'
    return marks, tags, explanation


def review_reason(row, offered_or_marks):
    """Keep review strictly for genuinely ambiguous/low-confidence cases; allow strong or multi-facet prose."""
    if isinstance(offered_or_marks, list):
        marks = offered_or_marks
        offered = {m['id'] for m in marks}
    else:
        marks = []
        offered = set(offered_or_marks)

    if 'transaction02' in offered and row['extractor'] in ('pdf-ocr', 'pdf-mixed', 'image-ocr'):
        tx_marks = [m for m in marks if m['id'] == 'transaction02']
        strong_ocr_receipt = bool(
            tx_marks
            and (row['ocr_score'] or 0) >= 70
            and all(m.get('strong_receipt') for m in tx_marks)
        )
        if not strong_ocr_receipt:
            return '領収欄と別の帳票を兼ねる可能性があり、原本の見出しを要確認'

    if 'dataset03' in offered and row['extractor'] in ('plain', 'large-prefix', 'csv', 'tsv', 'json'):
        return '数値や項目の構造だけでは計測値、集計表、設定を区別できない'

    if row['extractor'] in ('image-ocr', 'pdf-ocr', 'pdf-mixed') and (row['ocr_score'] or 0) < 65:
        return '文字認識の確度を原本で要確認'

    # Keep composite-prose review only when a single weak ('複合') procedure01/clip02 without explicit heading fires
    # (Explicit headings, multi-facet co-assignments, and multi-cue report05/06/08 promote cleanly.)
    if marks and len(marks) == 1 and marks[0]['strength'] != '明示' and marks[0]['id'] in {'procedure01'}:
        return '要約、解説、検証、考察などが併存し得るため、主な役割は要確認'
    return ''


def merge(row, prior, marks, tags, reason, roles):
    """Use additional wording as a proposal. Existing kinds, tags and all manual data survive."""
    updated = deepcopy(prior)
    prior_kinds = {k['id'] for k in prior['kinds']}
    offered = {s['id'] for s in marks}
    manual = bool(row['revision'] or row['data'] is not None)
    judged = row['initial_status'] in ('調査候補', '内容なし', '判定保留') or bool(row['sample_id'])
    conflict = bool(prior_kinds and offered and not prior_kinds.intersection(offered))
    if manual:
        return '本人編集を保護', None, row['status']
    if prior_kinds.intersection({'dataset01', 'lab03', 'lab04', 'dataset02', 'dataset04', 'dataset05'}) and offered == {'dataset03'}:
        conflict = False

    # Rule 1 (evidence-1.5): refine generic Android/app XML generated03 into filepart05/program02 non-destructively
    ext_l = (row['extension'] or '').lower()
    if (
        conflict
        and prior_kinds == {'generated03'}
        and ext_l == 'xml'
        and offered
        and offered <= {'filepart05', 'program02'}
        and row['extraction_state'] in ('ok', 'partial', 'structure')
        and row['source_modified'] == row['modified_utc']
        and row['source_modified']
    ):
        for s in marks:
            k = s['id']
            if k not in prior_kinds:
                updated['kinds'].append({'id': k, 'position': s['position']})
            if roles[k] not in updated['roles']:
                updated['roles'].append(roles[k])
        existing = {(x['axis'], x['opt']) for x in prior['tags']}
        added_axes = {x['axis'] for x in prior['tags']}
        for opt in tags:
            axis = opt.split('.')[0]
            if (axis, opt) in existing:
                continue
            if axis in ('area', 'stage', 'origin', 'capture') and axis in added_axes:
                continue
            if axis == 'basis' and any(s[0] == axis and s[1] in ('basis.10', 'basis.11') for s in existing):
                continue
            updated['tags'].append({'axis': axis, 'opt': opt, 'position': '', 'value': ''})
            existing.add((axis, opt))
            added_axes.add(axis)
        return '種別を補足', updated, '本文候補'

    # Orthogonal multi-facet compatibility: propose co-assignment without discarding prior labels.
    compatible = (
        ('generated03', {'filepart05', 'program02'}),
        ('log01', SUMMARY_KINDS | ANALYSIS_KINDS),
        ('clip01', ANALYSIS_KINDS | {'log01', 'clip03'}),
        ('clip02', ANALYSIS_KINDS | {'log01', 'clip03'}),
        ('clip03', ANALYSIS_KINDS | {'log01', 'clip01', 'clip02'}),
        ('report05', SUMMARY_KINDS | {'log01', 'report06', 'report08', 'report02', 'procedure01'}),
        ('report06', SUMMARY_KINDS | {'log01', 'report05', 'report08', 'report02', 'procedure01'}),
        ('report08', SUMMARY_KINDS | {'log01', 'report05', 'report06', 'report01', 'report02'}),
        ('report01', SUMMARY_KINDS | {'log01', 'report08', 'report06'}),
        ('report02', SUMMARY_KINDS | {'log01', 'report05', 'report06', 'report08'}),
        ('procedure01', {'report05', 'report06'}),
    )
    if conflict and any(old in prior_kinds and offered <= more for old, more in compatible):
        return '併記候補', None, row['status']
    # Fallback-only kinds MUST yield to existing non-empty prior_kinds rather than creating spurious 要照合 conflicts
    FALLBACK_ONLY_KINDS = {'dataset06', 'note06', 'note05', 'clip04', 'plan06', 'notice09'}
    if conflict and prior_kinds and offered and offered <= FALLBACK_ONLY_KINDS:
        return '確認範囲のみ', None, row['status']
    if conflict:
        return '要照合', None, row['status']
    if row['extraction_state'] not in ('ok', 'partial', 'structure'):
        return '取得保留', None, row['status']
    if row['source_modified'] != row['modified_utc'] or not row['source_modified']:
        return '取得保留', None, row['status']

    status = row['initial_status']
    choice = row['initial_status'] == '未分類' or row['initial_status'] == 'タグのみ'
    if judged and offered and not prior_kinds:
        return '要照合', None, row['status']
    if marks and not prior_kinds and choice:
        if review_reason(row, marks):
            return '要照合', None, row['status']
        for s in marks:
            k = s['id']
            updated['kinds'].append({'id': k, 'position': s['position']})
            if roles[k] not in updated['roles']:
                updated['roles'].append(roles[k])
        status = '本文候補' if row['extractor'] != 'zip-members' else '構造候補'
        action = '種別を補足'
    elif offered.intersection(prior_kinds):
        action = '元候補と合致' if offered.issubset(prior_kinds) else '併記候補'
    elif tags:
        action = '確認範囲のみ'
    else:
        action = '種別保留'

    # Only add compatible descriptive tags. These reflect acquisition, not human confirmation.
    existing = {(x['axis'], x['opt']) for x in prior['tags']}
    added_axes = {x['axis'] for x in prior['tags']}
    for opt in tags:
        axis = opt.split('.')[0]
        if (axis, opt) in existing:
            continue
        if axis in ('area', 'stage', 'origin', 'capture') and axis in added_axes:
            continue
        if axis == 'basis' and any(s[0] == axis and s[1] in ('basis.10', 'basis.11') for s in existing):
            continue
        updated['tags'].append({'axis': axis, 'opt': opt, 'position': '', 'value': ''})
        existing.add((axis, opt))
        added_axes.add(axis)

    if status == '未分類' and any(t['axis'] not in ('basis', 'review') for t in updated['tags']):
        status = 'タグのみ'
        if not marks:
            action = '特徴を補足'
    return action, updated if updated != prior or status != row['initial_status'] else None, status


def evaluate(d, row, run, tokens, roles, marks, tags, reason):
    key = row['file_key']
    rec = row['record_id']
    prior = fields.original(d, row)
    original = dict(
        initial_status=row['initial_status'],
        frozen=prior,
        current_status=row['status'],
        revision=row['revision'],
        summary=row['summary'],
    )
    if row['data']:
        original['user_revision'] = row['revision']
    action, projection, status = merge(row, prior, marks, tags, reason, roles)
    proposed = {m['id'] for m in marks}
    if action == '要照合' and not prior['kinds'] and proposed:
        note = review_reason(row, marks)
        if note:
            reason += '。' + note
    if action == '種別を補足':
        for (raw,) in d.execute(
            '''SELECT after_json FROM review_samples
               WHERE file_key=? AND record_id=? AND after_json IS NOT NULL''',
            (key, rec),
        ):
            check = json.loads(raw)
            if isinstance(check, dict) and 'independent' in check and not proposed.intersection(check['independent']):
                action, projection, status = '要照合', None, row['status']
                reason += '。別の読取りによる判定と一致せず、確定を保留'
                break
    decision = d.execute(
        '''INSERT INTO classification_log(run_id,file_key,record_id,rule_set,action,kinds_json,
           tags_json,reason,prior_json,saved_utc) VALUES(?,?,?,?,?,?,?,?,?,?)''',
        (run, key, rec, VERSION, action, dumps(_strip_internal_fields(marks)), dumps(tags), reason, dumps(original), stamp()),
    ).lastrowid
    d.execute('INSERT OR REPLACE INTO classification_latest VALUES(?,?,?)', (key, decision, action))
    if projection is not None:
        if not inventory.update_current(d, key, row, tokens, projection, status):
            raise ValueError('Concurrent local edit')
        d.execute('INSERT OR REPLACE INTO new_baselines VALUES(?,?,?,?,?)', (key, rec, status, reason, dumps(projection)))
    elif not row['revision'] and row['data'] is None:
        if d.execute('DELETE FROM new_baselines WHERE file_key=?', (key,)).rowcount:
            inventory.update_current(d, key, row, tokens, prior, row['initial_status'])
    return action


SELECT = """SELECT f.*,c.revision,c.status,c.data,s.record_id,r.chars,r.meta_chars,r.extractor,
 r.extraction_state,r.source_modified,r.ocr_score,r.scope
 FROM content_sources s JOIN content_records r USING(record_id,file_key)
 JOIN files f USING(file_key) JOIN current c USING(file_key)
 LEFT JOIN inventory_status v USING(file_key)
 WHERE coalesce(v.availability,'listed')='listed'"""


def assess(d, run, preview=True):
    tokens = fields.load_tokens(d)
    roles = dict(d.execute('SELECT kind,default_role FROM kinds'))
    tex_parents = {
        r[0]
        for r in d.execute("SELECT DISTINCT parent_id FROM files WHERE extension IN ('tex','ltx') AND parent_id IS NOT NULL")
    }
    stats = collections.Counter()
    d.execute('BEGIN IMMEDIATE')
    try:
        store.start_run(d, run, 'Versioned automatic classification')
        todo = SELECT + ''' AND NOT EXISTS(SELECT 1 FROM classification_log q
          WHERE q.file_key=s.file_key AND q.record_id=s.record_id AND q.rule_set=?)
          ORDER BY s.file_key'''
        for row in d.execute(todo, (VERSION,)):
            action = evaluate(d, row, run, tokens, roles, *inspect_one(d, row, tex_parents=tex_parents))
            stats[action] += 1
        if not preview:
            d.commit()
        return dict(decisions=dict(stats), assessed=sum(stats.values()), committed=not preview, version=VERSION)
    finally:
        if d.in_transaction:
            d.rollback()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Run evidence-1.5 automatic classification.')
    ap.add_argument('--db', required=True, type=Path)
    ap.add_argument('--run', required=True)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--preview', action='store_true', help='Dry-run without committing (default)')
    mode.add_argument('--apply', action='store_true', help='Commit decisions to DB')
    args = ap.parse_args(argv)
    from contextlib import closing
    with closing(store.connect(args.db, readonly=False)) as con:
        res = assess(con, args.run, preview=not args.apply)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
