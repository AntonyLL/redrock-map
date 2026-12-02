# Red Rock 攀岩地图

个人用的离线地图：Red Rock Canyon 第一、第二停车点（Calico I / II）所有有运动攀线路的岩壁，加上 Calico Basin（Kraft、Red Spring 两个停车场）的十一块抱石，包含开车路线、进山路线（二维/三维）和线路清单。

- `src/` 是页面源文件。修改后运行 `node scripts/build-shell.mjs` 生成完整的 `site/index.html` 和离线缓存版本。
- `site/` 是发布的网页，推到 main 后自动测试并发布。
- `build.py` 从 `data-src/`（OpenStreetMap 摘录、Mountain Project 页面整理）生成 `src/data.js`，并重新打包离线页面。数据里只标出哪些线不是纯运动攀（`classify()`）；哪些线算“首选/同级/热身”、地图和列表显示哪些岩壁，由页面按使用者选的难度上限现算（`src/app.js` 的 `applyCap()`、`shown()`，运动攀和抱石各一个上限），`tests/check.mjs` 守着这些规则。
- `data-src/scrape.py` 抓九个手写走法的岩壁，`scrape.py mp_more` 抓两个停车点其余的岩壁，`scrape.py mp_boulders` 抓抱石。
