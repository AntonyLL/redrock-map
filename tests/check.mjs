// Data and syntax checks run before every deploy.
import { existsSync, readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';
import { buildShell, inspectShell } from '../scripts/build-shell.mjs';
import { checkWorker } from './shell-worker.mjs';
execFileSync(process.execPath, ['--check', 'site/sw.js']);
const published = readFileSync('site/index.html');
const { assets, parents } = inspectShell(published, true);
const content = file => {
  const el = assets.get(file);
  return published.subarray(el.body, el.close).toString();
};
const app = content('app.js'), css = content('style.css').replace(/\/\*[\s\S]*?\*\//g, '');
const { html: packed, worker } = buildShell();
const sw = readFileSync('site/sw.js', 'utf8');
assert.ok(published.toString() === packed && sw === worker,
  '外壳源文件、发布页面或离线脚本不一致。运行 node scripts/build-shell.mjs 并提交生成的两个文件。');
const window = {};
new Function('window', content('data.js'))(window);
const D = window.DATA;
// 第一、第二停车点所有至少有 2 条运动攀线路的岩壁（scrape.py 的 mp + mp_more 两组）
assert.ok(D.crags.filter(c => c.kind === 'sport').length >= 60, '两个停车点的运动攀岩壁不全：' + D.crags.filter(c => c.kind === 'sport').length);
assert.equal(new Set(D.crags.map(c => c.key)).size, D.crags.length, '岩壁 key 重复');
const secIds = D.crags.flatMap(c => c.sectors.map(s => s.id));
assert.equal(new Set(secIds).size, secIds.length, '同一个分区出现在两个岩壁下（比如 The Rift 和 Upper Rift）');
assert.equal(D.crags.filter(c => c.kind === 'boulder').length, 11, '应有 11 块抱石');
assert.equal(D.pullouts.length, 4);
const PULLS = D.pullouts.map(p => p.key);
for (const k of ['in1', 'in2', 'out', 'cbr', 'cbk']) assert.ok(D.drive[k] && D.drive[k].line.length > 5, '缺开车路线 ' + k);
const gradeNum = g => { const m = /^5\.(\d+)([a-d])?(?:\/([a-d]))?([+-])?/.exec(g || ''); if (!m) return null; const n = +m[1]; if (n < 10) return n + (m[4] === '+' ? 0.5 : 0); const l = m[3] || m[2]; return n + (l ? 'abcd'.indexOf(l) : m[4] === '+' ? 3 : m[4] === '-' ? 0 : 1) / 4; };
let total = 0, btotal = 0;
for (const c of D.crags) {
  const boulder = c.kind === 'boulder';
  assert.ok(PULLS.includes(c.pull) && (boulder ? ['pk', 'pr'] : ['p1', 'p2']).includes(c.pull), c.key + ' 停车点不对');
  assert.ok(c.way && c.walk && (boulder || c.sun), c.key + ' 缺中文走法');
  assert.ok(/^(约 )?\d+(–\d+)? 分钟/.test(c.walk), c.key + ' 的步行时间要以“约 N 分钟”或“N–M 分钟”开头，页面靠它显示和估算');
  assert.ok(c.approach.trail.length >= 2, c.key + ' 缺进山路线');
  if (boulder) assert.ok(c.lat > 36.14 && c.lat < 36.165 && c.lng < -115.405 && c.lng > -115.43, c.key + ' 坐标不在 Calico Basin 范围');
  else assert.ok(c.lat > 36.14 && c.lat < 36.16 && c.lng < -115.42 && c.lng > -115.44, c.key + ' 坐标不在 Calico 范围');
  assert.ok(c.approach.trail_m + c.approach.off_m < 1600, c.key + ' 进山路线长得不合理，多半是停车点配错了');
  for (const s of c.sectors) for (const r of s.routes) {
    if (boulder) {
      // 抱石的高亮由页面按“我的抱石上限”现算（app.js 的 applyCap），数据里只要求难度能读出数字
      btotal++;
      assert.ok(/^Boulder/.test(r.type || ''), `${r.n} 不是抱石线`);
      assert.ok(Number.isInteger(r.vn) && r.vn >= 0 && r.vn <= 17, `${r.n} ${r.g} 读不出 V 级`);
      const m = /^V(\d+)(?:-(\d+))?/.exec(r.g); if (m) assert.equal(r.vn, +(m[2] || m[1]), `${r.n} ${r.g} 的 V 级要取较难的一端`);
      assert.equal(r.tier, null, '抱石线不在数据里定高亮');
      continue;
    }
    total++;
    // 运动攀的高亮也由页面按“我的运动攀上限”现算；数据里只标不是纯运动攀的原因（ns），纯运动攀 ns 为空
    assert.equal(r.tier, null, '运动攀线不在数据里定高亮');
    const pure = /\bSport\b/.test(r.type || '') && !/Trad/.test(r.type || '');
    assert.equal(r.ns === '', pure, `${r.n}（${r.type}）的 ns 和线路类型对不上`);
    if (pure && gradeNum(r.g) !== null) assert.equal(r.gn, gradeNum(r.g), `${r.n} ${r.g} 的难度数字不对`);
  }
}
assert.ok(total > 150, '线路数量异常：' + total);
assert.ok(btotal > 80, '抱石线数量异常：' + btotal);
const workerLogic = sw.slice(0, sw.indexOf('\nfunction migrationFiles()'));
for (const h of ['server.arcgisonline.com', 'basemap.nationalmap.gov', 's3.amazonaws.com', 'mountainproject.com'])
  assert.ok(workerLogic.includes(h) && (app.includes(h) || content('data.js').includes(h)), '离线缓存域名与页面用到的不一致：' + h);
assert.ok(/TILE_CACHE = 'rr-data-v1'/.test(app) && /DATA = 'rr-data-v1'/.test(workerLogic), '页面和离线脚本的缓存名必须一致');
// 用 hidden 属性收起的面板不能被样式里的 display 盖掉，否则会挡住整页
assert.ok(css.includes('[hidden]{display:none!important}'), '样式里必须保留 [hidden]{display:none!important}');
// Execute the real map initialization. Comments, whitespace and string delimiters
// cannot create a control, change its corner, or close the attribution on this map.
const controls = [], classes = new Set(['maplibregl-compact-show']);
const details = { open: true, classList: { add: c => classes.add(c), remove: c => classes.delete(c) } };
const library = {
  Map: class {
    constructor(opts) { assert.equal(opts.attributionControl, false, '关闭地图自带的署名'); }
    addControl(control, corner) { controls.push([control, corner]); }
  },
  NavigationControl: class {}, ScaleControl: class {}, AttributionControl: class {
    constructor(opts) { assert.equal(opts.compact, true, '署名控件使用 compact 模式'); }
  },
};
// Stop at the first marker, after the real initialization has configured the controls.
const markersStarted = new Error('markers');
const document = {
  querySelector: selector => selector === '#map .maplibregl-ctrl-attrib' ? details : null,
  createElement() { throw markersStarted; },
};
assert.throws(() => new Function('window', 'document', 'maplibregl', 'localStorage', app)(
  { DATA: structuredClone(D), addEventListener() {} }, document, library, { getItem: () => null }), error => error === markersStarted);
assert.ok([library.NavigationControl, library.ScaleControl, library.AttributionControl].every(
  Type => controls.some(([control]) => control instanceof Type)) && controls.every(([, corner]) => corner === 'top-left'),
  '指北针、比例尺、署名和其他地图控件都要添加到 top-left');
assert.ok(classes.has('maplibregl-compact') && !classes.has('maplibregl-compact-show') && !details.open,
  '首次加载时署名必须收起，只显示 ⓘ');

function rule(selector) {
  const props = {};
  for (const [, selectors, body] of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (!selectors.split(',').some(s => s.trim() === selector)) continue;
    for (const decl of body.split(';')) {
      const i = decl.indexOf(':');
      if (i < 1) continue;
      const key = decl.slice(0, i).trim(), value = decl.slice(i + 1).trim();
      props[key] = value;
      if (key === 'flex-flow') {
        const tokens = value.split(/\s+/);
        props['flex-direction'] = tokens.find(t => /^(row|column)(-reverse)?$/.test(t)) || 'row';
        props['flex-wrap'] = tokens.find(t => /^(nowrap|wrap|wrap-reverse)$/.test(t)) || 'nowrap';
      }
    }
  }
  return props;
}
const overlay = rule('#mapOverlay'), tools = rule('#tools');
assert.ok(parents.tools === 'mapOverlay' && parents.card === 'mapOverlay',
  'mapOverlay 必须同时包含右侧按钮和底部卡片');
assert.ok(overlay.display === 'grid' && overlay.position === 'fixed' && overlay.inset?.startsWith('var(--tools-top)') &&
  overlay['grid-template-rows']?.includes('1fr') && tools.display === 'flex' &&
  tools['flex-direction'] === 'column' && tools['flex-wrap'] === 'wrap-reverse',
  '右侧按钮必须在卡片上方的有限高度内纵向排列，矮屏向左换列');
assert.ok(rule('.maplibregl-ctrl-top-left').top === 'var(--tools-top)' &&
  rule('.maplibregl-ctrl-top-left .maplibregl-ctrl-scale')['pointer-events'] === 'none',
  '左上角控件必须避开顶栏，比例尺必须让点击穿透到地图');

for (const file of ['app.js', 'style.css', 'data.js', 'vendor/maplibre-gl.css', 'vendor/maplibre-gl.js'])
  assert.ok(!existsSync('site/' + file), '旧版网址必须留给 v5 缓存：' + file);
// 三维下换地方必须走 fit()/tiltUp()：先平着跳过去、等高程到位再倾斜。带地形直接做动画会让镜头掉到地面以下。
assert.ok(!/fitBounds\([^)]*pitch: S\.d3/.test(app) && /function tiltUp/.test(app), '三维下不要直接 fitBounds 带倾角，改用 fit()');
assert.ok(/function applyCap\(\)/.test(app) && /r\.vn > CAP\.b/.test(app) && /r\.gn > cap/.test(app), '页面里必须保留按上限给运动攀和抱石线分档的 applyCap');
// 难度上限也决定显示哪些岩壁：地图标记、顶部按钮和列表都要过 shown()
assert.ok(/pull === S\.view && shown\(CRAG\[k\]\)/.test(app) && /c\.pull === S\.view && shown\(c\)\)\.forEach/.test(app) && /here\.filter\(shown\)/.test(app), '地图标记、顶部按钮、列表都要按 shown() 过滤岩壁');
for (const p of D.pullouts) assert.ok(published.includes(`data-view="${p.key}"`), '顶部缺少标签：' + p.key);
// 岩壁和抱石互相只隔几十米：拉远时必须缩成编号圆点，否则标记叠在一起会点错
assert.ok(/\.mk\.c\.dot:not\(\.on\) \.l\{display:none\}/.test(css) && /function relabel\(\)/.test(app) && /classList\.toggle\('dot', !named\.has\(c\.key\)\)/.test(app) && /c\.famous && c !== sel/.test(app) && /hit\(mine, box\(o\)\)/.test(app) && /mk\('c', c\.zh/.test(app), '岩壁和抱石标记：著名的拉远也显示名字（著名的之间不互相压；名字压住别的圆点时，点它先放大不直接打开），其余拉远时缩成编号圆点，屏幕内放得下时全部显示名字（app.js 的 relabel）');
for (const p of D.pullouts) assert.ok(D.crags.some(c => c.pull === p.key && c.famous === true), p.key + ' 至少要有一个拉远也显示名字的著名岩壁（build.py 的 FAMOUS）');
// 多段线筛选（都显示/不要/只看）要算进分档，岩壁的★数和显示与否才会跟着变
assert.ok(/MP === 'off' && r\.p > 1/.test(app) && /MP === 'only' && r\.p === 1/.test(app) && /function mpBox/.test(app) && /MP !== 'only' \|\| c\.mp/.test(app), '多段线筛选要在 applyCap 里生效，选“只看”时没有多段线的岩壁不显示');
// 停车点总览只框住筛选后显示的岩壁，并按底部卡片实际高度留边
assert.ok(/c\.pull === S\.view && shown\(c\)\)\.map/.test(app) && /getBoundingClientRect\(\)\.height \+ 30/.test(app) && /cragFilter = f;[^\n]*fitPull\(\)/.test(app), '停车点总览要按 shown() 和卡片实际高度取景');
// 关地形只能走 flatThenTilt()/flat3dOff()：别处直接 setTerrain(null) 会让地图库的镜头高度卡在 0，再开三维就是空白
assert.equal((app.match(/setTerrain\(null\)/g) || []).length, 3, 'setTerrain(null) 只应出现在 flatThenTilt、tiltUp 的重试和 flat3dOff 里');
assert.ok(!/easeTo\(\{[^}]*pitch/.test(app), '不要用动画改俯仰角，按 tiltUp() 的做法用 jumpTo');
assert.ok(/function flatThenTilt\(center, zoom\) \{\n  center = maplibregl\.LngLat\.convert\(center\)\.toArray\(\)/.test(app), 'flatThenTilt 要先把 center 统一成 [lng, lat]，否则高程图的网址会算成 NaN');
// 点到叠在一起的圆点时先放大，不直接打开（远景下最上面那个点常常不是想点的）
assert.ok(/mk\('c', c\.zh, \[c\.lng, c\.lat\], \(\) => tapCrag\(c\)/.test(app) && /function tapCrag\(c\)/.test(app), '岩壁和抱石标记要走 tapCrag()，叠点时先放大');
const template = readFileSync('src/index.html');
const appStart = inspectShell(template, false).assets.get('app.js').start;
for (const tag of ['<textarea/>', '<title>', '<xmp>', '<plaintext>', '<noscript>', '<iframe>',
  '<noembed>', '<noframes>', '<script>', '<style>', '<!--', '<template>', '<svg>', '<select>']) {
  const broken = Buffer.concat([template.subarray(0, appStart), Buffer.from(tag), template.subarray(appStart)]);
  assert.throws(() => inspectShell(broken, false),
    error => error.message.includes(tag) && error.message.includes('请'), tag);
}
await checkWorker();
console.log('ok', D.crags.length, 'crags', total, 'routes', btotal, 'boulder problems');
