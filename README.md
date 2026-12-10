# Hito a hito

Rutas a pie por la Sierra Norte de Madrid. Web estática con Jekyll para GitHub Pages.

- `_rutas/`: una ficha por ruta (Markdown con front matter).
- `assets/rutas/<ruta>/`: track GPX, track simplificado y fotos.
- `scripts/nueva_ruta.py`: procesa el GPX y las fotos de una ruta nueva (Python 3 + Pillow).
- `CLAUDE.md`: procedimiento para añadir rutas.

Prueba en local: `bundle install && bundle exec jekyll serve`, y abre http://localhost:4000/hito-a-hito/
