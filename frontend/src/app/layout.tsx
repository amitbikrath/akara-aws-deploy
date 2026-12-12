import type { Metadata } from 'next';
import fs from 'fs';
import path from 'path';

// The real akara.studio UI is the React bundle at public/akara/*.jsx, compiled
// to public/akara/js/*.js by scripts/build-jsx.mjs (no Babel in the browser).
// This layout is ONLY the shell that loads it — keep the script list below in
// lockstep with public/akara/akara.html and index.html (scripts/check-site.mjs).
// Missing a script here renders a blank page: app.jsx references components
// defined by the earlier files.
const AKARA_SCRIPTS = [
  '/akara/js/tweaks-panel.js',
  '/akara/js/lib.js',
  '/akara/js/protected-image.js',
  '/akara/js/auth.js',
  '/akara/js/panchang.js',
  '/akara/js/nav-hero.js',
  '/akara/js/lightbox.js',
  '/akara/js/wallpapers.js',
  '/akara/js/gallery.js',
  '/akara/js/shop.js',
  '/akara/js/shop-page.js',
  '/akara/js/music-story.js',
  '/akara/js/socials.js',
  '/akara/js/footer.js',
  '/akara/js/app.js',
];

// Site CSS inlined at build time — mirrors the live prerendered head. Classes
// used by the jsx bundle must exist here even if akara/index.html also
// declares them: these are two different documents at runtime.
const siteCss = fs.readFileSync(
  path.join(process.cwd(), 'src/app/akara-site.css'),
  'utf8'
);

// Re-loads app scripts that came back empty from a broken cache. Inlined (never
// a file of its own) and placed before every script it watches.
const BOOT_RESCUE = fs.readFileSync(
  path.join(process.cwd(), 'src/app/boot-rescue.js'),
  'utf8'
);

// The old globals.css (Tailwind reset) as compiled text. It was a separate file
// that held the first paint; inlined ahead of siteCss it costs no request and
// keeps the same cascade order.
const baseCss = fs.readFileSync(
  path.join(process.cwd(), 'src/app/shell-base.css'),
  'utf8'
);

const FONTS =
  'https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@300;400;500&display=swap';

// early.js needs the store address and the exact product query. Read them out
// of the app's own files; a build that cannot find one must stop.
function earlyScript(): string {
  const read = (f: string) => fs.readFileSync(path.join(process.cwd(), 'public/akara', f), 'utf8');
  const find = (src: string, re: RegExp, what: string) => {
    const m = src.match(re);
    if (!m) throw new Error('early.js: cannot find ' + what);
    return m[1];
  };
  const lib = read('lib.jsx');
  const shop = read('shop-page.jsx');
  const store = find(lib, /const AKARA_SHOPIFY = \{([\s\S]*?)\};/, 'AKARA_SHOPIFY');
  const str = (k: string) => find(store, new RegExp(k + ':\\s*"([^"]+)"'), k);
  const fields = find(shop, /const PRODUCT_FIELDS = `([\s\S]*?)`;/, 'PRODUCT_FIELDS');
  const one = find(shop, /const ONE_PRODUCT_QUERY = `([\s\S]*?)`;/, 'ONE_PRODUCT_QUERY')
    .replace('${PRODUCT_FIELDS}', fields);
  // Same text as akInContext() in lib.jsx.
  const i = one.indexOf('{');
  const query = one.slice(0, i) + ' @inContext(country: IN) ' + one.slice(i);
  const data = {
    pixel: find(lib, /fbq\("init", "(\d+)"\)/, 'pixel id'),
    url: `https://${str('domain')}/api/${str('version')}/graphql.json`,
    token: str('token'),
    query,
    fonts: FONTS,
  };
  return fs
    .readFileSync(path.join(process.cwd(), 'src/app/early.js'), 'utf8')
    .replace(/^(\/\/.*\n)+/, '')
    .replace('__EARLY__', () => JSON.stringify(data).replace(/</g, '\\u003c'));
}
const EARLY = earlyScript();

// Read by auth.jsx and lib.jsx. Copied from the live prerender (2026-07-04).
const AUTH_CONFIG =
  'window.__AKARA_API_BASE = "";window.__AKARA_AUTH = {"hostedUI":"https://auth.akara.studio","clientId":"tdvllhi43hnfi1ibn21an410d","redirectUri":"https://www.akara.studio/auth/callback","logoutUri":"https://www.akara.studio/","scope":"openid email profile"};';

export const metadata: Metadata = {
  title: 'Akara — Awaken the Inner Sanatani',
  description: 'Sacred art for your screen — calm, cinematic, and rooted in dharma.',
  icons: { icon: '/akara/assets/akara-icon-round-144.png' },
  openGraph: {
    title: 'Akara — Awaken the Inner Sanatani',
    description: 'Sacred art for your screen — calm, cinematic, and rooted in dharma.',
    images: ['https://www.akara.studio/akara/assets/akara-banner.png'],
    type: 'website',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Akara — Awaken the Inner Sanatani',
    description: 'Sacred art for your screen — calm, cinematic, and rooted in dharma.',
    images: ['https://www.akara.studio/akara/assets/akara-banner.png'],
  },
  metadataBase: new URL('https://www.akara.studio'),
  alternates: { canonical: 'https://www.akara.studio/' },
  other: { 'p:domain_verify': '8d0c230707a61a448c9ac709ac1f6ada' },
};

// Organization + WebSite labels for search engines (the home page says who Akara is).
const SITE_LD = JSON.stringify({
  '@context': 'https://schema.org',
  '@graph': [
    { '@type': 'Organization', '@id': 'https://www.akara.studio/#org', name: 'Akara', url: 'https://www.akara.studio/',
      logo: 'https://www.akara.studio/akara/assets/akara-icon-round.png',
      description: 'Devotional art studio in Pune: Hindu deity art as wallpapers, prints, wall art, apparel and songs.',
      address: { '@type': 'PostalAddress', addressLocality: 'Pune', addressRegion: 'Maharashtra', addressCountry: 'IN' },
      sameAs: ['https://www.instagram.com/akaraxstudio/', 'https://x.com/Akara__1'] },
    { '@type': 'WebSite', '@id': 'https://www.akara.studio/#site', name: 'Akara', url: 'https://www.akara.studio/',
      publisher: { '@id': 'https://www.akara.studio/#org' } },
  ],
}).replace(/</g, '\\u003c');

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        <script dangerouslySetInnerHTML={{ __html: EARLY }} />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <style dangerouslySetInnerHTML={{ __html: baseCss }} />
        <style dangerouslySetInnerHTML={{ __html: siteCss }} />
        <script dangerouslySetInnerHTML={{ __html: BOOT_RESCUE }} />
        <script dangerouslySetInnerHTML={{ __html: AUTH_CONFIG }} />
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: SITE_LD }} />
      </head>
      <body>
        {children}
        <div className="grain" />
        <script src="/akara/vendor/react-18.3.1.production.min.js" />
        <script src="/akara/vendor/react-dom-18.3.1.production.min.js" />
        {AKARA_SCRIPTS.map(src => (
          <script key={src} src={src} />
        ))}
      </body>
    </html>
  );
}
