"""求人サイトを作る。使い方: python3 tools/build.py [出力先 [見本の求人のフォルダ]]（省くとリポジトリ直下）
求人は jobs/*.json に1件1ファイル。必要な項目が欠けていれば、何も書き出さずに止まる。"""
import datetime, html, json, pathlib, re, shutil, sys
from urllib.parse import quote
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
JOBS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'jobs'
SAMPLE = len(sys.argv) > 2  # 見本の求人で画面を確かめるとき。本番の出力先には使えない
if SAMPLE and OUT.resolve() == ROOT: sys.exit('見本は、リポジトリの直下には書き出せません')
PH = JOBS / 'img' if SAMPLE else ROOT / 'img'
HOST = 'kaigo-job.shiokonbu.com'
NAME = '介護の仕事さがし'
MAIL = 'kaigo.support.navi@gmail.com'
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
KEEP_DAYS = 60  # 事業所に確かめた日から、これより長くは載せない

# 仕事の種類: (短い名前, 絵, 説明)。説明は、厚生労働省の介護サービス情報公表システムの解説（SRC）に沿う
SRC = 'https://www.kaigokensaku.mhlw.go.jp/commentary/service.html'
I = lambda p: f'<svg viewBox="0 0 32 32" aria-hidden="true">{p}</svg>'
KINDS = {
 'デイサービス': ('day', I('<circle cx="16" cy="16" r="7" fill="#f6b73c"/><path d="M16 3v4M16 25v4M3 16h4M25 16h4M6.800 6.800l2.800 2.800M22.400 22.400l2.800 2.800M6.800 25.200l2.800-2.800M22.400 9.600l2.800-2.800" stroke="#e8902a" stroke-width="2.600" stroke-linecap="round"/><path d="M13 17.500q3 2.600 6 0" stroke="#8a4b12" stroke-width="1.600" fill="none" stroke-linecap="round"/>'), '自宅で暮らす人が日帰りで通う場所です。食事や入浴の手伝い、体を動かす練習の手伝いをします。'),
 '訪問介護': ('houmon', I('<circle cx="8" cy="22" r="5.500" fill="#e9eef1" stroke="#3d4a52" stroke-width="2"/><circle cx="24" cy="22" r="5.500" fill="#e9eef1" stroke="#3d4a52" stroke-width="2"/><path d="M8 22l5-10h8l3 10M13 12l4 10H8M21 12l-4 10" stroke="#c8482a" stroke-width="2.400" fill="none" stroke-linejoin="round"/><path d="M10.500 9.500h5M20 8h4v3" stroke="#3d4a52" stroke-width="2.400" fill="none" stroke-linecap="round"/>'), '利用者の自宅を訪ねて、入浴、排せつ、食事などの介護と、日常生活の手伝いをします。'),
 '特養': ('tokuyo', I('<path d="M4 9l9-5v24H4z" fill="#c9765a"/><path d="M13 4h15v24H13z" fill="#efc9a8"/><path d="M16 8h3v3h-3zM22 8h3v3h-3zM16 14h3v3h-3zM22 14h3v3h-3z" fill="#5d88a6"/><path d="M18 21h5v7h-5z" fill="#7a4632"/><path d="M2 28h28" stroke="#5c5049" stroke-width="2" stroke-linecap="round"/>'), '正式には特別養護老人ホームです。暮らしている人の入浴、排せつ、食事などの介護をします。'),
 'グループホーム': ('group', I('<path d="M6 14h20v14H6z" fill="#f4dfbf"/><path d="M3 15L16 4l13 11" stroke="#a8432a" stroke-width="3.400" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M16 25.500c-3.600-2.400-5-4-5-6a2.600 2.600 0 0 1 5-1 2.600 2.600 0 0 1 5 1c0 2-1.400 3.600-5 6z" fill="#dd5a43"/>'), '認知症の人が共同で生活する住まいです。介護と、日常生活の手伝いをします。'),
 '有料老人ホーム': ('yuryo', I('<path d="M8 6h16a3 3 0 0 1 3 3v10H5V9a3 3 0 0 1 3-3z" fill="#7fa08a"/><path d="M3 15a3 3 0 0 1 6 0v4h14v-4a3 3 0 0 1 6 0v10H3z" fill="#567a63"/><path d="M9 17h14v4H9z" fill="#a9c4b1"/><path d="M7 25v3M25 25v3" stroke="#5c4634" stroke-width="2.600" stroke-linecap="round"/>'), 'ホームに入居して暮らす人の、介護、家事、生活の相談などを受け持ちます。'),
 'ケアマネジャー': ('care', I('<rect x="6" y="5" width="20" height="24" rx="3" fill="#b9824f"/><rect x="9" y="9" width="14" height="17" rx="1" fill="#fff"/><rect x="11" y="3" width="10" height="5" rx="2" fill="#6d7a80"/><path d="M12 14h8M12 18h8M12 22h5" stroke="#7f8b91" stroke-width="1.800" stroke-linecap="round"/>'), '利用者の希望や体の状態をもとに、ケアプラン（サービスの計画）を作り、事業所と連絡や調整をします。'),
 'そのほか': ('', I('<circle cx="8" cy="16" r="3.400" fill="#c9765a"/><circle cx="16" cy="16" r="3.400" fill="#f0b04a"/><circle cx="24" cy="16" r="3.400" fill="#6f9480"/>'), '')}
