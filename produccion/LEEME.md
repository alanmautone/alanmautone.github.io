# Producción del portfolio

La portada del sitio es una película de Blender que el scroll recorre cuadro a cuadro: un solo plano continuo por un estudio negro con una estación por proyecto.

## Archivos

- `blender/stations.json`: las estaciones (una laptop por proyecto, en fila sobre el eje X), el horizonte de luz, el charco de luz y el piso.
- `blender/build_portfolio.py`: arma `work/portfolio.blend` a partir de la escena del anuncio de Vértice (`VerticeStudio/marketing/promo/work/promo.blend`).
- `blender/film.json`: cámara (claves), pantallas de cada estación con sus tiempos, luces por estación y reproducción del reel del teléfono.
- `blender/film.py`: renderiza la película.
- `blender/frame-check.mjs`: dice dónde cae cada equipo en el cuadro para una clave de cámara, sin renderizar.
- `screens/`: capturas reales de las apps que se ven en las pantallas.
- `make-assets.mjs`: pasa la película a WebP para el sitio y saca las imágenes de las fichas.
- `qa/shots.cjs`: capturas del sitio en PC y celular.

## Pasos

```
# 1. escena (Blender 4.2)
"D:/Blender Foundation/Blender 4.2/blender.exe" -b ../VerticeStudio/marketing/promo/work/promo.blend --python produccion/blender/build_portfolio.py -- produccion/blender/stations.json produccion/work/portfolio.blend

# 2. revisar la cámara sin renderizar (nunca entra en un equipo ni baja al piso)
DRY=1 "D:/DevTools/blender5/blender-5.2.5-windows-x64/blender.exe" -b produccion/work/portfolio.blend --python produccion/blender/film.py -- produccion/blender/film.json produccion/work/dry 25 4

# 3. previa rápida (25 %, 1 de cada 2 cuadros, ~1,5 min) y película final (1080p, ~40 min)
"D:/DevTools/blender5/blender-5.2.5-windows-x64/blender.exe" -b produccion/work/portfolio.blend --python produccion/blender/film.py -- produccion/blender/film.json produccion/work/prev 25 4 2
"D:/DevTools/blender5/blender-5.2.5-windows-x64/blender.exe" -b produccion/work/portfolio.blend --python produccion/blender/film.py -- produccion/blender/film.json produccion/work/film_1080 100 32

# 4. al sitio y compilar
node produccion/make-assets.mjs
cd site && npm run build
```

**La película se renderiza con Blender 5.x**: usa light linking para que las luces de contra y la cenital no manchen el piso, y Eevee de 4.2 lo ignora.

Renderizar siempre en una carpeta nueva y no borrar la que usa el sitio hasta tener la nueva completa (`FILM_SRC=carpeta FORCE=1 node produccion/make-assets.mjs film`).

## Sumar un proyecto

1. Capturas de la app en `screens/` (16:10; idealmente 3200×2000).
2. Una estación nueva en `stations.json` (por ejemplo en `[2.1, 0.15, 0]`) y volver a armar la escena.
3. En `film.json`: las pantallas de la estación, y claves de cámara nuevas entre la última estación y el plano final (con `frame-check.mjs` para dejar libre el 40 % izquierdo donde va el texto). Subir `frames`.
4. En `site/index.html`: capítulos nuevos (`data-from`/`data-to`), `data-frames`, el índice y la ficha en «Trabajos».
