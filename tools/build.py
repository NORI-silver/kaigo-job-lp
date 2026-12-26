"""求人サイトを作る。使い方: python3 tools/build.py [出力先]（省くとリポジトリ直下）
求人は jobs/*.json に1件1ファイル。必要な項目が欠けていれば、何も書き出さずに止まる。"""
import datetime, html, json, pathlib, re, shutil, sys
from urllib.parse import quote
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
JOBS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'jobs'
HOST = 'kaigo-job.shiokonbu.com'
NAME = '介護の仕事さがし'
MAIL = 'kaigo.support.navi@gmail.com'
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
KEEP_DAYS = 60  # 事業所に確かめた日から、これより長くは載せない

KINDS = {
 'デイサービス': '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M5.600 18.400 7 17M17 7l1.400-1.400"/>',
 '訪問介護': '<circle cx="6" cy="16" r="3.500"/><circle cx="18" cy="16" r="3.500"/><path d="M6 16l3.500-7h6L18 16M9.500 9l3 7H6M8 7h3M15.500 9 14.500 6h2.500"/>',
 '特養': '<path d="M4 20V6h10v14M14 10h6v10M2.500 20h19M7 9.500h1M10.500 9.500h1M7 13h1M10.500 13h1M17 13.500h.500M8 20v-3h3v3"/>',
 'グループホーム': '<path d="M3.500 11.500 12 4l8.500 7.500M6 10v10h12V10M12 17s-3-1.800-3-3.800a1.600 1.600 0 0 1 3-.7 1.600 1.600 0 0 1 3 .7c0 2-3 3.800-3 3.800z"/>',
 '有料老人ホーム': '<path d="M5 11V7a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v4M3 13a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3zM6 18v2M18 18v2"/>',
 'ケアマネジャー': '<rect x="5" y="4.500" width="14" height="16" rx="2"/><path d="M9 3h6v3H9zM8.500 11h7M8.500 15h5"/>',
 'そのほか': '<path d="M12 20.500C5 15.500 3 12 3 8.800A4.800 4.800 0 0 1 12 6.600a4.800 4.800 0 0 1 9 2.200c0 3.200-2 6.700-9 11.700z"/>'}
ALLI = '<rect x="4" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="4" y="13.500" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="13.500" width="6.500" height="6.500" rx="1.500"/>'
WORKS = {'正社員': 'FULL_TIME', '契約社員': 'CONTRACTOR', 'パート': 'PART_TIME'}
LIC = ['資格は問いません', '介護職員初任者研修', '介護福祉士', '介護支援専門員（ケアマネジャー）']
TAGS = ['夜勤なし', '無資格から', '週3日まで', '土日休み']
UNITS = {'HOUR': '時給', 'DAY': '日給', 'MONTH': '月給'}
e = lambda s: html.escape(str(s), quote=True)
svg = lambda p: f'<svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg>'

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
        if j.get('photo') and not (ROOT / 'img' / j['photo']).is_file(): ng.append('写真のファイルがない')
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
CSS = (ROOT / 'tools/style.css').read_text('utf-8')

def page(path, title, desc, body, ld=None, js='', index=True):
    url = f'https://{HOST}{path}'
    nav = ('<button class="fav" id="fav" aria-pressed="false">保存した仕事 <span id="fn">0</span></button>' if js else '<a href="/">仕事をさがす</a>') + '<a href="/keisai/">求人を載せる</a>'
    t = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{'' if index else '<meta name="robots" content="noindex">'}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:image" content="https://{HOST}/img/top.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700&display=swap">
