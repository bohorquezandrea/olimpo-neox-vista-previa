#!/usr/bin/env python3
"""Arma index.html (vista previa) desde las fuentes legibles de src/.

  src/estilos.css      CSS del contenido enriquecido (clases nebula-)
  src/plantilla.html   plantilla con marcadores {{CLAVE}}
  src/lineas.json      valores por línea (A, D, CONV, PORT)
  src/skus.json        valores y ajustes por SKU
  src/bloques/*.html   bloques que cambian según la línea
  src/shell.html       página de vista previa (selector de referencias)

Uso: python3 build.py            -> escribe index.html
     python3 build.py --check    -> solo valida que todos los marcadores se resuelvan
"""
import base64, gzip, html, io, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
BLOQUES = SRC / "bloques"


def bloque(nombre):
    return (BLOQUES / nombre).read_text(encoding="utf-8")


def llenar(tpl, valores):
    def rep(m):
        k = m.group(1)
        if k not in valores:
            raise KeyError(f"Falta el valor {k}")
        return valores[k]
    return re.sub(r"\{\{([A-Z0-9_]+)\}\}", rep, tpl)


def bloques_por_linea(base):
    """Marcadores que se arman con bloques según la línea."""
    out = {}
    for linea, b in base.items():
        b = dict(b)
        # Sello redondo sobre el producto en el hero (solo líneas con SELLO_VALOR, p. ej. Clase A)
        b["HERO_SELLO"] = llenar(bloque("sello-hero.html"), b) if b.get("SELLO_VALOR") else ""
        out[linea] = b
    return out


def armar_datos():
    base = json.loads((SRC / "lineas.json").read_text(encoding="utf-8"))
    skus = json.loads((SRC / "skus.json").read_text(encoding="utf-8"))
    return {
        "css": (SRC / "estilos.css").read_text(encoding="utf-8"),
        "tpl": (SRC / "plantilla.html").read_text(encoding="utf-8"),
        "base": bloques_por_linea(base),
        "skus": skus,
    }


def render_sku(D, sku):
    """Mismo algoritmo que build() del script de la página (para validar)."""
    d = D["skus"][sku]; t = D["tpl"]
    for a, b in d["p"]:
        t = b.join(t.split(a))
    base = D["base"][d["l"]]
    falt = []
    def rep(m):
        k = m.group(1)
        if k in d["v"]:
            return d["v"][k]
        if k in base:
            return base[k]
        falt.append(k); return m.group(0)
    return re.sub(r"\{\{([A-Z0-9_]+)\}\}", rep, t), falt


def main():
    D = armar_datos()
    errores = []
    for sku in D["skus"]:
        _, falt = render_sku(D, sku)
        if falt:
            errores.append(f"{sku}: sin valor para {sorted(set(falt))}")
    if errores:
        print("\n".join(errores)); sys.exit(1)
    if "--check" in sys.argv:
        print(f"OK: {len(D['skus'])} SKUs sin marcadores pendientes"); return
    payload = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as f:
        f.write(payload.encode("utf-8"))
    z = base64.b64encode(buf.getvalue()).decode()
    shell = (SRC / "shell.html").read_text(encoding="utf-8")
    (ROOT / "index.html").write_text(shell.replace("@@Z@@", z), encoding="utf-8")
    print(f"index.html listo · {len(D['skus'])} SKUs · {len(z)//1024} KB de datos")


if __name__ == "__main__":
    main()
