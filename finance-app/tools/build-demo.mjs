// Builds one-file pages that are published as claude.ai artifacts.
//   node tools/build-demo.mjs          -> dist/demo.html   (example data)
//   node tools/build-demo.mjs trial    -> dist/trial.html  (the real app as a link: starts empty, can open a
//                                         Bluecoins backup; data stays in that browser). It loads sql.js 1.16.0's
//                                         plain-JavaScript build from the jsDelivr CDN when a backup is opened.
// Nothing leaves the browser in either page, and neither offers files to download.
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';

const mode = process.argv[2] === 'trial' ? 'trial' : 'demo';
const root = new URL('..', import.meta.url).pathname;
const out = await build({
  entryPoints: [root + 'app/js/main.js'],
  bundle: true,
  format: 'iife',
  minify: true,
  write: false,
  target: 'es2020',
  define: { 'globalThis.__BELANJA_DEMO_BUILD__': 'true' },
  logLevel: 'error',
});
const js = out.outputFiles[0].text;
const css = readFileSync(root + 'app/css/app.css', 'utf8');
const html = readFileSync(root + 'app/index.html', 'utf8');
const shell = html.split('<!-- shell:start -->')[1].split('<!-- shell:end -->')[0];
const SQLJS_CDN = 'https://cdn.jsdelivr.net/npm/sql.js@1.16.0/dist/';
const flags = mode === 'trial' ? `window.BELANJA_TRIAL = true; window.BELANJA_SQL_ASM = true; window.BELANJA_SQL_DIR = '${SQLJS_CDN}';` : 'window.BELANJA_DEMO = true;';
const page = `<title>${mode === 'trial' ? 'Belanja Test Drive' : 'Belanja'}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Inter:wght@400;500;600;700&display=swap">
<style>${css}</style>
${shell}
<script>${flags}</script>
<script>${js.replace(/<\/script/gi, '<\\/script')}</script>
`;
mkdirSync(root + 'dist', { recursive: true });
writeFileSync(root + `dist/${mode}.html`, page);
console.log(`dist/${mode}.html`, Math.round(page.length / 1024) + ' KB');
