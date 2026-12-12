// The homepage is just the mount point — the entire UI is rendered into #root
// by the React bundle that layout.tsx loads from public/akara/js/*.js.
//
// #root starts with the boot veil (styles: .ak-boot in akara-site.css). The
// app's first render clears #root, and app.jsx fades a copy of the veil out.
// dangerouslySetInnerHTML makes #root opaque to Next's hydration, so Next
// never fights the app over what is inside it.
const BOOT_HTML =
  '<div class="ak-boot" role="status" aria-label="Akara is loading">' +
  '<div class="ak-boot-in">' +
  '<p class="ak-boot-kicker">Akara · Vol. 01 · Dharma Season</p>' +
  '<div class="ak-boot-rule" aria-hidden="true"><i></i><b></b><i></i></div>' +
  '<h1 class="ak-boot-mark">Akara<span style="position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0"> — devotional art, wallpapers, prints and songs from Pune</span></h1>' +
  '<p class="ak-boot-dek">' +
  '<span>The edition is being set in type.</span>' +
  '<span>The line is slow — the pages are still arriving.</span>' +
  '<span>If nothing opens, pull down to refresh.</span>' +
  '</p></div>' +
  // Read by search engines and screen readers before the app loads; hidden from view, so the veil looks the same.
  '<div style="position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0">' +
  '<p>Akara is a devotional art studio in Pune. We paint the Hindu deities from the old iconography: Śiva, Kṛṣṇa, Gaṇeśa, Durgā, Lakṣmī, Hanumān and more. ' +
  'Keep the art as free phone and desktop wallpapers, hang it as prints and wall art, wear it on tees and hoodies, and listen to our devotional songs.</p>' +
  '<nav aria-label="Akara"><a href="/darshan">Darśana — the art gallery</a> <a href="/shop">Shop prints, wall art and tees</a> ' +
  '<a href="/artifacts">Artifacts — stotras and pūjās</a> <a href="/rudrashtakam">Rudrāṣṭakam</a> <a href="/times">The Akara Times</a></nav>' +
  '</div>' +
  '<p class="ak-boot-foot">Pune · Varanasi · Kumbakonam</p>' +
  '</div>';

export default function HomePage() {
  return <div id="root" dangerouslySetInnerHTML={{ __html: BOOT_HTML }} />;
}
