// Ship one document so even a first visit, or a navigation handled by the v5 worker,
// cannot load styles, scripts or climbing data from a second deployment.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const read = file => readFileSync(new URL('../' + file, import.meta.url));
const digest = bytes => createHash('sha256').update(bytes).digest('base64');
export function buildShell() {
  const html = read('src/index.html').toString()
    .replace(/<link rel="stylesheet" href="([^"]+)">/g, (_, file) =>
      '<style>\n' + read('src/' + file).toString().replace(/<\/style/gi, '<\\/style') + '\n</style>')
    .replace(/<script src="([^"]+)"><\/script>/g, (_, file) =>
      '<script>\n' + read('src/' + file).toString().replace(/<\/script/gi, '<\\/script') + '\n</script>');
  const files = Object.fromEntries(['index.html', 'manifest.json', 'icon-180.png', 'icon-512.png'].map(file =>
    [file, 'sha256-' + digest(file === 'index.html' ? html : read('site/' + file))]));
  const version = createHash('sha256').update(JSON.stringify(files)).digest('hex');
  const versionBlock = 'const SHELL = "rr-shell-' + version + '";\nconst FILES = ' + JSON.stringify(files, null, 2) + ';';
  return { html, versionBlock };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { html, versionBlock } = buildShell();
  writeFileSync(new URL('../site/index.html', import.meta.url), html);
  const sw = read('site/sw.js').toString().replace(/\/\* generated \*\/[\s\S]*?\/\* end generated \*\//,
    () => '/* generated */\n' + versionBlock + '\n/* end generated */');
  writeFileSync(new URL('../site/sw.js', import.meta.url), sw);
}
