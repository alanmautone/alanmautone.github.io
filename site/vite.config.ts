import { defineConfig } from 'vite';
import { resolve } from 'node:path';

/* Portfolio de Alan Mautone · Native Labs. Se publica en GitHub Pages desde /docs del repo alanmautone.github.io.
   BASE = ruta donde vive el sitio: '/' en alanmautone.github.io (y con dominio propio). */
const BASE = process.env.BASE || '/';
const SITE = process.env.SITE || 'https://alanmautone.github.io/';
const root = import.meta.dirname;

export default defineConfig({
  base: BASE,
  plugins: [
    {
      name: 'portfolio-vars',
      transformIndexHtml: { order: 'pre', handler: (html) => html.replaceAll('%BASE%', BASE).replaceAll('%SITE%', SITE) }
    }
  ],
  build: {
    outDir: resolve(root, '..', 'docs'),
    emptyOutDir: true,
    assetsInlineLimit: 0
  }
});
