# Hito a hito · cómo añadir una ruta

> BORRADOR. Se irá afinando con las primeras rutas reales. Cuando salga bien
> tres semanas seguidas, este archivo será el procedimiento definitivo.

Web estática (Jekyll, la compila GitHub Pages) con rutas a pie por la Sierra
Norte de Madrid. Todo el texto de la web va en castellano.

## Qué me pasa el autor cada semana
- Un track GPX.
- Fotos (en el orden que sea; se ordenan por fecha EXIF).
- Notas: nombre de la ruta, fecha, municipio, dificultad y comentarios
  (agua, señalización, perros, época, cómo llegar, incidencias).

## Pasos
1. Elegir el slug: `AAAA-MM-DD-nombre-en-minusculas-sin-tildes`, con la fecha
   en que se hizo la ruta.
2. Procesar los archivos:
   `python3 scripts/nueva_ruta.py --gpx <gpx> --fotos <carpeta> --slug <slug> --titulo "<título>" --municipio "<municipio>"`.
   Esto crea `_rutas/<slug>.md` y `assets/rutas/<slug>/` (GPX limpio sin horas ni pulso, track.json y fotos
   redimensionadas y sin EXIF). Los campos calculados no se tocan a mano.
3. Rellenar el front matter: zona, resumen (1–2 frases), dificultad
   (Fácil | Moderada | Difícil), tipo (revisar el que propone el script), salida,
   época, agua, señalización, perros, portada (la foto más representativa)
   y los pies de foto.
4. Escribir el cuerpo: descripción por tramos con puntos kilométricos sacados del
   track (`track.json`: [lat, lon, altitud, km]), y las secciones «Cómo llegar» y «Notas».
   No inventar nada: lo que no esté en las notas o en el track se pregunta.
5. Comprobar en local: `jekyll build` y revisar la página (ficha, mapa, perfil, fotos).
6. Enseñar el resultado al autor ANTES de publicar. Tras su visto bueno: commit y push.
7. Si una ruta no tiene fotos, se publica igual (cabecera con curvas de nivel) y se añaden después con `--fotos`.

## Estilo de los textos
- Tono de guía de montaña: práctico, en segunda persona, frases cortas.
- Seguridad sin dramatismo: hielo en invierno, calor en verano, ganado, cancelas.
- Breve: los recuadros y destacados, dos o tres frases. Sin citar de dónde sale cada dato
  («según el panel», «como indica el cartel»): se cuenta directamente.