ALLI = I('<path d="M16 28C7 22 4 17.500 4 12.500A6.300 6.300 0 0 1 16 9a6.300 6.300 0 0 1 12 3.500C28 17.500 25 22 16 28z" fill="#d9573c"/><path d="M9 12.500a3 3 0 0 1 2.600-3" stroke="#f6b6a5" stroke-width="2" fill="none" stroke-linecap="round"/>')
ic = lambda p: f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">{p}</svg>'
HEARTP = '<path d="M12 20.500C5 15.500 3 12 3 8.800A4.800 4.800 0 0 1 12 6.600a4.800 4.800 0 0 1 9 2.200c0 3.200-2 6.700-9 11.700z"/>'
FIND, BACK, PIN, X = '<circle cx="10.500" cy="10.500" r="6.500"/><path d="m16 16 5 5"/>', '<path d="M20 12H4M10 6l-6 6 6 6"/>', '<path d="M12 21s-7-6.500-7-11.500a7 7 0 0 1 14 0C19 14.500 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.400"/>', '<path d="M5 5l14 14M19 5 5 19"/>'
POST = '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M12 8v8M8 12h8"/>'
WORKS = {'正社員': 'FULL_TIME', '契約社員': 'CONTRACTOR', 'パート': 'PART_TIME'}
LIC = ['資格は問いません', '介護職員初任者研修', '介護福祉士', '介護支援専門員（ケアマネジャー）']
TAGS = ['夜勤なし', '無資格から', '週3日まで', '土日休み']
UNITS = {'HOUR': '時給', 'DAY': '日給', 'MONTH': '月給'}
e = lambda s: html.escape(str(s), quote=True)

# ---- 求人を読んで確かめる ----
MUST = {'title': '仕事名', 'kind': '仕事の種類', 'pref': '都道府県', 'city': '市区町村', 'place': '働く場所の住所（番地まで）',
        'work': '働き方', 'wage_unit': '賃金の単位', 'wage_min': '賃金の下限', 'hours': '働く時間', 'desc': '仕事の内容',
        'company': '募集する会社の名前', 'company_address': '会社の住所', 'agreed': '掲載の了承を得た日', 'confirmed': '内容を確かめた日'}

