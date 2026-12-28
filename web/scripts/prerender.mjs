import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const distDir = path.join(rootDir, 'dist');
const serverDir = path.join(rootDir, 'dist-server');

function escapeAttr(value) {
  return value.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
}

function applyPageMeta(template, meta) {
  const safeTitle = escapeAttr(meta.title);
  const safeDesc = escapeAttr(meta.description);

  return template
    .replace(/<title>[\s\S]*?<\/title>/, `<title>${meta.title}</title>`)
    .replace(
      /<meta\s+name="description"[\s\S]*?\/>/,
      `<meta name="description" content="${safeDesc}" />`,
    )
    .replace(
      /<meta\s+property="og:title"[\s\S]*?\/>/,
      `<meta property="og:title" content="${safeTitle}" />`,
    )
    .replace(
      /<meta\s+property="og:description"[\s\S]*?\/>/,
      `<meta property="og:description" content="${safeDesc}" />`,
    );
}

async function prerender() {
  const templatePath = path.join(distDir, 'index.html');
  const template = await fs.readFile(templatePath, 'utf-8');

  const serverEntryUrl = pathToFileURL(path.join(serverDir, 'entry-server.js')).href;
  const { render, ROUTES, PAGE_META } = await import(serverEntryUrl);

  for (const route of ROUTES) {
    const { html: appHtml } = render(route);
    const meta = PAGE_META[route];
    const html = applyPageMeta(template, meta).replace('<!--app-html-->', appHtml);

    const outPath =
      route === '/'
        ? path.join(distDir, 'index.html')
        : path.join(distDir, route.replace(/^\/+/, ''), 'index.html');

    await fs.mkdir(path.dirname(outPath), { recursive: true });
    await fs.writeFile(outPath, html, 'utf-8');
    console.log(`Prerendered ${route} -> ${path.relative(rootDir, outPath)}`);
  }

  await fs.rm(serverDir, { recursive: true, force: true });
}

prerender().catch((err) => {
  console.error('Prerender failed:', err);
  process.exit(1);
});
