// Calcula dónde cae cada equipo en el cuadro (0–100 % de ancho y alto) para una clave de cámara, sin renderizar.
// Lee las estaciones de stations.json. Uso: node frame-check.mjs '<clave>'  (at=[x,y,z], az, el, dist, shift_x, shift_y)
import { readFileSync } from 'node:fs';
const here = new URL('.', import.meta.url);
const ST = JSON.parse(readFileSync(new URL('stations.json', here), 'utf8')).stations;
const k = JSON.parse(process.argv[2]);
const LENS = k.lens || 50, SENSOR = 36, ASPECT = 16 / 9;
const r = (d) => (d * Math.PI) / 180;
const place = (st, pts) => pts.map(([x, y, z]) => {
  const c = Math.cos(r(st.rot || 0)), s = Math.sin(r(st.rot || 0));
  return [st.at[0] + x * c - y * s, st.at[1] + x * s + y * c, st.at[2] + z];
});
const LAPTOP = [[-0.156, -0.11, 0], [0.156, -0.11, 0], [-0.155, 0.13, 0.21], [0.155, 0.13, 0.21]];
const SCREEN = [[-0.15, 0.11, 0.03], [0.15, 0.11, 0.03], [-0.15, 0.17, 0.215], [0.15, 0.17, 0.215]];
const PHONE = [[0.24, -0.04, 0], [0.31, 0.02, 0.16]];
const P = {};
for (const st of ST) {
  P[st.id] = place(st, LAPTOP);
  P[st.id + ' pantalla'] = place(st, SCREEN);
  if (st.phone) P['teléfono'] = place(st, PHONE);
}
const sub = (a, b) => a.map((v, i) => v - b[i]);
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const norm = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const az = r(k.az), el = r(k.el);
const d = [-Math.sin(az) * Math.cos(el), -Math.cos(az) * Math.cos(el), Math.sin(el)];
const cam = k.at.map((v, i) => v + d[i] * k.dist);
const f = norm(sub(k.at, cam)), rt = norm(cross(f, [0, 0, 1])), up = cross(rt, f);
const s = LENS / SENSOR;
console.log('cámara en', cam.map((v) => v.toFixed(2)).join(', '));
for (const [name, pts] of Object.entries(P)) {
  const xs = [], ys = [];
  for (const p of pts) {
    const v = sub(p, cam), z = dot(v, f);
    xs.push((0.5 + (dot(v, rt) / z) * s - (k.shift_x || 0)) * 100);
    ys.push((0.5 - ((dot(v, up) / z) * s - (k.shift_y || 0)) * ASPECT) * 100);
  }
  const fmt = (a) => `${Math.min(...a).toFixed(0)}–${Math.max(...a).toFixed(0)}`;
  console.log(name.padEnd(10), 'x', fmt(xs).padEnd(9), 'y', fmt(ys));
}
