// Run the shipped worker in a fresh global for each cold start. Only Cache Storage survives.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Script } from 'node:vm';

const scope = 'https://example.test/redrock-map/';
const files = ['index.html', 'manifest.json', 'icon-180.png', 'icon-512.png'];
const html = readFileSync('site/index.html', 'utf8');
const mime = 'text/html; charset=utf-8';
const script = new Script(readFileSync('site/sw.js', 'utf8'));

function storage() {
  const stores = new Map();
  return {
    has: key => Promise.resolve(stores.has(key)),
    keys: async () => [...stores.keys()],
    delete: async key => stores.delete(key),
    match: (url, { cacheName }) => stores.get(cacheName)?.match(url),
    async open(key) {
      if (!stores.has(key)) {
        const entries = new Map();
        stores.set(key, {
          match: async url => entries.get(String(url))?.clone(),
          put: async (url, response) => entries.set(String(url), response),
          delete: async url => entries.delete(String(url)),
        });
      }
      return stores.get(key);
    },
  };
}

function start(caches, online) {
  const events = {}, fetched = [];
  const self = { registration: { scope }, skipWaiting() {}, clients: { claim() {} },
    addEventListener(type, handler) { events[type] = handler; } };
  script.runInNewContext({ self, caches, Response, URL, crypto, atob, btoa, fetch: async url => {
    fetched.push(url);
    if (!online) throw Error('offline');
    return new Response(readFileSync('site/' + new URL(url).pathname.slice(new URL(scope).pathname.length)));
  } });
  return {
    fetched,
    async dispatch(type, fields = {}) {
      let response;
      const pending = [];
      events[type]({ ...fields, waitUntil: p => pending.push(p), respondWith: p => { response = p; } });
      response = await response;
      await Promise.all(pending);
      return response;
    },
  };
}

async function navigate(worker, path) {
  const request = { url: scope + path, method: 'GET', mode: 'navigate' };
  const page = await worker.dispatch('fetch', { request });
  assert.ok(page instanceof Response, '冷启动应返回 Response');
  assert.equal(page.status, 200);
  assert.equal(page.headers.get('Content-Type'), mime);
  assert.ok(await page.text() === html, '导航必须返回完整的本版页面');
}

export async function checkWorker() {
  for (const upgrade of [false, true]) {
    const caches = storage();
    if (upgrade) {
      const old = await caches.open('rr-shell-v5');
      await old.put(scope + 'app.js', new Response('v5 app'));
      await old.put(scope + 'index.html', new Response('v5 page'));
    }
    const installer = start(caches, !upgrade);
    await installer.dispatch('install');
    await installer.dispatch('activate');
    assert.deepEqual(installer.fetched.sort(), upgrade ? [] : files.map(f => scope + f).sort());
    const [key] = (await caches.keys()).filter(k => k !== 'rr-shell-v5');
    const cache = await caches.open(key);
    for (const file of files) {
      const saved = await cache.match(scope + file);
      assert.ok(Buffer.from(await saved.arrayBuffer()).equals(readFileSync('site/' + file)), file);
    }
    if (upgrade) {
      const worker = start(caches, false);
      await navigate(worker, '');
      const old = await worker.dispatch('fetch', { request: { url: scope + 'app.js', method: 'GET' } });
      assert.equal(await old.text(), 'v5 app');
      continue;
    }

    for (const online of [false, true]) {
      for (const path of ['', 'index.html']) {
        for (const fault of ['healthy', 'missing', 'wrong hash', 'wrong MIME']) {
          const url = scope + 'index.html';
          if (fault === 'missing') await cache.delete(url);
          if (fault === 'wrong hash') await cache.put(url, new Response('damaged', { headers: { 'Content-Type': mime } }));
          if (fault === 'wrong MIME') await cache.put(url, new Response(html));
          const worker = start(caches, online);
          await navigate(worker, path);
          assert.deepEqual(worker.fetched, []);
          const repaired = await cache.match(url);
          assert.equal(repaired.headers.get('Content-Type'), mime);
          assert.ok(await repaired.text() === html, '导航后缓存必须通过校验：' + fault);
        }
      }
    }
  }
}
