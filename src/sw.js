const DATA = 'rr-data-v1';
const DATA_HOSTS = ['server.arcgisonline.com', 'basemap.nationalmap.gov', 's3.amazonaws.com', 'mountainproject.com'];

const MIME = { 'index.html': 'text/html; charset=utf-8', 'manifest.json': 'application/manifest+json',
  'icon-180.png': 'image/png', 'icon-512.png': 'image/png' };
const shellURL = path => new URL(path, self.registration.scope).href;

async function verifiedBytes(path, response) {
  if (!response || response.status !== 200) throw Error('Missing ' + path);
  const bytes = await response.arrayBuffer();
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  if ('sha256-' + btoa(String.fromCharCode(...hash)) !== FILES[path]) throw Error('Invalid ' + path);
  return bytes;
}

async function shellResponse(path, response) {
  const bytes = await verifiedBytes(path, response);
  return new Response(bytes, { headers: { 'Content-Type': MIME[path] } });
}

async function launchPage(event) {
  const path = 'index.html', url = shellURL(path);
  try {
    const cache = await caches.open(SHELL);
    const hit = await cache.match(url);
    if (hit?.headers.get('Content-Type') === MIME[path]) return await shellResponse(path, hit);
  } catch {
    // A bad digest or cache read must not prevent a cold start.
  }

  const page = await shellResponse(path, new Response(migrationFiles()[path]));
  const copy = page.clone();
  event.waitUntil(caches.open(SHELL).then(cache => cache.put(url, copy)));
  return page;
}

async function saveShell(fromWorker) {
  // v5 can overwrite either launch URL while this worker installs. Its cache
  // is only a migration signal. The replacement needs no further network I/O.
  const bundled = fromWorker ? migrationFiles() : null;
  const entries = await Promise.all(Object.keys(FILES).map(async path => {
    const response = bundled
      ? new Response(path.endsWith('.png') ? Uint8Array.from(atob(bundled[path]), c => c.charCodeAt(0)) : bundled[path])
      : await fetch(shellURL(path), { cache: 'reload' });
    return [shellURL(path), await shellResponse(path, response)];
  }));
  const cache = await caches.open(SHELL);
  await Promise.all(entries.map(([url, response]) => cache.put(url, response)));
}

self.addEventListener('install', e => {
  e.waitUntil(caches.has('rr-shell-v5').then(saveShell).then(() => self.skipWaiting()));
});

async function checkShell(repair) {
  const cache = await caches.open(SHELL);
  try {
    await Promise.all(Object.keys(FILES).map(async path => {
      const response = await cache.match(shellURL(path));
      if (response?.headers.get('Content-Type') !== MIME[path]) throw Error('Invalid type for ' + path);
      await verifiedBytes(path, response);
    }));
  } catch (error) {
    if (!repair) throw error;
    await saveShell(true);
  }
}

self.addEventListener('message', e => {
  if (e.data?.type !== 'rr-check-shell' || !e.ports[0]) return;
  e.waitUntil(checkShell(e.data.repair === true).then(() => true, () => false)
    .then(ready => e.ports[0].postMessage({ type: 'rr-shell-status', ready })));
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
  if (path === 'index.html') {
    e.respondWith(launchPage(e));
  } else if (Object.hasOwn(FILES, path)) {
    e.respondWith(caches.open(SHELL).then(cache => cache.match(new URL(path, scope))));
  } else if (['style.css', 'app.js', 'data.js', 'vendor/maplibre-gl.js', 'vendor/maplibre-gl.css'].includes(path)) {
    // These v5 URLs are absent from the new site. Only the saved v5 bytes fit its HTML.
    e.respondWith(caches.match(new URL(path, scope), { cacheName: 'rr-shell-v5' })
      .then(hit => hit || Response.error()));
  }
});