<link rel="stylesheet" href="/style.css">{'<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('<','\\u003c')+'</script>' if ld else ''}</head><body>
<header class="w top"><a class="b" href="/">{NAME}</a><nav>{nav}</nav></header>
{body}
<footer><div class="w"><p>このサイトは、事業所から依頼を受けた介護の求人を載せています。応募は、事業所へ直接連絡してください。</p><p><a href="/about/">このサイトについて</a>　<a href="/keisai/">求人を載せる（事業所の方）</a></p></div></footer>{js}</body></html>'''
    p = OUT / path.strip('/') / 'index.html' if path != '/404.html' else OUT / '404.html'
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, 'utf-8')

HEART = svg(KINDS['そのほか'])
def card(j):
    ph = f'<span class="ph"><img src="/img/{e(j["photo"])}" alt="" loading="lazy"></span>' if j.get('photo') else f'<span class="ph no">{svg(KINDS[j["kind"]])}</span>'
    return (f'<article class="c" data-id="{j["id"]}" data-until="{j["until"]}" data-pref="{e(j["pref"])}" data-city="{e(j["city"])}" data-work="{j["work"]}" data-lic="{j["license"]}" data-kind="{j["kind"]}" data-tags="{" ".join(j["tags"])}">'
      f'<a class="open" href="/job/{j["id"]}/">{ph}<span class="t">{e(j["title"])}</span><span class="s">{e(j["city"])}・{j["kind"]}</span><span class="s">{"・".join([j["work"]]+j["tags"][:2])}</span><span class="y"><b>{j["wage"]}</b></span></a>'
      f'<button class="h" data-h="{j["id"]}" aria-label="{e(j["title"])}を保存" aria-pressed="false">{HEART}</button></article>')

# ---- トップ ----
if J:
    areas = {}
    for j in J: areas.setdefault(j['pref'], []); areas[j['pref']] += [j['city']] if j['city'] not in areas[j['pref']] else []
    opt = ''.join(f'<optgroup label="{e(p)}"><option value="{e(p)}">{e(p)}すべて</option>' + ''.join(f'<option>{e(c)}</option>' for c in cs) + '</optgroup>' for p, cs in areas.items())
    rows = [('新しく載った仕事', J), ('夜勤のない仕事', [j for j in J if '夜勤なし' in j['tags']]), ('資格がなくても始められる仕事', [j for j in J if j['license'] == 0])]
    rows += [(f'{p}の仕事', [j for j in J if j['pref'] == p]) for p in areas] if len(areas) > 1 else []
    arrow = lambda s, l, d: f'<button data-s="{s}" aria-label="{l}">{svg(f"""<path d="{d}"/>""")}</button>'
    rowh = ''.join(f'<section><div class="rh"><h2>{e(t)}</h2><div class="ar">{arrow(-1,"前へ","m15 5-7 7 7 7")}{arrow(1,"次へ","m9 5 7 7-7 7")}</div></div><div class="row">{"".join(map(card, js[:12]))}</div></section>' for t, js in rows if js)
    lic = ''.join(f'<option value="{i}">{t}</option>' for i, t in enumerate(['資格なし', '初任者研修', '介護福祉士', 'ケアマネジャー']))
    cats = f'<button data-c="" aria-pressed="true">{svg(ALLI)}すべて</button>' + ''.join(f'<button data-c="{k}" aria-pressed="false">{svg(p)}{k}</button>' for k, p in KINDS.items())
    top = f'''<div class="w"><h1>近くで、自分に合う介護の仕事をさがす</h1>
<form class="pill" id="f"><label><span>場所</span><select id="area"><option value="">すべての地域</option>{opt}</select></label>
<label><span>働き方</span><select id="work"><option value="">すべて</option>{''.join(f'<option>{w}</option>' for w in WORKS)}</select></label>
<label><span>持っている資格</span><select id="lic"><option value="">指定しない</option>{lic}</select></label><button class="go">さがす</button></form></div>
<div class="bar"><div class="w"><div class="cats" role="group" aria-label="仕事の種類">{cats}</div></div></div>
<main class="w"><div class="chips" id="chips" role="group" aria-label="こだわり">{''.join(f'<button data-t="{t}" aria-pressed="false">{t}</button>' for t in TAGS)}<button id="clear" data-r hidden>条件を消す</button></div>
<div id="rows">{rowh}</div>
<section id="found" hidden><div class="rh"><h2 id="n" aria-live="polite"></h2></div><div class="grid" id="grid">{''.join(map(card, J))}</div><div class="none" id="none" hidden>条件に合う仕事がありません。条件を減らしてみてください。<br><button class="go" data-r>条件を消す</button></div></section></main>'''
    page('/', f'{NAME}｜地域・働き方・資格でさがせる介護の求人', '介護の求人を、地域、働き方、持っている資格、夜勤の有無でさがせます。応募は事業所へ直接。', top, js='<script src="/app.js"></script>')
else:
    page('/', f'{NAME}｜介護の求人サイト（掲載募集中）', '介護の求人を写真で見比べられるサイトです。いま、最初に載せる求人を事業所から募集しています。',
      f'''<main class="w"><div class="hero"><div><h1>介護の求人を、写真で見比べるサイトです</h1><p>いま載っている求人は0件です。最初に載せる求人を、介護の事業所から募集しています。</p><p>載った求人は、地域、働き方、持っている資格、夜勤の有無でさがせるようになります。</p><p><a class="go" href="/keisai/">求人を載せる（無料）</a></p></div><img src="/img/top.jpg" alt="いすに座った高齢の女性と手を取り合う介護職員（イメージ写真）"></div></main>''')

# ---- 求人の詳細 ----
for j in J:
    con = (f'<a class="go" href="tel:{re.sub("[^0-9+]","",j["tel"])}">電話 {e(j["tel"])}</a>' if j.get('tel') else '') + (f'<a class="go" href="mailto:{e(j["mail"])}">メールで応募する</a><p class="s">{e(j["mail"])}</p>' if j.get('mail') else '')
    rows = [('仕事の内容', j['desc']), ('働き方', j['work']), ('賃金', j['wage'] + (f"（{j['wage_note']}）" if j.get('wage_note') else '')), ('働く時間', j['hours']), ('休み', j.get('holiday')), ('必要な資格', LIC[j['license']]),
      ('働く場所', f"{j['pref']}{j['city']}{j['place']}"), ('行き方', j.get('access')), ('募集する会社', j['company']), ('会社の住所', j['company_address']), ('連絡先', '、'.join(filter(None, [j.get('tel'), j.get('mail')]))), ('確かめた日', j['confirmed']), ('掲載の期限', j['until'])]
    pic = f'<img class="pic" src="/img/{e(j["photo"])}" alt="{e(j["company"])}から受け取った写真">' if j.get('photo') else ''
    sal = {'@type': 'QuantitativeValue', 'unitText': j['wage_unit'], 'minValue': j['wage_min'], 'maxValue': j.get('wage_max') or j['wage_min']}
    ld = {'@context': 'https://schema.org', '@type': 'JobPosting', 'title': j['title'], 'description': j['desc'], 'datePosted': j['agreed'], 'validThrough': j['until'], 'employmentType': WORKS[j['work']],
      'hiringOrganization': {'@type': 'Organization', 'name': j['company']}, 'jobLocation': {'@type': 'Place', 'address': {'@type': 'PostalAddress', 'addressCountry': 'JP', 'addressRegion': j['pref'], 'addressLocality': j['city'], 'streetAddress': j['place']}},
      'baseSalary': {'@type': 'MonetaryAmount', 'currency': 'JPY', 'value': sal}}
    page(f'/job/{j["id"]}/', f"{j['title']}（{j['city']}・{j['work']}）｜{NAME}", f"{j['company']}の求人。{j['city']}、{j['work']}、{j['wage']}。{j['desc']}"[:120],
      f'''<main class="w">{pic}<div class="job"><div><h1>{e(j['title'])}</h1><p class="s">{e(j['company'])}・{e(j['city'])}・{j['kind']}</p><dl>{''.join(f'<div><dt>{a}</dt><dd>{e(b)}</dd></div>' for a, b in rows if b)}</dl></div>
<aside class="ap"><span class="y"><b>{j['wage']}</b></span><p>応募や質問は、事業所へ直接連絡してください。</p>{con}<p class="s">働く前に、労働条件を書面などで必ず確かめてください。</p></aside></div></main>''', ld)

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
<h2>載せるまでの流れ</h2><ol><li>メールで、上の内容を送っていただきます。</li><li>事業所の公式の電話番号などで、依頼が本物かと、内容を確かめます。</li><li>求人のページを作って載せます。</li></ol>
<h2>載せる決まり</h2><ul><li>会社の名前、住所、連絡先、仕事の内容、働く場所、賃金がそろった求人だけを載せます。</li><li>内容を確かめた日から{KEEP_DAYS}日で掲載を終えます。続けるときは、もう一度確かめます。</li><li>募集が終わったときや内容が変わったときは、メールで知らせてください。</li><li>一覧は、確かめた日の新しい順に並べます。お金で順番は変わりません。</li><li>事実と違う内容や、誤解をまねく内容の求人は載せません。</li></ul></main>''')

