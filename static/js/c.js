// /c: destaca o jogo do QR e conta a visita com jogo/mídia (docs: Pagina do QR (c), Cabecalhos e CSP).
// Regras: só aceita valores que já existem na página (slugs) ou na lista do build (mídias);
// nunca escreve valores da URL no HTML (sem innerHTML); sem JS, a página funciona igual.
(function () {
  'use strict';

  var raiz = document.querySelector('[data-c]');
  if (!raiz) return;

  var params = new URLSearchParams(location.search);
  var lista = raiz.querySelector('[data-c-jogos]');
  var cartoes = lista ? Array.prototype.slice.call(lista.querySelectorAll('[data-slug]')) : [];
  var midias = (raiz.getAttribute('data-midias') || '').split(' ');

  var jogo = params.get('jogo');
  var cartao = null;
  for (var i = 0; i < cartoes.length; i++) {
    if (cartoes[i].getAttribute('data-slug') === jogo) cartao = cartoes[i];
  }
  if (!cartao) jogo = null;

  var midia = params.get('midia');
  if (midias.indexOf(midia) === -1) midia = null;

  // 1. Destaque: o jogo do QR vai para o topo, com o selo.
  if (cartao) {
    lista.insertBefore(cartao, lista.firstChild);
    cartao.classList.add('c-jogo-destaque');
    var selo = cartao.querySelector('.c-selo');
    if (selo) selo.hidden = false;
    var capa = cartao.querySelector('img[loading="lazy"]');
    if (capa) capa.removeAttribute('loading');
  }

  // 2. Query string limpa (só valores válidos), usada no analytics e na troca de idioma.
  var limpa = new URLSearchParams();
  if (jogo) limpa.set('jogo', jogo);
  if (midia) limpa.set('midia', midia);
  var query = limpa.toString() ? '?' + limpa.toString() : '';

  var idioma = document.querySelector('a.idioma');
  if (idioma && query) {
    var destino = new URL(idioma.getAttribute('href'), location.href);
    destino.search = query;
    idioma.setAttribute('href', destino.pathname + destino.search);
  }

  // 3. GoatCounter: caminho com jogo/mídia validados; o count.js entra só depois disso.
  var endpoint = raiz.getAttribute('data-goatcounter');
  var caminho = (raiz.getAttribute('data-base') || '/c/') + query;
  raiz.setAttribute('data-contado', caminho); // conferido nos testes
  if (endpoint) {
    window.goatcounter = window.goatcounter || {};
    window.goatcounter.path = caminho;
    var s = document.createElement('script');
    s.async = true;
    s.src = '/js/count.js';
    s.setAttribute('data-goatcounter', endpoint);
    document.head.appendChild(s);
  }
})();