def load():
    jobs, bad = [], []
    for f in sorted(JOBS.glob('*.json')):
        j = json.loads(f.read_text('utf-8')); j['id'] = f.stem
        ng = [f'{v}がない' for k, v in MUST.items() if j.get(k) in (None, '')]
        if not re.fullmatch(r'[a-z0-9-]+', f.stem): ng.append('ファイル名は半角の英小文字・数字・ハイフンだけ')
        if not (j.get('tel') or j.get('mail')): ng.append('連絡先（電話かメール）がない')
        if j.get('kind') not in KINDS: ng.append('仕事の種類が一覧にない')
        if j.get('work') not in WORKS: ng.append('働き方が一覧にない')
        if j.get('wage_unit') not in UNITS: ng.append('賃金の単位は HOUR・DAY・MONTH')
        if j.get('license') not in (0, 1, 2, 3): ng.append('資格は 0〜3')
        if set(j.get('tags', [])) - set(TAGS): ng.append('こだわりが一覧にない')
        if j.get('photo') and not (PH / j['photo']).is_file(): ng.append('写真のファイルがない')
        if j.get('photo') and not j.get('photo_agreed'): ng.append('写真の掲載の了承日がない')
        try:
            datetime.date.fromisoformat(j.get('agreed') or '')
            c = datetime.date.fromisoformat(j.get('confirmed') or '')
            if c > TODAY: ng.append('確かめた日が未来')
            lim = c + datetime.timedelta(days=KEEP_DAYS)
            u = min(lim, datetime.date.fromisoformat(j['until'])) if j.get('until') else lim
            j['until'] = u.isoformat()
        except ValueError: ng.append('日付は 2026-12-25 の形')
        if ng: bad.append(f'{f.name}: ' + '、'.join(ng)); continue
        j.setdefault('tags', [])
        if j['license'] == 0 and '無資格から' not in j['tags']: j['tags'].append('無資格から')
        if j['license'] > 0 and '無資格から' in j['tags']: bad.append(f'{f.name}: 資格が要るのに「無資格から」になっている'); continue
        lo, hi = j['wage_min'], j.get('wage_max')
        j['wage'] = f"{UNITS[j['wage_unit']]}{lo:,}円" + (f'〜{hi:,}円' if hi and hi > lo else '')
        if j['until'] >= TODAY.isoformat(): jobs.append(j)
        else: print('期限切れのため載せない:', f.name)
    if bad: sys.exit('止めました。求人を直してください。\n' + '\n'.join(bad))
    return sorted(jobs, key=lambda j: (j['confirmed'], j['id']), reverse=True)  # 表示順は、確かめた日の新しい順

J = load()
def page(path, title, desc, body, ld=None, home=False, cls='', index=True):
    url = f'https://{HOST}{path}'
    cur = lambda p: ' aria-current="page"' if path == p else ''
    nv = '<div class="nv">' + (f'<button data-fav aria-pressed="false">保存した仕事</button>' if home else '<a href="/">仕事をさがす</a><a href="/#hozon">保存した仕事</a>') + '<a href="/keisai/">求人を載せる</a></div>'
    bn = (f'<nav class="bn" aria-label="メニュー"><a href="/" {"data-r" if home else ""}{cur("/")}>{ic(FIND)}さがす</a>'
          + (f'<button data-fav aria-pressed="false">{ic(HEARTP)}保存</button>' if home else f'<a href="/#hozon">{ic(HEARTP)}保存</a>') + f'<a href="/keisai/"{cur("/keisai/")}>{ic(POST)}載せる</a></nav>')
    top = body.pop(0) if home else ''
    t = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{'' if index and not SAMPLE else '<meta name="robots" content="noindex">'}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:image" content="https://{HOST}/img/top.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700&display=swap">
