/* Portfolio · Alan Mautone · Native Labs
   Película: un plano continuo prerenderizado en Blender que avanza con el scroll (no lo secuestra: solo lo sigue).
   Nunca mezcla cuadros no consecutivos: dibuja siempre un cuadro entero, el más cercano ya cargado. */
import '@fontsource/geist-sans/400.css';
import '@fontsource/geist-sans/500.css';
import '@fontsource/geist-sans/600.css';
import '@fontsource/geist-sans/700.css';
import '@fontsource/geist-mono/500.css';

const BASE = import.meta.env.BASE_URL;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x: number) => { x = clamp(x); return x * x * (3 - 2 * x); };

function film(root: HTMLElement) {
  const N = Number(root.dataset.frames) || 1;
  const canvas = root.querySelector<HTMLCanvasElement>('.film-canvas')!;
  const ctx = canvas.getContext('2d', { alpha: false })!;
  const chapters = [...root.querySelectorAll<HTMLElement>('.ch')].map((el) => ({ el, from: +el.dataset.from!, to: +el.dataset.to! }));
  const index = [...root.querySelectorAll<HTMLAnchorElement>('.film-index a')];
  const marks = index.map((a) => +a.dataset.go!);
  const mobile = () => innerWidth <= 760;
  let set = mobile() ? 'm' : 'd';
  let frames: (HTMLImageElement | null)[] = new Array(N).fill(null);
  let fails = new Map<number, number>();
  let gen = 0;
  const url = (i: number) => `${BASE}film/${set}/f_${String(i).padStart(4, '0')}.webp`;

  /* carga progresiva: primero 1 de cada 32 cuadros, después 16, 8, 4, 2 y todos; empieza cerca de donde está el usuario */
  function load() {
    const my = ++gen;
    frames = new Array(N).fill(null);
    fails = new Map();
    const order: number[] = [];
    const seen = new Set<number>();
    for (const s of [32, 16, 8, 4, 2, 1]) for (let i = 0; i < N; i += s) if (!seen.has(i)) { seen.add(i); order.push(i); }
    if (!seen.has(N - 1)) order.push(N - 1);
    let next = 0;
    const one = (): Promise<void> | void => {
      if (my !== gen || next >= order.length) return;
      const i = order[next++];
      const img = new Image();
      img.decoding = 'async';
      img.src = url(i);
      return img.decode().then(() => { if (my === gen) { frames[i] = img; dirty = true; } })
        .catch(() => { fails.set(i, (fails.get(i) || 0) + 1); })
        .then(one);
    };
    for (let k = 0; k < 6; k++) one();
  }
  /* los cuadros que fallaron se vuelven a pedir */
  setInterval(() => {
    if (!fails.size) return;
    const my = gen;
    [...fails.entries()].filter(([, n]) => n < 40).slice(0, 12).forEach(([i]) => {
      const img = new Image();
      img.src = url(i);
      img.decode().then(() => { if (my === gen) { frames[i] = img; fails.delete(i); dirty = true; } }).catch(() => fails.set(i, (fails.get(i) || 0) + 1));
    });
  }, 5000);

  const nearest = (f: number) => {
    for (let d = 0; d < N; d++) {
      if (f - d >= 0 && frames[f - d]) return f - d;
      if (f + d < N && frames[f + d]) return f + d;
    }
    return -1;
  };

  let cur = 0, target = 0, drawn = -1, dirty = true, cw = 0, ch = 0;
  function size() {
    const r = canvas.getBoundingClientRect();
    const dpr = Math.min(devicePixelRatio || 1, 2);
    cw = Math.round(r.width * dpr); ch = Math.round(r.height * dpr);
    if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; dirty = true; }
    const s = mobile() ? 'm' : 'd';
    if (s !== set) { set = s; load(); }
  }
  function draw(i: number) {
    const img = frames[i]!;
    const iw = img.naturalWidth, ih = img.naturalHeight;
    // cubre el recuadro; en el celular el recorte se corre a la derecha, donde están los equipos
    const k = Math.max(cw / iw, ch / ih);
    const w = iw * k, h = ih * k, fx = mobile() ? 0.92 : 0.5;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, cw, ch);
    ctx.drawImage(img, (cw - w) * fx, (ch - h) / 2, w, h);
    drawn = i;
    if (!root.classList.contains('ready')) root.classList.add('ready');
  }
  const stage = root.querySelector<HTMLElement>('.film-stage')!;
  const top = () => parseFloat(getComputedStyle(stage).top) || 0;
  const span = () => root.offsetHeight - stage.offsetHeight;
  function progress() {
    const total = span();
    return total > 0 ? clamp((top() - root.getBoundingClientRect().top) / total) : 0;
  }
  function copy(f: number) {
    for (const c of chapters) {
      const a = c.from <= 0 ? 1 : smooth((f - (c.from - 10)) / 14);
      const b = c.to >= N ? 1 : 1 - smooth((f - (c.to - 8)) / 12);
      const o = a * b;
      const y = (1 - a) * 24 - (1 - b) * 24;
      c.el.style.opacity = o.toFixed(3);
      c.el.style.setProperty('--y', y.toFixed(1) + 'px');
      c.el.style.visibility = o < 0.01 ? 'hidden' : 'visible';
      c.el.toggleAttribute('inert', o < 0.5);
    }
    index.forEach((a, i) => {
      const s = i === 0 ? 0 : marks[i] - 40, e = i + 1 < marks.length ? marks[i + 1] - 40 : N - 1;
      const on = f >= s && (i + 1 >= marks.length || f < e);
      a.classList.toggle('on', on);
      a.style.setProperty('--f', clamp((f - s) / Math.max(1, e - s)).toFixed(3));
    });
    root.classList.toggle('moved', f > 3);
  }
  function tick() {
    target = progress() * (N - 1);
    cur = reduce ? target : cur + (target - cur) * 0.2;
    if (Math.abs(target - cur) < 0.02) cur = target;
    const i = nearest(Math.round(cur));
    if (i >= 0 && (i !== drawn || dirty)) { draw(i); dirty = false; }
    copy(cur);
    requestAnimationFrame(tick);
  }
  const go = (frame: number) => scrollTo({ top: root.offsetTop - top() + (frame / (N - 1)) * span(), behavior: reduce ? 'auto' : 'smooth' });
  root.querySelectorAll<HTMLAnchorElement>('[data-go]').forEach((a) => a.addEventListener('click', (e) => {
    e.preventDefault();
    go(+a.dataset.go!);
  }));
  addEventListener('resize', size);
  size();
  load();
  requestAnimationFrame(tick);
}

/* barra: transparente sobre la película, sólida después */
function bar() {
  const el = document.querySelector<HTMLElement>('[data-bar]');
  const f = document.querySelector<HTMLElement>('[data-film]');
  if (!el) return;
  const upd = () => {
    const end = f ? f.offsetTop + f.offsetHeight - innerHeight - 8 : 0;
    el.classList.toggle('solid', !f || innerWidth <= 760 || scrollY > end);
  };
  addEventListener('scroll', upd, { passive: true });
  addEventListener('resize', upd);
  upd();
}

const fr = document.querySelector<HTMLElement>('[data-film]');
if (fr) film(fr);
bar();
