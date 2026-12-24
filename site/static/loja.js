// Qual Eu Compro? · comportamento da loja (sem dependências)
(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var raiz = document.documentElement, escuroNoAparelho = matchMedia('(prefers-color-scheme: dark)');
  var calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- tema: segue o aparelho, a não ser que a pessoa escolha ---------- */
  function lerTema() { try { return localStorage.getItem('tema') || 'sistema'; } catch (e) { return 'sistema'; } }
  function aplicaTema() {
    var t = lerTema(), claro = t === 'claro' || (t === 'sistema' && !escuroNoAparelho.matches);
    raiz.classList.toggle('claro', claro);
    $$('[data-tema]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.tema === t); });
    $$('[data-vira-tema] svg').forEach(function (s, i) { s.toggleAttribute('hidden', (i === 0) !== claro); });
  }
  function guardaTema(t) { try { localStorage.setItem('tema', t); } catch (e) {} aplicaTema(); }
  $$('[data-tema]').forEach(function (b) { b.addEventListener('click', function () { guardaTema(b.dataset.tema); }); });
  $$('[data-vira-tema]').forEach(function (b) { b.addEventListener('click', function () { guardaTema(raiz.classList.contains('claro') ? 'escuro' : 'claro'); }); });
  escuroNoAparelho.addEventListener('change', aplicaTema);
  aplicaTema();

  function jaViu(k) { try { var v = sessionStorage.getItem(k); sessionStorage.setItem(k, 1); return v; } catch (e) { return false; } }

  /* ---------- fileiras que andam para o lado (categorias e produtos): setas só quando tem mais ---------- */
  $$('[data-anda]').forEach(function (caixa) {
    var f = $('[data-fila]', caixa);
    function confere() {
      var max = f.scrollWidth - f.clientWidth;
      caixa.classList.toggle('mais-esq', f.scrollLeft > 6);
      caixa.classList.toggle('mais-dir', f.scrollLeft < max - 6);
    }
    $$('.vai', caixa).forEach(function (b) {
      b.addEventListener('click', function () { f.scrollBy({ left: (b.classList.contains('dir') ? 1 : -1) * f.clientWidth * .8, behavior: calmo ? 'auto' : 'smooth' }); });
    });
    var ativa = f.classList.contains('cats') && $('.on', f);
    if (ativa) f.scrollLeft = ativa.offsetLeft - (f.clientWidth - ativa.offsetWidth) / 2;
    f.addEventListener('scroll', confere, { passive: true });
    addEventListener('resize', confere);
    confere();
    // só nas categorias: a fileira dá uma puxadinha ao abrir, mostrando que continua
    if (f.classList.contains('cats') && caixa.classList.contains('mais-dir') && f.scrollLeft < 6 && !calmo && !jaViu('dica')) {
      f.classList.add('dica');
      ['touchstart', 'pointerdown', 'scroll'].forEach(function (ev) { f.addEventListener(ev, function () { f.classList.remove('dica'); }, { once: true, passive: true }); });
    }
    if (document.fonts) document.fonts.ready.then(confere);
  });

  /* ---------- ícones: cada um tem a sua animação ao passar o mouse ou tocar ---------- */
  $$('[data-i]').forEach(function (a) {
    function anda() { a.classList.remove('anda'); void a.offsetWidth; a.classList.add('anda'); }
    a.addEventListener('pointerenter', anda);
    a.addEventListener('pointerdown', anda);
  });

  /* ---------- banners ---------- */
  var car = $('.car');
  if (car) {
    var slides = $$('.slide', car), pts = $$('.pts button', car), n = slides.length, atual = 0, relogio, TEMPO = 5000;
    var mostra = function (i) {
      atual = (i + n) % n;
      slides.forEach(function (s, k) {
        var d = (k - atual + n) % n; if (d > n / 2) d -= n;
        s.style.setProperty('--d', d); s.dataset.d = d; s.inert = d !== 0 && innerWidth < 900;
      });
      pts.forEach(function (p, k) { p.classList.toggle('on', k === atual); });
      agenda();
    };
    var agenda = function () { clearTimeout(relogio); if (!calmo && !car.classList.contains('pausa')) relogio = setTimeout(function () { document.hidden ? agenda() : mostra(atual + 1); }, TEMPO); };
    car.style.setProperty('--tempo', TEMPO + 'ms');
    pts.forEach(function (p, k) { p.addEventListener('click', function () { mostra(k); }); });
    car.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { car.classList.add('pausa'); clearTimeout(relogio); } });
    car.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') { car.classList.remove('pausa'); mostra(atual); } });
    var x0 = null, arrastou = false;
    car.addEventListener('pointerdown', function (e) { x0 = e.clientX; arrastou = false; });
    addEventListener('pointerup', function (e) {
      if (x0 === null) return;
      var dx = e.clientX - x0; x0 = null;
      if (Math.abs(dx) > 40) { arrastou = true; mostra(atual + (dx < 0 ? 1 : -1)); }
    });
    addEventListener('pointercancel', function () { x0 = null; });
    car.addEventListener('dragstart', function (e) { e.preventDefault(); });
    car.addEventListener('click', function (e) {
      var s = e.target.closest('.slide');
      if (arrastou) { e.preventDefault(); arrastou = false; } else if (s && s.dataset.d !== '0') { e.preventDefault(); mostra(slides.indexOf(s)); }
    });
    mostra(0);
  }

  /* ---------- cartões entram conforme a página desce ---------- */
  if ('IntersectionObserver' in window && !calmo) {
    var olho = new IntersectionObserver(function (es) {
      es.filter(function (e) { return e.isIntersecting; }).forEach(function (e, i) { e.target.style.setProperty('--n', i); e.target.classList.add('viu'); olho.unobserve(e.target); });
    }, { rootMargin: '0px 0px -4% 0px' });
    $$('.card').forEach(function (c) { c.classList.add('surge'); olho.observe(c); });
  }

  /* ---------- filtros dos cartões: categoria (ofertas), busca, faixa de preço e só desconto ---------- */
  var limpa = function (x) { return x.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim(); };
  var cartoes = $$('.card'), estado = { cat: '', busca: '', faixa: '', soDesconto: false }, paginaBusca = $('[data-busca-pagina]');
  function passa(c) {
    if (estado.cat && c.dataset.cat !== estado.cat) return false;
    if (paginaBusca && !estado.busca) return false; // página de busca vazia: nada até digitar
    // todas as palavras precisam aparecer, em qualquer ordem: "tv 55 samsung"
    if (estado.busca && !estado.busca.split(/\s+/).every(function (w) { return c.dataset.busca.indexOf(w) >= 0; })) return false;
    if (estado.faixa) { var p = parseFloat(c.dataset.preco), f = estado.faixa.split('-'); if (!(p > +f[0] && p <= +f[1])) return false; }
    return !estado.soDesconto || +c.dataset.desc > 0;
  }
  function aplica() {
    var vis = 0;
    cartoes.forEach(function (c) { var ok = passa(c); c.hidden = !ok; if (ok) vis++; });
    $$('[data-secao]').forEach(function (s) { s.hidden = !$('.card:not([hidden])', s); });
    var v = $('#vazio'), n = $('[data-contagem]');
    if (v) v.hidden = vis > 0 || (paginaBusca && !estado.busca);
    if (n) n.textContent = vis;
  }
  $$('.chips button').forEach(function (b) {
    b.addEventListener('click', function () { $$('.chips button').forEach(function (x) { x.classList.toggle('on', x === b); }); estado.cat = b.dataset.cat; aplica(); });
  });
  $$('input[name="faixa"]').forEach(function (r) { r.addEventListener('change', function () { estado.faixa = r.value; aplica(); }); });
  var so = $('[data-so-desconto]'), limpar = $('[data-limpar]'), caixaFiltros = $('details.filtros');
  if (caixaFiltros && innerWidth < 900) caixaFiltros.open = false; // no celular começam recolhidos
  if (so) so.addEventListener('change', function () { estado.soDesconto = so.checked; aplica(); });
  if (limpar) limpar.addEventListener('click', function () {
    estado.faixa = ''; estado.soDesconto = false; so.checked = false;
    $('input[name="faixa"][value=""]').checked = true; aplica();
  });
  var formPg = $('.busca-pg');
  if (formPg) {
    var campoPg = $('input', formPg);
    cartoes.forEach(function (c) { c.dataset.busca = limpa(c.dataset.busca); });
    var buscaPg = function () {
      var x = campoPg.value.trim(); estado.busca = limpa(x);
      $('[data-termo]').textContent = x ? '“' + x + '”' : 'Buscar';
      history.replaceState(null, '', x ? '?q=' + encodeURIComponent(x) : location.pathname); aplica();
    };
    campoPg.value = new URLSearchParams(location.search).get('q') || '';
    campoPg.addEventListener('input', buscaPg);
    formPg.addEventListener('submit', function (e) { e.preventDefault(); campoPg.blur(); });
    buscaPg(); if (!campoPg.value) campoPg.focus();
  }
  $$('.ordem button').forEach(function (b) {
    b.addEventListener('click', function () {
      $$('.ordem button').forEach(function (x) { x.classList.toggle('ativo', x === b); });
      var o = b.dataset.ordem, l = cartoes.slice(), pr = function (c, semPreco) { return c.dataset.preco ? +c.dataset.preco : semPreco; };
      if (o === 'menor') l.sort(function (a, z) { return pr(a, 1e9) - pr(z, 1e9); });
      if (o === 'maior') l.sort(function (a, z) { return pr(z, 0) - pr(a, 0); });
      if (o === 'desconto') l.sort(function (a, z) { return z.dataset.desc - a.dataset.desc; });
      $('.cat-corpo .g').append.apply($('.cat-corpo .g'), l);
    });
  });

  /* ---------- menu das 3 barrinhas ---------- */
  var menu = $('.menu');
  function fechaMenu() {
    if (calmo) return menu.close();
    menu.classList.add('sai');
    setTimeout(function () { menu.classList.remove('sai'); menu.close(); }, 210);
  }
  $('[data-menu]').addEventListener('click', function () { menu.showModal(); });
  menu.addEventListener('click', function (e) { if (e.target === menu || e.target.closest('[data-fecha], nav a')) fechaMenu(); });
  menu.addEventListener('cancel', function (e) { e.preventDefault(); fechaMenu(); });

  /* ---------- busca (lupa) ---------- */
  var lupa = $('.lupa'), campo = $('input', lupa), res = $('.res', lupa);
  var itens = null; // a lista (busca.json) só é baixada quando a pessoa abre a lupa
  function carrega() {
    if (itens) return;
    itens = [];
    fetch(lupa.dataset.itens).then(function (r) { return r.json(); }).then(function (l) {
      var meu = lupa.dataset.lado;
      itens = l.map(function (p) { return { n: p[0], p: p[1], img: p[2], u: p[3], meu: p[4].split(' ').indexOf(meu) >= 0, b: limpa(p[0] + ' ' + p[5]), id: p[6] }; });
      itens.sort(function (a, z) { return z.meu - a.meu; }); busca();
    }).catch(function () { itens = null; });
  }
  function busca() {
    var t = limpa(campo.value); res.textContent = '';
    if (!t || !itens || !itens.length) return;
    var ps = t.split(/\s+/), achou = itens.filter(function (x) { return ps.every(function (w) { return x.b.indexOf(w) >= 0; }); });
    achou.slice(0, 12).forEach(function (x, i) {
      var a = document.createElement('a'), im = new Image(), s = document.createElement('span'), b = document.createElement('b');
      a.href = x.u; a.target = '_blank'; a.rel = 'sponsored nofollow noopener';
      a.dataset.p = x.id; a.style.setProperty('--n', i); im.src = x.img; im.alt = ''; s.textContent = x.n; b.textContent = x.p; a.append(im, s, b); res.append(a);
    });
    if (achou.length > 12) { var m = document.createElement('a'); m.className = 'mais'; m.href = $('form', lupa).getAttribute('action') + '?q=' + encodeURIComponent(campo.value.trim()); m.textContent = 'Ver os ' + achou.length + ' resultados'; res.append(m); }
    if (!achou.length) { var p = document.createElement('p'); p.textContent = 'Nenhum produto encontrado. Tente outra palavra.'; res.append(p); }
  }
  $$('[data-lupa]').forEach(function (b) { b.addEventListener('click', function (e) { e.preventDefault(); carrega(); lupa.showModal(); campo.focus(); }); });
  campo.addEventListener('input', busca);
  campo.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.preventDefault(); lupa.close(); } });
  $('form', lupa).addEventListener('submit', function (e) { if (!campo.value.trim()) e.preventDefault(); });
  lupa.addEventListener('click', function (e) { if (e.target === lupa || e.target.closest('[data-fecha]')) lupa.close(); });
})();
