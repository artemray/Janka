/* Главная: карта, карточка прихода, лента эпох */
(async function () {
  renderHeader('map');
  renderFooter();
  document.getElementById('intro').textContent = t('intro');
  document.getElementById('q').placeholder = t('searchPh');
  document.getElementById('q-label').textContent = t('searchPh');
  document.getElementById('why-title').textContent = t('whyTitle');
  document.getElementById('why1').textContent = t('why1');
  document.getElementById('why2').textContent = t('why2');
  document.getElementById('recent-title').textContent = t('recentTitle');
  document.getElementById('parishes-title').textContent = t('allParishes');
  document.getElementById('legend').innerHTML = `
    <span>${riteBadge('east', 18)}${esc(t('eastern'))}</span>
    <span>${riteBadge('latin', 18)}${esc(t('latin'))}</span>
    <span><span class="badge" style="background:conic-gradient(var(--gold) 0 60%, #CFC4AC 0)"></span>${esc(t('share'))}</span>
    <span><span class="badge" style="background:var(--grey)"></span>${esc(t('lost'))}</span>`;

  /* лента эпох: пока доступна только «Сейчас» */
  const ERA_READY = [false, false, false, false, false, true];
  const erasEl = document.getElementById('eras');
  const note = document.getElementById('era-note');
  erasEl.innerHTML = t('eras').map((name, i) => `<button type="button" data-i="${i}" aria-pressed="${i === 5}" class="${ERA_READY[i] ? '' : 'soon'}"><i></i><span>${esc(name)}</span><small>${esc(t('erasSub')[i])}</small></button>`).join('');
  erasEl.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    const i = +b.dataset.i;
    if (!ERA_READY[i]) { note.textContent = t('soon').replace('%', t('eras')[i]); return; }
    note.textContent = '';
    erasEl.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  });

  const map = L.map('map', { scrollWheelZoom: false, zoomControl: true }).setView([53.72, 27.51], 12);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);
  map.on('click', () => map.scrollWheelZoom.enable());

  const [places, recent] = await Promise.all([loadJSON('data/places.json'), loadJSON('data/recent.json')]);
  document.getElementById('recent').innerHTML = recent.map((r) => `<li>${esc(r.title)}<span>${esc(r.code)}</span></li>`).join('');
  document.getElementById('parish-list').innerHTML = places.map((p) => `<li><a href="${p.page ? 'prihod.html?p=' + encodeURIComponent(p.id) : '#'}"><img src="${esc(p.icon)}" alt="">${esc(pick(p.name))}</a></li>`).join('');

  const parishCache = {};
  let selected = null; let factIndex = 0;
  const markers = {};

  /* размер значков зависит от масштаба; близкие храмы при отдалении сливаются в кружок с числом */
  function sizeFor(z, p, sel) {
    if (z >= 12) return { size: sel ? 66 : p.coverage ? 52 : 40, label: true, badge: true };
    if (z >= 10) return { size: sel ? 40 : 32, label: false, badge: true };
    return { size: 22, label: false, badge: false };
  }
  function markerHtml(p, sel, z) {
    const { size, label, badge } = sizeFor(z, p, sel);
    const pct = Math.round((p.coverage || 0) * 100);
    const grey = !p.coverage;
    const pad = size < 30 ? 2 : 3;
    return `<button type="button" class="mk" style="transform:translate(-50%, -${size / 2 + pad}px)" aria-label="${esc(pick(p.name))}" title="${esc(pick(p.name))}">
      <span class="ring" style="width:${size}px;height:${size}px;padding:${pad}px;background:conic-gradient(var(--gold) 0 ${pct}%, #CFC4AC ${pct}% 100%)">
        <img src="${esc(p.icon)}" alt=""${grey ? ' style="filter:grayscale(1)"' : ''}>
        ${badge ? `<span class="rite" style="${size < 45 ? 'width:15px;height:15px;right:-4px;bottom:-4px;' : ''}background:${grey ? 'var(--grey)' : p.rite === 'latin' ? 'var(--blue)' : 'var(--red)'}"><svg width="${size < 45 ? 8 : 11}" height="${size < 45 ? 8 : 11}" viewBox="0 0 24 24" aria-hidden="true"><path d="${RITE_SVG[p.rite] || RITE_SVG.east}" fill="none" stroke="#FFFDF8" stroke-width="3" stroke-linecap="square"/></svg></span>` : ''}
      </span>
      ${label ? `<span class="lbl">${esc(pick(p.name))}</span>` : ''}</button>`;
  }
  const layer = L.layerGroup().addTo(map);
  function drawMarkers() {
    layer.clearLayers();
    const z = map.getZoom();
    const gap = z >= 12 ? 70 : z >= 10 ? 44 : 30;
    const pts = places.map((p) => ({ p, pt: map.latLngToLayerPoint([p.lat, p.lng]) }));
    const groups = [];
    pts.forEach((o) => {
      const g = groups.find((gr) => gr.pt.distanceTo(o.pt) < gap);
      if (g) g.items.push(o); else groups.push({ pt: o.pt, items: [o] });
    });
    groups.forEach((g) => {
      if (g.items.length === 1) {
        const p = g.items[0].p;
        const icon = L.divIcon({ className: '', html: markerHtml(p, selected === p.id, z), iconSize: [0, 0] });
        L.marker([p.lat, p.lng], { icon, zIndexOffset: selected === p.id ? 1000 : 0 }).addTo(layer).on('click', () => select(p.id));
      } else {
        const lat = g.items.reduce((s2, o) => s2 + o.p.lat, 0) / g.items.length;
        const lng = g.items.reduce((s2, o) => s2 + o.p.lng, 0) / g.items.length;
        const names = g.items.map((o) => pick(o.p.name)).join(', ');
        const icon = L.divIcon({ className: '', iconSize: [0, 0], html: `<button type="button" class="cl" aria-label="${esc(names)}" title="${esc(names)}">${g.items.length}</button>` });
        L.marker([lat, lng], { icon, zIndexOffset: 500 }).addTo(layer).on('click', () => {
          map.fitBounds(L.latLngBounds(g.items.map((o) => [o.p.lat, o.p.lng])).pad(0.8), { maxZoom: 14 });
        });
      }
    });
  }
  map.on('zoomend', drawMarkers);

  async function select(id) {
    selected = id; factIndex = 0; drawMarkers();
    const p = places.find((x) => x.id === id);
    if (!parishCache[id]) { try { parishCache[id] = await loadJSON(`data/parishes/${id}.json`); } catch (e) { parishCache[id] = { finds: [] }; } }
    renderCard(p, parishCache[id]);
  }

  function renderCard(p, data) {
    const card = document.getElementById('card');
    const pct = Math.round((p.coverage || 0) * 100);
    const status = p.coverage === 1 ? t('indexed') : p.coverage ? `${t('partly')} ${pct}%` : t('notPreserved');
    const finds = (data.finds || []);
    const f = finds.length ? finds[factIndex % finds.length] : null;
    const stats = p.stats ? `<dl class="stats">${['b', 'm', 'd'].map((k) => `<div><dt>${esc(t(k))}</dt><dd>${p.stats[k].toLocaleString('ru-RU')}</dd></div>`).join('')}</dl>` : '';
    card.innerHTML = `
      <div><h2>${esc(pick(p.name))}</h2><span class="church">${esc(pick(p.church))}</span></div>
      <span class="status"><span class="dot" style="background:conic-gradient(var(--gold) 0 ${pct}%, #CFC4AC 0)"></span>${esc(status)}${p.years ? ' · ' + esc(p.years) : ''}</span>
      ${stats}
      ${f ? `<figure class="quote"><figcaption><span><b class="${f.kind === 'fact' ? 'tag-fact' : 'tag-record'}">${esc(f.tag)}</b> · ${esc(f.date)}</span><button type="button" id="next-fact">${esc(t('another'))}</button></figcaption><blockquote>${esc(f.text)}</blockquote><span>${esc(f.source)}</span></figure>` : ''}
      ${p.page ? `<a class="btn-line" href="prihod.html?p=${encodeURIComponent(p.id)}">${esc(t('openParish'))}</a>` : ''}`;
    const nb = document.getElementById('next-fact');
    if (nb) nb.addEventListener('click', () => { factIndex++; renderCard(p, data); });
  }

  drawMarkers();
  if (places.length) {
    const bounds = L.latLngBounds(places.map((p) => [p.lat, p.lng]));
    map.fitBounds(bounds.pad(1.2), { maxZoom: 13 });
    const start = places[0];
    select(start.id).then(() => {
      const data = parishCache[start.id];
      if (data && data.finds && data.finds.length) { factIndex = Math.floor(Math.random() * data.finds.length); renderCard(start, data); }
    });
  }
})();
