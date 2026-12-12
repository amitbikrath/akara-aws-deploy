// One AKARA seal maker for posts and posters. akSeal(variant, id, {acc, bg, base}) -> {svg, img}
// base = path prefix to the brand folder ('brand/' for decks, '../../brand/' for posters).
// Lettering and inner ring are the MAIN LOGO's own pixels (brand/akara-letters.png, brand/akara-ring.png,
// cut from AKARA BRAND/logos/main/akara-logo-main.png): same font, spacing and distance to the ring.
// Main logo geometry on a 200 box: letters r 53-69, ring r 84-88, disc r 100.
// variants: ink (smoked black glass), ring (flat gold line), ivory (ivory enamel + gold bezel),
//           pearl (pearl glass + gold bezel), wax (light wax stamp)
window.akSeal = function (v, id, o) {
  o = o || {}; const acc = o.acc || '#a8321f', base = o.base || 'brand/';
  const mk = (n, f) => `<mask id="${n}${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><image href="${base}${f}" width="200" height="200"/></mask>`;
  const masks = mk('lm', 'akara-letters.png') + mk('rm', 'akara-ring.png');
  const fill = (m, col, extra = '') => `<rect width="200" height="200" fill="${col}" mask="url(#${m}${id})" ${extra}/>`;
  const letters = col => fill('lm', col);
  const ring = col => fill('rm', col);
  // pressed-in letters: dark edge above, light edge below, colour on top
  const deboss = (col, dk, lt) => `<g transform="translate(0 -0.7)" opacity=".5">${letters(dk)}</g><g transform="translate(0 0.8)" opacity=".85">${letters(lt)}</g>${letters(col)}`;
  const gold = `<linearGradient id="au${id}" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#fbefc4"/><stop offset=".22" stop-color="#d9ad52"/><stop offset=".45" stop-color="#8c6524"/>
<stop offset=".62" stop-color="#f3dc98"/><stop offset=".8" stop-color="#b8892f"/><stop offset="1" stop-color="#6e4c18"/></linearGradient>`;
  const shadow = (c, a) => `<filter id="sh${id}" x="-25%" y="-25%" width="150%" height="150%"><feDropShadow dx="0" dy="3" stdDeviation="3.5" flood-color="${c}" flood-opacity="${a}"/></filter>`;
  const gloss = `<radialGradient id="gl${id}" cx="38%" cy="22%" r="55%"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".55" stop-color="#fff" stop-opacity=".18"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>`;
  const bezel = `<circle cx="100" cy="100" r="97.5" fill="none" stroke="url(#au${id})" stroke-width="5"/>
<circle cx="100" cy="100" r="100" fill="none" stroke="#5a3d12" stroke-opacity=".5" stroke-width=".8"/>
<circle cx="100" cy="100" r="94.9" fill="none" stroke="#5a3d12" stroke-opacity=".4" stroke-width=".6"/>
<path d="M 28 54 A 86 86 0 0 1 120 10" fill="none" stroke="#fffaf0" stroke-opacity=".85" stroke-width="1.6" stroke-linecap="round"/>`;
  let svg, img = base + 'crystal-gold-tight.png';
  if (v === 'ring') {
    const col = '#c8a15a';
    svg = `<defs>${masks}</defs>${ring(col)}${letters(col)}`;
  } else if (v === 'ink') {
    svg = `<defs>${masks}${gold}${shadow('#000', .45)}
<radialGradient id="gg${id}" cx="38%" cy="30%" r="62%"><stop offset="0" stop-color="#3b342c"/><stop offset=".6" stop-color="#1c1915"/><stop offset="1" stop-color="#0a0908"/></radialGradient>
<linearGradient id="hl${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="bl${id}"><feGaussianBlur stdDeviation="2.2"/></filter><clipPath id="cp${id}"><circle cx="100" cy="100" r="99"/></clipPath></defs>
<circle cx="100" cy="100" r="99" fill="url(#gg${id})" filter="url(#sh${id})"/>
<g clip-path="url(#cp${id})"><path d="M 20 92 A 80 80 0 0 1 180 92 A 92 66 0 0 0 20 92 Z" fill="url(#hl${id})" opacity=".45"/>
<path d="M 44 172 A 82 82 0 0 0 156 172" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="2.5" filter="url(#bl${id})"/></g>
<circle cx="100" cy="100" r="99.4" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width=".8"/>
${ring('url(#au' + id + ')')}${letters('#d9b26a')}`;
  } else if (v === 'ivory') {
    svg = `<defs>${masks}${gold}${gloss}${shadow('#5a3a14', .35)}
<radialGradient id="iv${id}" cx="42%" cy="34%" r="70%"><stop offset="0" stop-color="#fffdf6"/><stop offset=".6" stop-color="#f3ead6"/><stop offset="1" stop-color="#d9c8a4"/></radialGradient></defs>
<circle cx="100" cy="100" r="99" fill="url(#iv${id})" filter="url(#sh${id})"/>
<ellipse cx="86" cy="56" rx="62" ry="34" fill="url(#gl${id})" opacity=".8"/>
${bezel}${ring('url(#au' + id + ')')}${deboss('#9a7128', '#5a3d12', '#fffaf0')}`;
  } else if (v === 'pearl') {
    svg = `<defs>${masks}${gold}${gloss}${shadow('#5a3a14', .3)}
<radialGradient id="pe${id}" cx="40%" cy="32%" r="75%"><stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="#f7eef0"/>
<stop offset=".6" stop-color="#eef0ec"/><stop offset=".82" stop-color="#f1e3cf"/><stop offset="1" stop-color="#d8c6b4"/></radialGradient>
<linearGradient id="ir${id}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#f4c9c0" stop-opacity=".35"/><stop offset=".5" stop-color="#cfe0e6" stop-opacity=".25"/><stop offset="1" stop-color="#f3dfa6" stop-opacity=".35"/></linearGradient></defs>
<circle cx="100" cy="100" r="99" fill="url(#pe${id})" filter="url(#sh${id})"/>
<circle cx="100" cy="100" r="94" fill="url(#ir${id})"/>
<ellipse cx="84" cy="52" rx="64" ry="32" fill="url(#gl${id})"/>
${bezel}${ring('url(#au' + id + ')')}${deboss(acc, '#3a2412', '#ffffff')}`;
  } else if (v === 'wax') {
    svg = `<defs>${masks}${gloss}${shadow('#5a2a14', .35)}
<radialGradient id="wx${id}" cx="40%" cy="34%" r="70%"><stop offset="0" stop-color="#fff4ea"/><stop offset=".45" stop-color="color-mix(in srgb, ${acc} 22%, #fbefe2)"/>
<stop offset="1" stop-color="color-mix(in srgb, ${acc} 55%, #e9d2bd)"/></radialGradient>
<filter id="ed${id}" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="11"/>
<feDisplacementMap in="SourceGraphic" scale="9"/></filter></defs>
<g filter="url(#sh${id})"><circle cx="100" cy="100" r="98" fill="url(#wx${id})" filter="url(#ed${id})"/></g>
<ellipse cx="84" cy="54" rx="56" ry="28" fill="url(#gl${id})" opacity=".55"/>
${ring('color-mix(in srgb, ' + acc + ' 70%, #3a1a0e)')}${deboss('color-mix(in srgb, ' + acc + ' 85%, #3a1a0e)', '#4a1f10', '#fff6ee')}`;
  }
  return { svg, img };
};