<link rel="stylesheet" href="/style.css">{'<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('<','\\u003c')+'</script>' if ld and not SAMPLE else ''}</head><body class="{cls if home else ('isp ' + cls).strip()}">
{'<div class="mihon">画面の試作です。求人はすべて架空の見本です。</div>' if SAMPLE else ''}
<header class="hd"><div class="w"><a class="b" href="/">{NAME}</a>{top}{nv}</div></header>
{''.join(body) if home else body}
<footer><div class="w"><p>このサイトは、事業所から依頼を受けた介護の求人を載せています。応募は、事業所へ直接連絡してください。</p><p><a href="/shigoto/">介護の仕事の種類</a><a href="/keisai/">求人を載せる（事業所の方）</a><a href="/about/">このサイトについて</a></p></div></footer>{bn}<script src="/app.js"></script></body></html>"""
    p = OUT / path.strip('/') / 'index.html' if path != '/404.html' else OUT / '404.html'
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, 'utf-8')

heart = lambda j: f'<button class="h" data-h="{j["id"]}" aria-label="{e(j["title"])}を保存" aria-pressed="false">{ic(HEARTP)}</button>'
badge = lambda j: '<span class="bd">見本</span>' if SAMPLE else f'<span class="bd" data-new="{j["confirmed"]}" hidden>新着</span>'
def card(j):
    ph = f'<img src="/img/{e(j["photo"])}" alt="" loading="lazy">' if j.get('photo') else KINDS[j['kind']][1]
    return (f'<article class="c" data-id="{j["id"]}" data-until="{j["until"]}" data-pref="{e(j["pref"])}" data-city="{e(j["city"])}" data-work="{j["work"]}" data-lic="{j["license"]}" data-kind="{j["kind"]}" data-tags="{" ".join(j["tags"])}">'
      f'<a class="open" href="/job/{j["id"]}/"><span class="ph{"" if j.get("photo") else " no"}">{ph}{badge(j)}</span><span class="t">{e(j["title"])}</span><span class="s">{e(j["city"])}・{j["kind"]}</span><span class="s"><b>{j["wage"]}</b>・{(j["tags"] or [j["work"]])[0]}</span></a>{heart(j)}</article>')
def row(t, items, small=False):
    ar = lambda s, l, d: f'<button data-s="{s}" aria-label="{l}">{ic(d)}</button>'
    return f'<section><div class="rh"><h2>{e(t)}</h2><div class="ar">{ar(-1,"前へ","""<path d="m15 5-7 7 7 7"/>""")}{ar(1,"次へ","""<path d="m9 5 7 7-7 7"/>""")}</div></div><div class="row{" sm" if small else ""}">{"".join(items)}</div></section>' if items else ''
pcard = lambda href, img, t, s='': f'<div class="c"><a class="open" href="{href}"><span class="ph"><img src="/img/{img}.jpg" alt="" loading="lazy"></span><span class="t">{t}</span>{f"""<span class="s">{s}</span>""" if s else ""}</a></div>'

# ---- トップ ----
areas = {}
for j in J: areas.setdefault(j['pref'], {}); areas[j['pref']][j['city']] = areas[j['pref']].get(j['city'], 0) + 1
sg = ''.join(f'<button type="button" data-a="{e(a)}"><i>{ic(PIN)}</i><span>{e(a)}<small>{e(b)}</small></span></button>' for p, cs in areas.items() for a, b in [(p, f'{sum(cs.values())}件')] + [(c, f'{p}・{n}件') for c, n in cs.items()])
pan = lambda k, t, h, b: f'<section class="pan" data-p="{k}"><button type="button" class="seg" aria-expanded="false"><span>{t}</span><b id="v-{k}"></b></button><div class="pb"><h2>{h}</h2>{b}</div></section>'
search = f"""<button class="back" id="back" data-r aria-label="最初の画面に戻る" hidden>{ic(BACK)}</button><button class="pill" id="pill">{ic(FIND)}<span id="pl">仕事の場所を選択</span></button>
<div class="cats" role="group" aria-label="仕事の種類"><button data-c="" aria-pressed="true">{ALLI}すべて</button>{''.join(f'<button data-c="{k}" aria-pressed="false">{v[1]}{k}</button>' for k, v in KINDS.items() if v[0] or any(j['kind'] == k for j in J))}</div>
<form class="sh" id="sh" aria-label="仕事をさがす"><button type="button" class="sx" id="sx" aria-label="閉じる">{ic(X)}</button>
{pan('where','場所','場所は？',f'<label class="qi">{ic(FIND)}<input id="q" type="text" autocomplete="off" placeholder="市区町村や都道府県で検索" aria-label="市区町村や都道府県"></label><div class="sg">{sg}<p id="nq">{"この名前の地域に、いま載っている求人はありません。" if J else "求人が載ると、ここに地域が並びます。"}</p></div>')}
{pan('work','働き方','働き方は？','<div class="op">' + ''.join(f'<button type="button" data-w="{v}" aria-pressed="false">{t}</button>' for v, t in [('', '指定しない')] + [(w, w) for w in WORKS]) + '</div>')}
{pan('lic','持っている資格','持っている資格は？','<div class="op">' + ''.join(f'<button type="button" data-l="{v}" aria-pressed="false">{t}</button>' for v, t in [('', '指定しない'), ('0', '資格なし'), ('1', '初任者研修'), ('2', '介護福祉士'), ('3', 'ケアマネジャー')]) + '</div>')}
<div class="sf"><button type="button" class="lk" id="cl">すべて消す</button><button class="go">{ic(FIND)}<span>検索</span></button></div></form>"""
types = [pcard(f'/shigoto/#{v[0]}', v[0], k) for k, v in KINDS.items() if v[0]]
if J:
    rows = row('新しく載った仕事', [card(j) for j in J[:12]]) + row('仕事の種類を知る', types, True)
    rows += row('夜勤のない仕事', [card(j) for j in J if '夜勤なし' in j['tags']][:12]) + row('資格がなくても始められる仕事', [card(j) for j in J if j['license'] == 0][:12])
    if len(areas) > 1: rows += ''.join(row(f'{p}の仕事', [card(j) for j in J if j['pref'] == p][:12]) for p in areas)
else:
    rows = ('<div class="ban"><div><h1>いま載っている求人は0件です</h1><p>最初に載せる求人を、介護の事業所から募集しています。</p></div><a class="go" href="/keisai/">求人を載せる（無料）</a></div>'
      + row('介護の仕事の種類', types, True)
      + row('求人を載せたい事業所の方へ', [pcard('/keisai/', 'keisai-1', '無料で求人を載せる', '採用が決まっても無料'), pcard('/keisai/#nagare', 'keisai-2', '載せるまでの流れ', 'メールで依頼、確認、掲載'), pcard('/keisai/#kimari', 'keisai-3', '載せる決まり', '賃金と連絡先は必ず書く')]))
chips = '<button id="cc" data-c="" hidden></button>' + ''.join(f'<button data-t="{t}" aria-pressed="false">{t}</button>' for t in TAGS) + '<button data-r>条件を消す</button>'
home = f"""<main class="w"><div id="rows">{rows}</div><section id="found" hidden><div class="chips" role="group" aria-label="こだわり">{chips}</div><div class="rh"><h2 id="n" aria-live="polite"></h2></div><div class="grid" id="grid">{''.join(map(card, J))}</div><div class="none" id="none" hidden><p id="nm"></p>{'<button class="go" data-r>すべての仕事を見る</button>' if J else '<a class="go" href="/keisai/">求人を載せる（事業所の方）</a>'}</div></section></main>"""
page('/', f'{NAME}｜' + ('地域・働き方・資格でさがせる介護の求人' if J else '介護の求人サイト（掲載募集中）'), '介護の求人を写真で見比べ、地域、働き方、持っている資格、夜勤の有無でさがせるサイトです。応募は事業所へ直接。', [search, home], home=True)

# ---- 仕事の種類 ----
page('/shigoto/', f'介護の仕事の種類｜{NAME}', 'デイサービス、訪問介護、特養、グループホーム、有料老人ホーム、ケアマネジャーの仕事の違い。',
 '<main class="w tx"><h1>介護の仕事の種類</h1><p>働く場所によって、受け持つ仕事が変わります。</p>' + ''.join(f'<section class="ty" id="{v[0]}"><img src="/img/{v[0]}.jpg" alt="" loading="lazy"><div><h2>{k}</h2><p>{v[2]}</p></div></section>' for k, v in KINDS.items() if v[0])
 + f'<p class="s" style="margin-top:34px">参考：<a href="{SRC}">厚生労働省 介護サービス情報公表システム「サービス編」</a>（2026年12月27日確認）。写真はイメージです。</p></main>')

# ---- 求人の詳細 ----
BAG, CLOCK, CARD, BLD = '<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M9 8V5h6v3"/>', '<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5l3.500 2"/>', '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 10h5M7 14h3M15 10h2v4h-2z"/>', '<path d="M5 21V4h10v17M15 10h4v11M3 21h18M8.500 8h3M8.500 12h3M8.500 16h3"/>'
for j in J:
    first = f'tel:{re.sub("[^0-9+]","",j["tel"])}' if j.get('tel') else f'mailto:{e(j["mail"])}'
    act = '<button class="go" disabled>見本のため応募不可</button>' if SAMPLE else f'<a class="go" href="{first}">{"電話で応募" if j.get("tel") else "メールで応募"}</a>'
    con = '' if SAMPLE else '、'.join(filter(None, [f'<a href="tel:{re.sub("[^0-9+]","",j["tel"])}">{e(j["tel"])}</a>' if j.get('tel') else '', f'<a href="mailto:{e(j["mail"])}">{e(j["mail"])}</a>' if j.get('mail') else '']))
    rows = [('仕事の内容', e(j['desc'])), ('働き方', j['work']), ('賃金', j['wage'] + (f"（{e(j['wage_note'])}）" if j.get('wage_note') else '')), ('働く時間', e(j['hours'])), ('休み', e(j.get('holiday') or '')), ('必要な資格', LIC[j['license']]),
      ('働く場所', e(f"{j['pref']}{j['city']}{j['place']}")), ('行き方', e(j.get('access') or '')), ('募集する会社', e(j['company'])), ('会社の住所', e(j['company_address'])), ('連絡先', con or '電話番号かメールを表示'), ('確かめた日', j['confirmed']), ('掲載の期限', j['until'])]
    pts = [(BLD, j['company'], '募集する会社'), (PIN, j['pref'] + j['city'], '働く場所'), (CLOCK, j['hours'], '働く時間'), (CARD, LIC[j['license']], '必要な資格')]
    pic = f'<img src="/img/{e(j["photo"])}" alt="{e(j["company"])}から受け取った写真">' if j.get('photo') else KINDS[j['kind']][1]
    sal = {'@type': 'QuantitativeValue', 'unitText': j['wage_unit'], 'minValue': j['wage_min'], 'maxValue': j.get('wage_max') or j['wage_min']}
    ld = {'@context': 'https://schema.org', '@type': 'JobPosting', 'title': j['title'], 'description': j['desc'], 'datePosted': j['agreed'], 'validThrough': j['until'], 'employmentType': WORKS[j['work']],
      'hiringOrganization': {'@type': 'Organization', 'name': j['company']}, 'jobLocation': {'@type': 'Place', 'address': {'@type': 'PostalAddress', 'addressCountry': 'JP', 'addressRegion': j['pref'], 'addressLocality': j['city'], 'streetAddress': j['place']}},
      'baseSalary': {'@type': 'MonetaryAmount', 'currency': 'JPY', 'value': sal}}
    page(f'/job/{j["id"]}/', f"{j['title']}（{j['city']}・{j['work']}）｜{NAME}", f"{j['company']}の求人。{j['city']}、{j['work']}、{j['wage']}。{j['desc']}"[:120],
      f"""<main class="w"><div class="jt"><a href="/" aria-label="一覧に戻る">{ic(BACK)}</a><span>{e(j['city'])}・{j['kind']}</span>{heart(j)}</div>
<div class="jm"><div class="jp">{pic}{badge(j)}</div><div class="ji"><h1>{e(j['title'])}</h1><p>{e(j['desc'])}</p><p class="f">{'・'.join([j['work']] + j['tags'])}</p>
<div class="pt">{''.join(f'<div><i>{ic(a)}</i><span><b>{e(b)}</b><span>{c}</span></span></div>' for a, b, c in pts)}</div></div>
<section class="dv"><h2>募集の内容</h2><dl>{''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in rows if b)}</dl><p class="s" style="margin-top:14px">応募や質問は、事業所へ直接連絡してください。働く前に、労働条件を書面などで必ず確かめてください。</p></section></div></main>
<div class="fl"><b>{j['wage']}</b>{act}</div>""", ld, cls='isj')

# ---- 事業所向けの案内 ----
FORM = '''会社の名前：
会社の住所（建物名・部屋番号まで）：
応募の連絡先（電話かメール）：
仕事の種類（デイサービス、訪問介護など）：
仕事の内容：
働く場所の住所：
働き方（正社員・契約社員・パート）：
賃金（時給・日給・月給と金額、手当）：
働く時間と休み：
夜勤の有無：
必要な資格：
募集の締め切り（あれば）：
写真（あれば添付。写っている人の了承を得たもの）：
このサイトに載せることを了承します（はい・いいえ）：'''
mail = f"mailto:{MAIL}?subject={quote('求人の掲載の依頼')}&body={quote(FORM.replace(chr(10), chr(13)+chr(10)))}"
page('/keisai/', f'介護の求人を無料で載せる｜{NAME}', '介護の事業所向けの案内。求人の掲載は無料で、応募は事業所が直接受けます。必要な項目と、載せるまでの流れ。',
 f'''<main class="w tx"><h1>介護の求人を無料で載せられます</h1><p>掲載料も、採用が決まったときの費用もかかりません。応募は、事業所が直接受けます。</p><p><a class="go" href="{mail}">メールで依頼する</a></p><p>あて先は {MAIL} です。</p>
<h2>メールに書くこと</h2><p>ボタンで開かないときは、下をコピーして送ってください。応募者の名前や連絡先は書かないでください。</p><div class="tpl">{e(FORM)}</div>
<h2 id="nagare">載せるまでの流れ</h2><ol><li>メールで、上の内容を送っていただきます。</li><li>事業所の公式の電話番号などで、依頼が本物かと、内容を確かめます。</li><li>求人のページを作って載せます。</li></ol>
<h2 id="kimari">載せる決まり</h2><ul><li>会社の名前、住所、連絡先、仕事の内容、働く場所、賃金がそろった求人だけを載せます。</li><li>内容を確かめた日から{KEEP_DAYS}日で掲載を終えます。続けるときは、もう一度確かめます。</li><li>募集が終わったときや内容が変わったときは、メールで知らせてください。</li><li>一覧は、確かめた日の新しい順に並べます。お金で順番は変わりません。</li><li>事実と違う内容や、誤解をまねく内容の求人は載せません。</li></ul></main>''')

# ---- 運営の説明 ----
page('/about/', f'このサイトについて｜{NAME}', f'{NAME}の運営、求人の載せ方、情報の扱いについて。',
 f'''<main class="w tx"><h1>このサイトについて</h1><dl><div><dt>運営</dt><dd>個人（SHIOKONBU）</dd></div><div><dt>していること</dt><dd>介護の事業所から依頼を受けた求人の掲載</dd></div><div><dt>していないこと</dt><dd>応募の取り次ぎ、仕事のあっせん、面接の調整</dd></div><div><dt>お金</dt><dd>求職者からも事業所からも、お金を受け取っていません。広告もありません</dd></div><div><dt>連絡先</dt><dd>{MAIL}</dd></div></dl>
<h2>情報の扱い</h2><p>会員登録はありません。選んだ条件と保存した仕事は、あなたの端末の中にだけ残り、こちらには届きません。アクセス解析も入れていません。文字の表示に Google Fonts を使っているため、IPアドレスなどが Google に送られます。</p>
<h2>求人の間違いや苦情</h2><p>載っている内容が実際と違うとき、募集が終わっているときは、{MAIL} へ知らせてください。確かめて、直すか掲載を止めます。病名や住所などの個人情報は書かないでください。</p>
<h2>写真</h2><p>求人の写真は、事業所から受け取ったものです。それ以外の写真はイメージで、特定の事業所のものではありません（撮影：Age Cymru、Centre for Ageing Better、Land O’Lakes, Inc.、Claudia Love、National Cancer Institute／Unsplash）。</p></main>''')
page('/404.html', f'ページがありません｜{NAME}', '掲載が終わったか、住所が違います。', '<main class="w tx"><h1>このページはありません</h1><p>求人の掲載が終わったか、住所が違います。</p><p><a class="go" href="/">仕事をさがす</a></p></main>', index=False)

# ---- そのほかのファイル ----
for n in ('style.css', 'app.js'): shutil.copyfile(ROOT / 'tools' / n, OUT / n)
if OUT.resolve() != ROOT:
    shutil.copytree(ROOT / 'img', OUT / 'img', dirs_exist_ok=True)
    if SAMPLE and PH.is_dir(): shutil.copytree(PH, OUT / 'img', dirs_exist_ok=True)
live = {j['id'] for j in J}  # 掲載が終わった求人のページを消す
if (OUT / 'job').is_dir():
    for d in (OUT / 'job').iterdir():
        if d.is_dir() and d.name not in live: shutil.rmtree(d)
(OUT / 'favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#b0401a"/><path d="M16 24.500C9 19.500 7 16.500 7 13a4.700 4.700 0 0 1 9-2 4.700 4.700 0 0 1 9 2c0 3.500-2 6.500-9 11.500z" fill="#fff"/></svg>', 'utf-8')
(OUT / 'CNAME').write_text(HOST + '\n'); (OUT / '.nojekyll').write_text('')
(OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: https://{HOST}/sitemap.xml\n')
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://{HOST}{u}</loc></url>' for u in ['/', '/shigoto/', '/keisai/', '/about/'] + [f'/job/{j["id"]}/' for j in J]) + '</urlset>\n')
print(f'求人 {len(J)}件で作りました → {OUT}')
