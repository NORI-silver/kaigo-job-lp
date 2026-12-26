// 絞り込みと保存。選んだ条件と保存した仕事は、この端末の中だけに残し、外へ送らない。
{
  const $ = i => document.getElementById(i), all = q => [...document.querySelectorAll(q)];
  const KEY = 'kaigo-job-1';
  let st = {area: '', work: '', lic: '', cat: '', tags: [], fav: false, saved: []};
  try {
    const s = JSON.parse(localStorage.getItem(KEY));
    if (s && Array.isArray(s.tags) && Array.isArray(s.saved)) st = {...st, ...s, fav: false};
  } catch {}
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch {} };
  // 掲載の期限が過ぎた求人は、作り直す前でも一覧に出さない（日本時間）
  const today = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  all('.c').forEach(c => { if (c.dataset.until < today) c.remove(); });
  all('#rows section').forEach(s => { if (!s.querySelector('.c')) s.remove(); });
  // 前回選んだ地域の求人がもうないときは、選び直しにする
  if (st.area && ![...$('area').options].some(o => o.value === st.area)) st.area = '';
  const hit = d => (!st.area || d.pref === st.area || d.city === st.area) && (!st.work || d.work === st.work)
    && (st.lic === '' || +d.lic <= +st.lic) && (!st.cat || d.kind === st.cat)
    && st.tags.every(t => d.tags.split(' ').includes(t)) && (!st.fav || st.saved.includes(d.id));
  function draw() {
    for (const k of ['area', 'work', 'lic']) { $(k).value = st[k]; $(k).classList.toggle('on', st[k] !== ''); }
    all('[data-c]').forEach(b => b.setAttribute('aria-pressed', st.cat === b.dataset.c));
    all('[data-t]').forEach(b => b.setAttribute('aria-pressed', st.tags.includes(b.dataset.t)));
    all('[data-h]').forEach(b => b.setAttribute('aria-pressed', st.saved.includes(b.dataset.h)));
    const any = !!(st.area || st.work || st.lic !== '' || st.cat || st.tags.length || st.fav);
    let n = 0;
    all('#grid .c').forEach(c => { c.hidden = !hit(c.dataset); if (!c.hidden) n++; });
    $('rows').hidden = any; $('found').hidden = !any; $('clear').hidden = !any;
    $('n').textContent = (st.fav ? '保存した仕事 ' : '条件に合う仕事 ') + n + '件';
    $('none').hidden = n > 0;
    $('fav').setAttribute('aria-pressed', st.fav);
    $('fn').textContent = all('#grid .c').filter(c => st.saved.includes(c.dataset.id)).length;
  }
  $('f').addEventListener('submit', e => { e.preventDefault(); $('chips').scrollIntoView(); });
  for (const k of ['area', 'work', 'lic']) $(k).addEventListener('change', e => { st[k] = e.target.value; keep(); draw(); });
  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const d = b.dataset, flip = (a, x) => a.includes(x) ? a.filter(y => y !== x) : [...a, x];
    if (d.s) { const r = b.closest('section').querySelector('.row'); r.scrollBy({left: d.s * r.clientWidth * .8, behavior: 'smooth'}); return; }
    if (d.h) st.saved = flip(st.saved, d.h);
    else if ('c' in d) st.cat = d.c;
    else if (d.t) st.tags = flip(st.tags, d.t);
    else if (b.id === 'fav') st.fav = !st.fav;
    else if ('r' in d) st = {...st, area: '', work: '', lic: '', cat: '', tags: [], fav: false};
    else return;
    keep(); draw();
  });
  draw();
}
