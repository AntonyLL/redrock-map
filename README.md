# Red Rock 攀岩地图（旧网址）

这里的 `site/` 只放[旧网址](https://antonyll.github.io/redrock-map/)用的成品。手机上原来的图标可以继续用。
源码和今后的更新都在 [AntonyLL/climbing-maps](https://github.com/AntonyLL/climbing-maps)。

更新旧网址时，在源码仓库的根目录用 Python 3.12 和 Node.js 20 或 22 运行下面两行。请先选一个空目录作为输出位置。

```sh
python3 tools/build_area.py redrock
node scripts/build-shell.mjs --legacy redrock --out /tmp/redrock-legacy
```

把输出目录里的五个文件直接放进这里的 `site/`，替换原文件。更新到 `main` 分支并通过检查后，网页会自动发布。
