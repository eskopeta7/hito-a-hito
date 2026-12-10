#!/usr/bin/env python3
"""Prepara una ruta nueva a partir de un track GPX y una carpeta de fotos.

Uso:
    python3 scripts/nueva_ruta.py --gpx ruta.gpx --fotos carpeta/ \
        --slug 2026-12-14-hayedo-de-montejo --titulo "Hayedo de Montejo" \
        --municipio "Montejo de la Sierra"

Qué hace:
  1. Lee el GPX y calcula distancia, desniveles, altitudes, tipo de ruta y
     duración estimada (método MIDE).
  2. Guarda en assets/rutas/<slug>/ un GPX limpio para descargar (sin horas
     ni pulso) y un
     track.json simplificado para el mapa y el perfil.
  3. Redimensiona las fotos (1600 px y miniatura de 600 px), les quita los
     metadatos EXIF y apunta dónde se hizo cada una si traen GPS.
  4. Crea _rutas/<slug>.md con los datos calculados y huecos para el texto.
     Si el .md ya existe, solo actualiza los datos calculados (--forzar para
     regenerarlo entero).

Solo necesita Python 3 y Pillow.
"""
import argparse
import json
import math
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EXT_FOTOS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


# --------------------------------------------------------------------------- GPX
def leer_gpx(ruta):
    arbol = ET.parse(ruta)
    puntos = []
    for el in arbol.iter():
        etiqueta = el.tag.split("}")[-1]
        if etiqueta not in ("trkpt", "rtept"):
            continue
        lat, lon = float(el.get("lat")), float(el.get("lon"))
        ele = None
        for hijo in el:
            if hijo.tag.split("}")[-1] == "ele" and hijo.text:
                ele = float(hijo.text)
        puntos.append([lat, lon, ele])
    if len(puntos) < 2:
        sys.exit("El GPX no tiene puntos de track.")
    # Rellena altitudes ausentes con la anterior conocida
    ultima = next((p[2] for p in puntos if p[2] is not None), 0.0)
    for p in puntos:
        if p[2] is None:
            p[2] = ultima
        ultima = p[2]
    return puntos


def haversine(a, b):
    r = 6371008.8
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dla, dlo = la2 - la1, math.radians(b[1] - a[1])
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def suavizar_altitud(dist, ele, ventana=60.0):
    """Media móvil por distancia (±ventana/2 metros) para quitar ruido del GPS."""
    out, i0, i1, n = [], 0, 0, len(ele)
    suma = 0.0
    for i in range(n):
        while i1 < n and dist[i1] <= dist[i] + ventana / 2:
            suma += ele[i1]
            i1 += 1
        while dist[i0] < dist[i] - ventana / 2:
            suma -= ele[i0]
            i0 += 1
        out.append(suma / (i1 - i0))
    return out


def desniveles(ele, umbral=4.0):
    """Suma subidas y bajadas ignorando oscilaciones menores que el umbral."""
    sube = baja = 0.0
    ref = ele[0]
    for e in ele[1:]:
        d = e - ref
        if d >= umbral:
            sube += d
            ref = e
        elif d <= -umbral:
            baja -= d
            ref = e
    return sube, baja


def duracion_mide(km, sube, baja):
    """Tiempo MIDE: 4 km/h en llano, 400 m/h subiendo y 600 m/h bajando."""
    th = km / 4.0
    tv = sube / 400.0 + baja / 600.0
    horas = max(th, tv) + min(th, tv) / 2
    minutos = int(round(horas * 60 / 5.0) * 5)
    return max(minutos, 5)


def texto_duracion(minutos):
    h, m = divmod(minutos, 60)
    if h == 0:
        return f"{m} min"
    return f"{h} h" if m == 0 else f"{h} h {m:02d} min"


