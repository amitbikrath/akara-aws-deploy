// Inlined first in the homepage shell (layout.tsx fills in __EARLY__ at build time
// from lib.jsx and shop-page.jsx, so nothing is typed twice).
//
// 1. Meta pixel: counts the visit before any app file is asked for. lib.js and
//    ak-track.js skip their own copies when window.fbq exists.
// 2. The product in the address (an ad link): asked for now, not after 15 scripts.
//    shop-page.js uses the answer only when the query text is the one it would
//    send itself; an old shell with a newer shop-page falls back by itself.
// 3. Fonts: the stylesheet no longer holds the first paint.
(function(){
  var E = __EARLY__;
  // Old product links: take the shop address BEFORE the pixel starts. The pixel counts
  // every later address change as another PageView (app.jsx does this same move).
  try{
    var pm = /^\/products\/([^\/]+)\/?$/.exec(location.pathname);
    if (pm) history.replaceState(null, '', '/shop/' + pm[1] + location.search + location.hash);
  }catch(e){}
  try{
    if (!window.fbq){
      var fbq = window.fbq = function(){ fbq.callMethod ? fbq.callMethod.apply(fbq, arguments) : fbq.queue.push(arguments); };
      if (!window._fbq) window._fbq = fbq;
      fbq.push = fbq; fbq.loaded = true; fbq.version = '2.0'; fbq.queue = [];
      fbq('set', 'autoConfig', false, E.pixel);
      fbq('init', E.pixel);
      fbq('track', 'PageView');
      var px = document.createElement('script');
      px.id = 'ak-meta'; px.async = true; px.src = 'https://connect.facebook.net/en_US/fbevents.js';
      document.head.appendChild(px);
    }
  }catch(e){}
  try{
    var m = /^\/(?:shop|products)\/([^\/?#]+)\/?$/.exec(location.pathname);
    var us = /[?&]region=us\b/i.test(location.search);
    try{ us = us || (localStorage.getItem('akara_region') === 'US' && !/[?&]region=in\b/i.test(location.search)); }catch(e){}
    if (m && !us && window.fetch){
      var handle = decodeURIComponent(m[1]);
      var node = fetch(E.url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Shopify-Storefront-Access-Token': E.token },
        body: JSON.stringify({ query: E.query, variables: { h: handle } })
      }).then(function(r){ if (!r.ok) throw 0; return r.json(); })
        .then(function(j){ if (j.errors && j.errors.length) throw 0; return (j.data && j.data.product) || null; });
      window.__akLanded = { handle: handle, query: E.query, node: node };
      node.then(function(n){
        var f = n && n.featuredImage && n.featuredImage.url;
        if (!f || !/^https:\/\/cdn\.shopify\.com\//.test(f) || /[?&]width=/.test(f)) return;
        var first = n.media && n.media.nodes && n.media.nodes[0];
        if (!first || !first.image || first.image.url !== f) return;
        var l = document.createElement('link');
        l.rel = 'preload'; l.as = 'image'; l.setAttribute('fetchpriority', 'high');
        l.href = f + (f.indexOf('?') < 0 ? '?' : '&') + 'width=1200';
        document.head.appendChild(l);
      }).catch(function(){});
    }
  }catch(e){}
  // The panchang sky engine (46 KB): the hero line retries until it is here. Shop pages
  // get it last.
  function sky(){
    var a = document.createElement('script');
    a.async = true; a.src = '/akara/vendor/astronomy-engine-2.1.19.min.js';
    document.head.appendChild(a);
  }
  if (/^\/(shop|products)(\/|$)/.test(location.pathname)) window.addEventListener('load', sky); else sky();
  var c = document.createElement('link');
  c.rel = 'stylesheet'; c.href = E.fonts; c.media = 'print';
  c.onload = function(){ c.media = 'all'; };
  document.head.appendChild(c);
})();
