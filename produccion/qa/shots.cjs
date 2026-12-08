// QA visual del sitio: capturas en PC y celular en varios puntos de la película y de las secciones.
// Uso: node produccion/qa/shots.cjs <url> <carpeta_salida> [cuadros separados por coma]
const path = require('node:path');
const { chromium } = require(path.resolve(__dirname, '../../../andes-logistica/node_modules/playwright-core'));
const [url, out, list] = process.argv.slice(2);
const frames = (list || '0,120,170,230,300,380,430,490,540,600,680').split(',').map(Number);
const fs = require('node:fs');
fs.mkdirSync(out, { recursive: true });

(async () => {
  const exe = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => fs.existsSync(p));
  const browser = await chromium.launch({ executablePath: exe, headless: true });
  for (const [name, vp] of [['pc', { width: 1600, height: 900 }], ['cel', { width: 390, height: 844 }]]) {
    const page = await browser.newPage({ viewport: vp, deviceScaleFactor: name === 'cel' ? 2 : 1 });
    const errors = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push(String(e)));
    await page.goto(url, { waitUntil: 'load', timeout: 60000 }); // 'networkidle' no llega nunca: la película sigue bajando cuadros
    await page.waitForTimeout(4000);
    for (const f of frames) {
      await page.evaluate((f) => {
        const root = document.querySelector('[data-film]'), stage = root.querySelector('.film-stage');
        const N = +root.dataset.frames, span = root.offsetHeight - stage.offsetHeight;
        document.documentElement.style.scrollBehavior = 'auto';
        scrollTo(0, root.offsetTop + (f / (N - 1)) * span);
      }, f);
      await page.waitForTimeout(1400);
      await page.screenshot({ path: path.join(out, `${name}_f${String(f).padStart(3, '0')}.png`) });
    }
    for (const id of ['trabajos', 'estudio', 'contacto']) {
      await page.evaluate((id) => document.getElementById(id).scrollIntoView({ behavior: 'instant' }), id);
      await page.waitForTimeout(700);
      await page.screenshot({ path: path.join(out, `${name}_${id}.png`) });
    }
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    console.log(name, 'errores:', errors.length ? errors : 'ninguno', '| desborde horizontal:', overflow);
    await page.close();
  }
  await browser.close();
})();
