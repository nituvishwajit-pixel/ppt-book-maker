// opens the app without internet: always tries the newest page first, keeps the last good copy for offline
const C = 'pptbook-1', SHELL = ['./', 'lib/pdf.min.js', 'lib/pdf.worker.min.js', 'manifest.webmanifest', 'icons/icon-192.png'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(SHELL))); });
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== C).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin) return;
  if (r.mode === 'navigate') {
    if (u.pathname !== '/' && u.pathname !== '/index.html') return;
    e.respondWith((async () => {
      const c = await caches.open(C), old = await c.match('./');
      const net = fetch(r.url, { cache: 'no-cache' }).then(async x => { if (x.ok) await c.put('./', x.clone()); return x; });
      net.catch(() => {});
      e.waitUntil(net.catch(() => {}));
      if (!old) return net;
      return Promise.race([net.catch(() => old), new Promise(s => setTimeout(() => s(old), 8000))]);
    })());
    return;
  }
  if (/^\/(lib|icons)\//.test(u.pathname)) e.respondWith(caches.match(r).then(x => x || fetch(r)));
});
