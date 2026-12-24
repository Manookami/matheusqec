// Conta visitas e cliques de forma anônima (sem nome, e-mail, IP ou cookie de propaganda). Nada aqui pode travar o site:
// se qualquer coisa falhar, a loja continua igual. Dados: painel-sites (só no computador do Matheus).
(function () {
  var m = window.qec; if (!m) return;
  var txt = function (el) { return (el && el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 70); };
  var perto = function (el, s) { return el.closest ? el.closest(s) : null; };

  var viu = false;
  function chegou() { if (viu) return; viu = true; m.ev('pagina', {}, true); }
  document.prerendering ? document.addEventListener('prerenderingchange', chegou, { once: true }) : chegou();
  addEventListener('pageshow', function (e) { if (e.persisted) m.ev('pagina', { o: 'voltou' }, true); });

  function lugar(a) {
    if (perto(a, '.car')) return 'banner';
    if (perto(a, '.lupa')) return 'lupa';
    var s = perto(a, '[data-secao]');
    if (s) return s.dataset.secao;
    return document.querySelector('[data-busca-pagina]') ? 'busca' : 'lista';
  }
  var dentro = 0;
  function clique(e) {
    if (e.defaultPrevented || (e.type === 'auxclick' && e.button !== 1)) return; // banner do lado só gira, não abre
    var a = perto(e.target, 'a,button,summary'); if (!a) return;
    if (a.dataset.p) return m.ev('produto', { i: a.dataset.p, o: lugar(a), v: a.dataset.preco || '' }, true);
    if (perto(a, '.ordem')) return m.ev('ordem', { v: txt(a) });
    if (perto(a, '.chips')) return m.ev('filtro', { o: 'categoria', v: txt(a) });
    if (a.hasAttribute('data-limpar')) return m.ev('filtro', { o: 'limpar', v: 'Limpar filtros' });
    if (a.hasAttribute('data-tema') || a.hasAttribute('data-vira-tema')) return m.ev('botao', { v: 'Tema: ' + (a.dataset.tema || 'claro/escuro') });
    if (a.hasAttribute('data-lupa')) return m.ev('botao', { v: 'Abriu a lupa' });
    if (a.hasAttribute('data-menu')) return m.ev('botao', { v: 'Abriu o menu' });
    if (a.tagName === 'SUMMARY') return m.ev('botao', { v: 'Abriu os filtros' });
    if (perto(a, '.pts')) return m.ev('botao', { v: 'Trocou o banner' });
    if (a.classList.contains('vai')) return m.ev('botao', { v: 'Seta da fileira', o: lugar(a) });
    if (a.tagName === 'A' && /youtube\.com|youtu\.be/.test(a.href)) return m.ev('botao', { v: 'Ver o canal' }, true);
    if (a.tagName === 'A' && a.host === location.host) dentro = Date.now(); // vai pra outra página do próprio site
    if (a.tagName === 'A' && a.host === location.host) return m.ev('nav', {
      i: a.pathname, v: a.classList.contains('ver') ? 'Ver todos' : txt(a),
      o: perto(a, '.cats') ? 'topo' : perto(a, '.menu') ? 'menu' : a.classList.contains('ver') ? 'ver-todos' : 'link' }, true);
  }
  document.addEventListener('click', clique);
  document.addEventListener('auxclick', clique);

  document.addEventListener('change', function (e) {
    var c = e.target;
    if (c.name === 'faixa') m.ev('filtro', { o: 'preco', v: txt(c.parentNode.querySelector('span')) });
    if (c.hasAttribute && c.hasAttribute('data-so-desconto') && c.checked) m.ev('filtro', { o: 'desconto', v: txt(c.parentNode.querySelector('b')) });
  });

  // busca: só quando a pessoa para de digitar. Nada que pareça e-mail, telefone ou documento sai daqui
  var espera, ultima = '';
  function anota(campo) {
    var x = campo.value.trim().toLowerCase().slice(0, 50);
    if (x.length < 2 || x === ultima || /@|\d{7,}/.test(x.replace(/[\s.()-]/g, ''))) return;
    ultima = x;
    var lupa = perto(campo, '.lupa'), n = lupa ? lupa.querySelectorAll('.res a').length : document.querySelectorAll('.card:not([hidden])').length;
    m.ev('busca', { v: x, o: n ? 'achou' : 'nada' });
  }
  document.addEventListener('input', function (e) {
    if (e.target.type !== 'search') return;
    clearTimeout(espera); espera = setTimeout(function () { anota(e.target); }, 1500);
  });

  // tempo na página (só com ela aberta na tela) e até onde desceu
  var t0 = document.hidden ? 0 : Date.now(), soma = 0, fundo = Math.min(100, Math.round(100 * innerHeight / document.documentElement.scrollHeight)), enviado = 0;
  addEventListener('scroll', function () {
    var d = document.documentElement; fundo = Math.max(fundo, Math.min(100, Math.round(100 * (scrollY + innerHeight) / d.scrollHeight)));
  }, { passive: true });
  function pausa() {
    if (t0) { soma += Date.now() - t0; t0 = 0; }
    var s = Math.round(soma / 1000);
    if (s > enviado) { m.ev('saida', { v: String(Math.min(s - enviado, 3600)), o: String(fundo) }); enviado = s; }
    // trocando de página dentro do site o navegador descarta o envio: guarda e a próxima página manda
    Date.now() - dentro < 5000 ? m.fica() : m.manda();
  }
  document.addEventListener('visibilitychange', function () { document.hidden ? pausa() : t0 = t0 || Date.now(); });
  addEventListener('pagehide', pausa);
  setInterval(m.manda, 5000);
})();
