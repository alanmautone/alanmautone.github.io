// Recursos del sitio (site/public):
//  · película: work/film_1080/f_####.png → film/d (1920, WebP) y film/m (960, WebP). Solo convierte lo que falta.
//  · imágenes: fichas de trabajos (recortes 4:3 de cuadros de la película) y og.jpg.
// Uso: node produccion/make-assets.mjs [film|img]   (sin argumento: todo). FILM_SRC=carpeta, FORCE=1 rehace todo.
import { readdirSync, statSync, existsSync, mkdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.resolve(HERE, '..', 'site', 'public');
const SRC = path.resolve(HERE, 'work', process.env.FILM_SRC || 'film_1080');
const FORCE = process.env.FORCE === '1';
const only = process.argv[2];
const run = (args) => { const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args]); if (r.status) throw new Error(String(r.stderr)); };

if (!only || only === 'film') {
  for (const s of ['d', 'm']) mkdirSync(path.join(SITE, 'film', s), { recursive: true });
  const now = Date.now();
  let n = 0;
  for (const f of readdirSync(SRC).filter((x) => /^f_\d{4}\.png$/.test(x)).sort()) {
    const src = path.join(SRC, f);
    if (now - statSync(src).mtimeMs < 4000) continue; // todavía se está escribiendo
    const name = f.replace('.png', '.webp');
    const d = path.join(SITE, 'film', 'd', name), m = path.join(SITE, 'film', 'm', name);
    if (FORCE || !existsSync(d)) run(['-i', src, '-c:v', 'libwebp', '-quality', '82', '-compression_level', '5', d]);
    if (FORCE || !existsSync(m)) run(['-i', src, '-vf', 'scale=960:-2:flags=lanczos', '-c:v', 'libwebp', '-quality', '80', '-compression_level', '5', m]);
    n++;
  }
  console.log('película:', n, 'cuadros listos');
}

// fichas: [cuadro, x, y, ancho, alto] en píxeles del cuadro de 1920×1080
const CARDS = { vertice: [340, 480, 0, 1440, 1080], barber: [412, 840, 40, 1200, 900] };
if (!only || only === 'img') {
  mkdirSync(path.join(SITE, 'img'), { recursive: true });
  for (const [k, [i, x, y, w, h]] of Object.entries(CARDS)) {
    const src = path.join(SRC, `f_${String(i).padStart(4, '0')}.png`);
    run(['-i', src, '-vf', `crop=${w}:${h}:${x}:${y},scale='min(1600,iw)':-2:flags=lanczos`, '-c:v', 'libwebp', '-quality', '86', path.join(SITE, 'img', k + '.webp')]);
  }
  run(['-i', path.join(SRC, 'f_0000.png'), '-vf', 'crop=1920:1008:0:36,scale=1200:630:flags=lanczos', '-q:v', '3', path.join(SITE, 'img', 'og.jpg')]);
  console.log('imágenes: fichas y og.jpg');
}
