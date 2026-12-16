# Extractor de paleta — Day 96

## Context
Página web de portafolio (dev fullstack Python/Flask): el usuario sube una imagen y obtiene los **10 colores más repetidos**, listos para copiar. Funcionalidad basada en https://www.coolphptools.com/color_extract (revisada con Playwright: subir archivo, `delta` 1–255 = 24, "reducir brillo" Sí/No, "reducir degradado" Sí/No, tabla color/HEX/porcentaje). Responsive y con diseño propio, no genérico.

Decisiones del usuario:
- Controles: delta + reducir brillo + reducir degradado; siempre 10 colores.
- Copiar: clic en un color copia su HEX; botón "Copiar paleta" copia variables CSS.
- Lista para publicar en Render (sin desplegar).
- Arquitectura: **formulario clásico**, Flask renderiza el resultado con Jinja (JS solo para copiar).
- Estilo: **Laboratorio espectral** (oscuro, técnico, monoespaciado, barra espectral proporcional).

Day 96 está vacío. Se copia la estructura de Day 95 (`app.py` + módulo de lógica aparte como `tts.py`, `templates/`, `static/`, `tests/`, `pytest.ini`, `requirements*.txt`, `render.yaml`, `.gitignore`, `.python-version` = 3.14). Python vía `py` (3.14.7); no hay venv en Day 96.

## Diseño

### Extracción (`colors.py`) — NumPy
`extract_colors(image, delta=24, reduce_brightness=True, reduce_gradients=True, count=10) -> list[{"hex", "percent"}]`
1. Pillow solo abre/convierte (NumPy no decodifica PNG/JPG): `RGBA`, reducir a máx. 150×150 como el original.
2. NumPy: array `(N,4)`; descartar píxeles con alpha < 128; cuantizar `min((c + delta//2 - 1) // delta * delta, 255)` (fórmula del original, `half_delta = 0` si delta ≤ 2); empaquetar `r<<16|g<<8|b`; `np.unique(..., return_counts=True)`.
3. Filtro degradado (si activo): recorrer colores de mayor a menor frecuencia; si un vecino a ±delta en un solo canal ya fue visto, sumar su cuenta a ese color.
4. Filtro brillo (si activo): mismo recorrido; si existe ya un color igual desplazado uniformemente en los 3 canales por múltiplos de delta, fusionar. Grises/negro/blanco no se fusionan (regla del original).
   - Los filtros recorren solo los colores únicos ya cuantizados (≤ ~1.300 con delta 24), por eso un bucle Python sobre el resultado de NumPy basta.
5. Porcentaje = cuenta / píxeles opacos; devolver los `count` primeros. Imagen totalmente transparente → `ValueError`.

### Servidor (`app.py`)
- `GET /` formulario; `POST /` procesa y renderiza la misma plantilla con resultados, imagen previa y valores del formulario conservados.
- Validación (frontera de confianza): `MAX_CONTENT_LENGTH` 10 MB (413 → misma página con mensaje); archivo obligatorio; Pillow `UnidentifiedImageError` / `DecompressionBombError` → 400 con mensaje en español; `delta` entero 1–255.
- Vista previa: miniatura máx. 640 px en WebP como data URL (no se guarda nada en disco).

### Interfaz (`templates/index.html`, `static/style.css`, `static/app.js`)
Aplicar skills `frontend-design:frontend-design` (dirección visual) y `emil:emil-design-eng` / `emil:animate` (movimiento) al construirla.
- Laboratorio espectral: fondo oscuro, tipografía mono autoalojada en `static/fonts/` (OFL), lecturas tipo instrumento.
- Escritorio: dos columnas — izquierda zona de carga (input file grande, acepta arrastrar) + controles + imagen; derecha resultados.
- Resultados: **barra espectral** con 10 segmentos de ancho = % ; debajo, lista de lecturas: muestra, índice, HEX (botón copiar), %, mini barra.
- Móvil (≤ 640 px): una columna, controles apilados, barra a todo el ancho, filas táctiles ≥ 44 px.
- `app.js`: copiar HEX con `navigator.clipboard`, botón "Copiar paleta" (`:root { --color-1: #…; }`), confirmación "Copiado" + `aria-live`; botón enviar se desactiva con "Analizando…".
- Movimiento: segmentos crecen escalonados al mostrar resultado (scaleX, ~400 ms ease-out), presión de botón; todo desactivado con `prefers-reduced-motion`. Sin JS el HEX sigue seleccionable.

### Archivos
`app.py`, `colors.py`, `templates/index.html`, `static/{style.css,app.js,icon.svg,fonts/}`, `tests/{test_colors.py,test_app.py}`, `requirements.txt` (Flask, numpy, Pillow, gunicorn), `requirements-dev.txt` (pytest), `pytest.ini`, `render.yaml`, `.gitignore`, `.python-version`, `README.md`, y el diseño en `docs/superpowers/specs/2026-12-15-extractor-colores-design.md`.

### Omitido a propósito
Imagen de muestra precargada, elegir nº de colores, formatos RGB/HSL, límite de peticiones (no hay API de pago como en Day 95), fallback de portapapeles para HTTP sin TLS.

## Ejecución
1. Guardar este diseño en `docs/superpowers/specs/…`; crear `.venv` con `py -3.14 -m venv .venv` e instalar requirements-dev.
2. TDD (`superpowers:test-driven-development`): `tests/test_colors.py` con imágenes sintéticas NumPy (70 % rojo/30 % azul → porcentajes; transparencia ignorada; cuantización; brillo fusiona variantes; grises no; degradado fusiona vecinos; máx. 10) → `colors.py`.
3. `tests/test_app.py` (patrón de Day 95): GET 200; POST PNG válido → 10 HEX en HTML; sin archivo / archivo no imagen / delta inválido → 400 con mensaje; > 10 MB → 413 → `app.py`.
4. Plantilla + CSS + JS con frontend-design y emil.
5. Configuración de despliegue y README.

## Verificación
- `.venv\Scripts\python -m pytest` en verde.
- Paridad con el ejemplo: descargar la imagen de prueba de coolphptools a una carpeta propia del scratchpad, subirla con delta 24 y ambos filtros, y comparar con su tabla (#f0a800 22 %, #606030 17 %, #d87800 16 %…). Se esperan colores dominantes iguales o muy cercanos (el remuestreo de Pillow ≠ GD).
- Playwright MCP contra `python app.py`: subir imagen, comprobar 10 filas, clic en un HEX y leer el portapapeles, "Copiar paleta"; capturas a 1280 px, 768 px y 375 px; error con archivo no imagen; consola sin errores.
- `superpowers:verification-before-completion` antes de dar por terminado.

## Cambios durante la implementación
- Filtro brillo: tras leer el código original (`colors.inc.php`), solo se compara con la versión más oscura del tono (canal mínimo en 0); sus otros intentos desbordan a negativo. Los grises medios sí se unen con delta ≤ 32; negro y blanco nunca.
- Filtro degradado: vecinos sobre la rejilla real de valores cuantizados, así 240↔255 también se unen (el original no lo logra).
- Redimensionado con `Image.Resampling.BOX` (promedio por áreas, como GD). Paridad con la imagen del ejemplo: 8 de 10 colores idénticos.
- Servidor: límite de 40 megapíxeles, `draft()` para JPEG grandes y corrección de orientación EXIF.
