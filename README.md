# Cromatógrafo

Como el instrumento de laboratorio que separa una mezcla en sus componentes, separa una imagen en sus colores.

Sube una imagen y obtén sus 10 colores más frecuentes en HEX. Un clic en un color copia su código; "Copiar paleta como CSS" copia los 10 como variables:

```css
:root {
  --color-1: #f09000;
  --color-2: #606030;
  /* … */
}
```

Hecho con Flask (servidor y plantillas), NumPy (conteo de colores) y Pillow (abrir la imagen).

## Cómo funciona

`colors.py` es una reimplementación en NumPy de [Image Color Extract](https://github.com/keplerg/color-extract) (Kepler Gelotte, Apache 2.0):

1. Reduce la imagen a 150 px como máximo y descarta los píxeles transparentes.
2. Redondea cada canal en pasos de **delta** (1–255) y cuenta los colores con `np.unique`.
3. **Unir tonos vecinos de un degradado**: un color a un paso de distancia en un solo canal se suma al más frecuente.
4. **Unir el mismo tono con distinto brillo**: un color se suma a su versión más oscura (canal más bajo en 0) si esa es más frecuente. Negro y blanco nunca se unen, ni los grises con delta > 32.
5. Devuelve los 10 primeros con su porcentaje sobre los píxeles visibles.

Con la imagen de prueba de la página original (delta 24, ambos filtros) coinciden 8 de los 10 colores. Las diferencias vienen de que Pillow y GD no decodifican ni redimensionan igual.

## Ejecutar en local

```bash
py -3.14 -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python app.py        # http://127.0.0.1:5000
.venv\Scripts\python -m pytest     # tests
```

## Publicar en Render

`render.yaml` define un servicio web gratuito con gunicorn. En Render: **New → Blueprint** y elegir el repositorio.

Límites: imágenes de hasta 10 MB y 40 megapíxeles (para no superar los 512 MB de RAM del plan gratuito). No se guarda nada en disco: la vista previa viaja en la propia página.