def analizar(puntos):
    dist = [0.0]
    for a, b in zip(puntos, puntos[1:]):
        dist.append(dist[-1] + haversine(a, b))
    ele_s = suavizar_altitud(dist, [p[2] for p in puntos])
    sube, baja = desniveles(ele_s)
    km = dist[-1] / 1000
    cierre = haversine(puntos[0], puntos[-1])
    # ¿Ida y vuelta? El punto más lejano de la salida cae a mitad de recorrido
    # y la vuelta pasa cerca de la ida.
    tipo = "Lineal"
    if cierre < 300:
        tipo = "Circular"
        idx_lejos = max(range(len(puntos)), key=lambda i: haversine(puntos[0], puntos[i]))
        if 0.4 < dist[idx_lejos] / dist[-1] < 0.6:
            ida = puntos[: idx_lejos + 1 : max(1, idx_lejos // 40)]
            vuelta = puntos[idx_lejos:]
            cerca = sum(1 for p in ida if min(haversine(p, q) for q in vuelta[:: max(1, len(vuelta) // 200)]) < 60)
            if cerca / len(ida) > 0.8:
                tipo = "Ida y vuelta"
    lats, lons = [p[0] for p in puntos], [p[1] for p in puntos]
    minutos = duracion_mide(km, sube, baja)
    return {
        "dist": dist,
        "ele_s": ele_s,
        "distancia_km": round(km, 1),
        "desnivel_positivo": int(round(sube)),
        "desnivel_negativo": int(round(baja)),
        "altitud_max": int(round(max(ele_s))),
        "altitud_min": int(round(min(ele_s))),
        "duracion_min": minutos,
        "duracion": texto_duracion(minutos),
        "tipo": tipo,
        "inicio": [round(puntos[0][0], 5), round(puntos[0][1], 5)],
        "limites": [[round(min(lats), 5), round(min(lons), 5)], [round(max(lats), 5), round(max(lons), 5)]],
    }


def track_simplificado(puntos, dist, ele_s, paso=15.0):
    """Un punto cada ~15 m: [lat, lon, altitud, km]."""
    out, ultimo = [], -1e9
    for i, p in enumerate(puntos):
        if dist[i] - ultimo >= paso or i == len(puntos) - 1:
            out.append([round(p[0], 5), round(p[1], 5), round(ele_s[i]), round(dist[i] / 1000, 3)])
            ultimo = dist[i]
    return out


def escribir_gpx_limpio(puntos, nombre, destino):
    """GPX para descargar: solo posición y altitud (sin horas, pulso ni datos del reloj)."""
    from xml.sax.saxutils import escape

    filas = "\n".join(f'      <trkpt lat="{p[0]:.6f}" lon="{p[1]:.6f}"><ele>{p[2]:.1f}</ele></trkpt>' for p in puntos)
    destino.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="Hito a hito" xmlns="http://www.topografix.com/GPX/1/1">\n'
        f"  <trk>\n    <name>{escape(nombre)}</name>\n    <trkseg>\n{filas}\n    </trkseg>\n  </trk>\n</gpx>\n"
    )


# ------------------------------------------------------------------------- fotos
def gps_exif(img):
    try:
        gps = img.getexif().get_ifd(0x8825)
        if not gps or 2 not in gps or 4 not in gps:
            return None

        def grados(v, ref):
            g = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
            return -g if ref in ("S", "W") else g

        return [round(grados(gps[2], gps.get(1, "N")), 5), round(grados(gps[4], gps.get(3, "E")), 5)]
    except Exception:
        return None


def fecha_exif(img):
    try:
        exif = img.getexif()
        valor = exif.get_ifd(0x8769).get(36867) or exif.get(306)
        return datetime.strptime(valor, "%Y:%m:%d %H:%M:%S") if valor else None
    except Exception:
        return None


def procesar_fotos(origen, destino):
    from PIL import Image, ImageOps

    try:
        import pillow_heif  # opcional, para fotos de iPhone

        pillow_heif.register_heif_opener()
    except ImportError:
        pass

    archivos = sorted(p for p in Path(origen).iterdir() if p.suffix.lower() in EXT_FOTOS)
    datos = []
    for f in archivos:
        with Image.open(f) as img:
            datos.append((fecha_exif(img) or datetime.max, f.name, f, gps_exif(img)))
    datos.sort(key=lambda d: (d[0], d[1]))  # orden cronológico si hay fecha

    destino.mkdir(parents=True, exist_ok=True)
    (destino / "mini").mkdir(exist_ok=True)
    fotos = []
    for n, (_, _, f, gps) in enumerate(datos, 1):
        nombre = f"{n:02d}.jpg"
        with Image.open(f) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            grande = img.copy()
            grande.thumbnail((1600, 1600), Image.LANCZOS)
            grande.save(destino / nombre, "JPEG", quality=82, optimize=True, progressive=True)
            mini = img.copy()
            mini.thumbnail((640, 640), Image.LANCZOS)
            mini.save(destino / "mini" / nombre, "JPEG", quality=78, optimize=True, progressive=True)
            fotos.append({"archivo": nombre, "pie": "", "ancho": grande.width, "alto": grande.height, "gps": gps, "original": f.name})
    return fotos


# ----------------------------------------------------------------- front matter
CAMPOS_CALCULADOS = [
    "distancia_km", "desnivel_positivo", "desnivel_negativo", "altitud_max",
    "altitud_min", "duracion", "duracion_min", "inicio", "limites",
]


def yaml_valor(v):
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if v is None:
        return '""'
    return json.dumps(v)


def bloque_fotos(fotos):
    if not fotos:
        return "fotos: []\n"
    lineas = ["fotos:"]
    for f in fotos:
        lineas.append(f"  - archivo: {f['archivo']}")
        lineas.append(f"    pie: {yaml_valor(f['pie'])}  # original: {f['original']}")
        lineas.append(f"    ancho: {f['ancho']}")
        lineas.append(f"    alto: {f['alto']}")
        if f["gps"]:
            lineas.append(f"    gps: {json.dumps(f['gps'])}")
    return "\n".join(lineas) + "\n"


def front_matter_nuevo(a, args, fotos):
    calc = "\n".join(f"{k}: {yaml_valor(a[k])}" for k in CAMPOS_CALCULADOS)
    return f"""---
titulo: {yaml_valor(args.titulo or "TÍTULO DE LA RUTA")}
municipio: {yaml_valor(args.municipio or "MUNICIPIO")}
zona: ""                 # p. ej. "Valle del Lozoya", "Sierra del Rincón"
resumen: ""              # una o dos frases para la tarjeta de portada
dificultad: "Moderada"   # Fácil | Moderada | Difícil
tipo: {yaml_valor(a["tipo"])}         # Circular | Lineal | Ida y vuelta
salida: ""               # nombre del punto de salida (aparcamiento, plaza...)
epoca: ""                # mejor época
agua: ""                 # fuentes en el camino
senalizacion: ""         # p. ej. "PR-M 17, bien señalizada"
perros: ""               # sí / con correa / no recomendable
portada: {fotos[0]['archivo'] if fotos else '""'}
# ---- calculado por scripts/nueva_ruta.py (no editar a mano) ----
{calc}
# ----------------------------------------------------------------
{bloque_fotos(fotos)}---

Descripción de la ruta.

## Cómo llegar

## Notas
"""


def actualizar_front_matter(texto, a, fotos):
    for k in CAMPOS_CALCULADOS:
        texto = re.sub(rf"^{k}:.*$", f"{k}: {yaml_valor(a[k])}", texto, count=1, flags=re.M)
    if fotos is not None:
        texto = re.sub(r"^fotos:.*?(?=^---$)", bloque_fotos(fotos), texto, count=1, flags=re.M | re.S)
    return texto


# -------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gpx", required=True)
    ap.add_argument("--fotos", help="carpeta con las fotos originales")
    ap.add_argument("--slug", required=True, help="AAAA-MM-DD-nombre-de-la-ruta")
    ap.add_argument("--titulo")
    ap.add_argument("--municipio")
    ap.add_argument("--forzar", action="store_true", help="regenera el .md aunque exista")
    args = ap.parse_args()

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", args.slug):
        sys.exit("El slug debe ser AAAA-MM-DD-nombre-en-minusculas-sin-tildes")

    puntos = leer_gpx(args.gpx)
    a = analizar(puntos)
    carpeta = RAIZ / "assets" / "rutas" / args.slug
    carpeta.mkdir(parents=True, exist_ok=True)
    escribir_gpx_limpio(puntos, args.titulo or args.slug, carpeta / "track.gpx")
    (carpeta / "track.json").write_text(json.dumps(track_simplificado(puntos, a["dist"], a["ele_s"]), separators=(",", ":")))

    fotos = None
    if args.fotos:
        if (carpeta / "fotos").exists():
            shutil.rmtree(carpeta / "fotos")
        fotos = procesar_fotos(args.fotos, carpeta / "fotos")

    md = RAIZ / "_rutas" / f"{args.slug}.md"
    md.parent.mkdir(exist_ok=True)
    if md.exists() and not args.forzar:
        md.write_text(actualizar_front_matter(md.read_text(), a, fotos))
        print(f"Actualizado {md.relative_to(RAIZ)}")
    else:
        md.write_text(front_matter_nuevo(a, args, fotos or []))
        print(f"Creado {md.relative_to(RAIZ)}")

    print(json.dumps({k: a[k] for k in CAMPOS_CALCULADOS + ["tipo"]}, ensure_ascii=False, indent=2))
    if fotos:
        print(f"{len(fotos)} fotos procesadas ({sum(1 for f in fotos if f['gps'])} con GPS)")


if __name__ == "__main__":
    main()
