// さがす・絞り込む・保存する。選んだ条件と保存した仕事は、この端末の中だけに残し、外へ送らない。
{
  const $ = i => document.getElementById(i), all = (q, r = document) => [...r.querySelectorAll(q)];
  const read = (s, k) => { try { return JSON.parse(s().getItem(k)); } catch { return null; } };
  const write = (s, k, v) => { try { s().setItem(k, JSON.stringify(v)); } catch {} };
  const L = () => localStorage, S = () => sessionStorage;
  const EMPTY = {area: '', work: '', lic: '', cat: '', tags: [], fav: false};
  const LIC = ['資格なし', '初任者研修', '介護福祉士', 'ケアマネジャー'];
  let saved = read(L, 'kaigo-job-saved'); if (!Array.isArray(saved)) saved = [];
  // 日本時間の今日。期限が過ぎた求人は、サイトを作り直す前でも一覧に出さない
  const day = n => new Date(Date.now() + 9 * 3600e3 - n * 864e5).toISOString().slice(0, 10);
  all('.c[data-until]').forEach(c => { if (c.dataset.until < day(0)) c.remove(); });
  all('#rows section').forEach(s => { if (!s.querySelector('.row>*')) s.remove(); });
  all('.bd[data-new]').forEach(b => { b.hidden = b.dataset.new < day(7); });
  const hearts = () => all('[data-h]').forEach(b => b.setAttribute('aria-pressed', saved.includes(b.dataset.h)));
  hearts();
  const arrows = r => { const s = r.closest('section'), [p, n] = all('.ar button', s); if (!n) return;
    p.disabled = r.scrollLeft < 4; n.disabled = r.scrollLeft + r.clientWidth > r.scrollWidth - 4; };
  all('.row').forEach(r => { r.addEventListener('scroll', () => arrows(r), {passive: true}); });
  const fit = () => all('.row').forEach(arrows); fit(); addEventListener('resize', fit);

  const home = $('sh');
  let st = {...EMPTY}, dr = {...EMPTY};
  const cards = all('#grid .c');
  function draw() {
    write(S, 'kaigo-job-search', st);
    const any = !!(st.area || st.work || st.lic !== '' || st.cat || st.tags.length || st.fav);
    let n = 0;
    cards.forEach(c => {
      const d = c.dataset;
      const ok = (!st.area || (d.pref + d.city).includes(st.area)) && (!st.work || d.work === st.work)
        && (st.lic === '' || +d.lic <= +st.lic) && (!st.cat || d.kind === st.cat)
        && st.tags.every(t => d.tags.split(' ').includes(t)) && (!st.fav || saved.includes(d.id));
      c.hidden = !ok; if (ok) n++;
    });
    document.body.classList.toggle('res', any);
    $('rows').hidden = any; $('found').hidden = !any; $('back').hidden = !any;
    $('n').textContent = (st.fav ? '保存した仕事' : (st.area ? st.area + 'の' : '') + (st.cat ? st.cat + 'の仕事' : '仕事')) + ' ' + n + '件';
    $('none').hidden = n > 0;
    $('nm').textContent = st.fav ? '写真の右上のハートを押すと、ここに残ります。' : cards.length ? '条件に合う仕事がありません。条件を減らしてみてください。' : 'いま載っている求人は、まだありません。事業所から募集しています。';
    all('.cats [data-c]').forEach(b => b.setAttribute('aria-pressed', st.cat === b.dataset.c));
    all('[data-t]').forEach(b => b.setAttribute('aria-pressed', st.tags.includes(b.dataset.t)));
    all('[data-fav]').forEach(b => b.setAttribute('aria-pressed', st.fav));
    $('cc').hidden = !st.cat; $('cc').textContent = st.cat + ' ×';
    const sub = [st.work, st.lic !== '' ? LIC[st.lic] : ''].filter(Boolean).join('・');
    $('pl').replaceChildren(any ? (st.fav ? '保存した仕事' : (st.area || 'すべての地域') + 'の仕事') : '仕事の場所を選択');
    if (any) { const s = document.createElement('small'); s.textContent = sub || '働き方・資格を追加'; $('pl').append(s); }
    fit();
  }
  // ---- 検索の欄 ----
  function form() {
    const v = {where: dr.area, work: dr.work, lic: dr.lic !== '' ? LIC[dr.lic] : ''}, e = {where: '市区町村や都道府県', work: '働き方を追加', lic: '資格を追加'};
    all('.pan').forEach(p => { const k = p.dataset.p; $('v-' + k).textContent = v[k] || e[k]; p.querySelector('.seg').classList.toggle('v', !!v[k]); });
    all('[data-w]').forEach(b => b.setAttribute('aria-pressed', dr.work === b.dataset.w));
    all('[data-l]').forEach(b => b.setAttribute('aria-pressed', dr.lic === b.dataset.l));
    const q = $('q').value.trim(); let n = 0;
    all('[data-a]').forEach(b => { b.hidden = !!q && typed && !b.textContent.includes(q); if (!b.hidden) n++; });
    $('nq').hidden = n > 0;
  }
  let typed = false;
  const wide = () => matchMedia('(min-width:760px)').matches;
  const rest = on => all('main,footer,.bn,.b,.nv,.pill,.back,.cats').forEach(x => { x.inert = on; });
  function open(k) {
    if (!document.body.classList.contains('so')) { dr = {...st, fav: false}; typed = false; $('q').value = dr.area; }
    document.body.classList.add('so'); rest(!wide());
    all('.pan').forEach(p => { const on = p.dataset.p === k; p.classList.toggle('on', on); p.querySelector('.seg').setAttribute('aria-expanded', on); });
    form(); if (k === 'where' && wide()) $('q').focus();
  }
  function close() { document.body.classList.remove('so'); all('.pan').forEach(p => { p.classList.remove('on'); p.querySelector('.seg').setAttribute('aria-expanded', false); }); rest(false); }
  function hash() { if (location.hash === '#hozon') { st = {...EMPTY, fav: true}; draw(); } }

  if (home) {
    const s = read(S, 'kaigo-job-search'); if (s && Array.isArray(s.tags)) st = {...EMPTY, ...s};
    draw(); dr = {...st}; form(); hash(); addEventListener('hashchange', hash);
    $('q').addEventListener('input', () => { typed = true; dr.area = $('q').value.trim(); form(); });
    home.addEventListener('submit', e => { e.preventDefault(); st = {...dr, fav: false}; close(); draw(); scrollTo(0, 0); });
    addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('so')) close(); });
  }
  const flip = (a, x) => a.includes(x) ? a.filter(y => y !== x) : [...a, x];
  document.addEventListener('click', e => {
    if (home && wide() && document.body.classList.contains('so') && !e.target.closest('#sh')) close();
    const b = e.target.closest('button,a[data-r]'); if (!b) return; const d = b.dataset;
    if (d.h) { e.preventDefault(); saved = flip(saved, d.h); write(L, 'kaigo-job-saved', saved); hearts(); if (home && st.fav) draw(); return; }
    if (d.s) { const r = b.closest('section').querySelector('.row'); r.scrollBy({left: d.s * r.clientWidth * .85, behavior: 'smooth'}); return; }
    if (!home) return;
    if (b.id === 'pill') return open('where');
    if (b.id === 'sx') return close();
    if (b.classList.contains('seg')) return open(b.parentElement.dataset.p);
    if ('a' in d) { typed = false; dr.area = d.a; $('q').value = d.a; return open('work'); }
    if ('w' in d) { dr.work = d.w; return open('lic'); }
    if ('l' in d) { dr.lic = d.l; return form(); }
    if (b.id === 'cl') { dr = {...EMPTY}; $('q').value = ''; return form(); }
    if ('c' in d) st = {...st, cat: d.c, fav: false};
    else if (d.t) st = {...st, tags: flip(st.tags, d.t)};
    else if ('fav' in d) { e.preventDefault(); st = {...EMPTY, fav: !st.fav}; }
    else if ('r' in d) { e.preventDefault(); st = {...EMPTY}; if (location.hash) try { history.replaceState(null, '', location.pathname); } catch {} }
    else return;
    draw(); dr = {...st}; form(); if (!d.t) scrollTo(0, 0);
  });
}