# ---- 運営の説明 ----
page('/about/', f'このサイトについて｜{NAME}', f'{NAME}の運営、求人の載せ方、情報の扱いについて。',
 f'''<main class="w tx"><h1>このサイトについて</h1><dl><div><dt>運営</dt><dd>個人（SHIOKONBU）</dd></div><div><dt>していること</dt><dd>介護の事業所から依頼を受けた求人の掲載</dd></div><div><dt>していないこと</dt><dd>応募の取り次ぎ、仕事のあっせん、面接の調整</dd></div><div><dt>お金</dt><dd>求職者からも事業所からも、お金を受け取っていません。広告もありません</dd></div><div><dt>連絡先</dt><dd>{MAIL}</dd></div></dl>
<h2>情報の扱い</h2><p>会員登録はありません。選んだ条件と保存した仕事は、あなたの端末の中にだけ残り、こちらには届きません。アクセス解析も入れていません。文字の表示に Google Fonts を使っているため、IPアドレスなどが Google に送られます。</p>
<h2>求人の間違いや苦情</h2><p>載っている内容が実際と違うとき、募集が終わっているときは、{MAIL} へ知らせてください。確かめて、直すか掲載を止めます。病名や住所などの個人情報は書かないでください。</p>
<h2>写真</h2><p>求人の写真は、事業所から受け取ったものです。トップの写真はイメージで、特定の事業所のものではありません（撮影：Age Cymru／Unsplash）。</p></main>''')
page('/404.html', f'ページがありません｜{NAME}', '掲載が終わったか、住所が違います。', '<main class="w tx"><h1>このページはありません</h1><p>求人の掲載が終わったか、住所が違います。</p><p><a class="go" href="/">仕事をさがす</a></p></main>', index=False)

# ---- そのほかのファイル ----
for n in ('style.css', 'app.js'): shutil.copyfile(ROOT / 'tools' / n, OUT / n)
if OUT.resolve() != ROOT: shutil.copytree(ROOT / 'img', OUT / 'img', dirs_exist_ok=True)
live = {j['id'] for j in J}  # 掲載が終わった求人のページを消す
if (OUT / 'job').is_dir():
    for d in (OUT / 'job').iterdir():
        if d.is_dir() and d.name not in live: shutil.rmtree(d)
(OUT / 'favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#b0401a"/><path d="M16 24.500C9 19.500 7 16.500 7 13a4.700 4.700 0 0 1 9-2 4.700 4.700 0 0 1 9 2c0 3.500-2 6.500-9 11.500z" fill="#fff"/></svg>', 'utf-8')
(OUT / 'CNAME').write_text(HOST + '\n'); (OUT / '.nojekyll').write_text('')
(OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: https://{HOST}/sitemap.xml\n')
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://{HOST}{u}</loc></url>' for u in ['/', '/keisai/', '/about/'] + [f'/job/{j["id"]}/' for j in J]) + '</urlset>\n')
print(f'求人 {len(J)}件で作りました → {OUT}')
