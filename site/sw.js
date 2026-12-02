/* The page includes its own CSS, scripts and climbing data. Cache.addAll verifies
   each response's integrity and commits the release in a single cache operation. */
/* generated */
const SHELL = "rr-shell-a617d47a8c11bcad6dcb24de2a483f784352d41956da2c67937a83d31a84bbeb";
const FILES = {
  "index.html": "sha256-vysGFnNAFiXvHNW0tJ0ToPkMPo38dZZYi1mvbX44mvU=",
  "manifest.json": "sha256-22GPmpY3jUpEzq9wK+wI89isoyVPgtnCDKau4TOFprQ=",
  "icon-180.png": "sha256-hH701vCY+CLyl6PYOKnPHRENTlUWKZd885avpO4dXVg=",
  "icon-512.png": "sha256-7WKlHtA3N7BNK48Waa8zW3a5kZRczqKOuTXxnu291jM="
};
/* end generated */
const DATA = 'rr-data-v1';
const DATA_HOSTS = ['server.arcgisonline.com', 'basemap.nationalmap.gov', 's3.amazonaws.com', 'mountainproject.com'];

self.addEventListener('install', e => {
  const requests = Object.entries(FILES).map(([path, integrity]) =>
    new Request(new URL(path, self.registration.scope), { cache: 'reload', integrity }));
  e.waitUntil(caches.open(SHELL).then(cache => cache.addAll(requests)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  // A v5 document can still be requesting its old external scripts during handover.
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key =>
    key.startsWith('rr-shell-') && key !== SHELL && key !== 'rr-shell-v5').map(key => caches.delete(key))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (DATA_HOSTS.includes(url.hostname)) {
    e.respondWith(caches.open(DATA).then(async c => {
      const hit = await c.match(req.url, { ignoreVary: true });
      if (hit) return hit;
      try {
        const r = await fetch(req.url, { mode: 'cors', credentials: 'omit' });
        if (r.ok) c.put(req.url, r.clone());
        return r;
      } catch (err) {
        return new Response('', { status: 504, statusText: 'offline' });
      }
    }));
    return;
  }
  const scope = self.registration.scope;
  if (!url.href.startsWith(scope)) return;
  const path = url.pathname.slice(new URL(scope).pathname.length) || 'index.html';
  if (Object.hasOwn(FILES, path)) {
    e.respondWith(caches.open(SHELL).then(cache => cache.match(new URL(path, scope))));
  } else if (['style.css', 'app.js', 'data.js', 'vendor/maplibre-gl.js', 'vendor/maplibre-gl.css'].includes(path)) {
    // These v5 URLs are absent from the new site. Only the saved v5 bytes fit its HTML.
    e.respondWith(caches.match(new URL(path, scope), { cacheName: 'rr-shell-v5' })
      .then(hit => hit || Response.error()));
  }
});
