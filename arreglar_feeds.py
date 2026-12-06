#!/usr/bin/env python3
"""
Arregla los feeds RSS de PubMed para lectores que solo leen <description>.

PubMed mete el abstract completo en <content:encoded> y en <description>
solo un trozo (la conclusión o el principio). Este script descarga cada feed
del OPML, copia el abstract completo a <description> y guarda el resultado
en docs/feeds/<nombre>.xml, más un docs/legi.opml para importar en Legi.

Solo usa la biblioteca estándar de Python.

Uso:
    python3 arreglar_feeds.py feeds.opml https://TU_USUARIO.github.io/pubmed-fulltext
"""
import io
import re
import sys
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import quoteattr

CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
UA = "Mozilla/5.0 (pubmed-fulltext RSS fixer; personal use)"
OUT = Path("docs")


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower() or "feed"


def leer_opml(ruta):
    """Devuelve [(carpeta, titulo, url)]."""
    feeds = []
    body = ET.parse(ruta).getroot().find("body")

    def recorrer(nodo, carpeta):
        for o in nodo.findall("outline"):
            url = o.get("xmlUrl")
            if url:
                feeds.append((carpeta, o.get("title") or o.get("text"), url))
            else:
                recorrer(o, o.get("title") or o.get("text") or carpeta)

    recorrer(body, "")
    return feeds


def descargar(url):
    url = url.replace("http://", "https://", 1)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:  # sigue redirecciones
        return r.read()


def arreglar(xml_bytes):
    # Registrar los namespaces del feed para no estropear prefijos al reescribir
    for _, (prefijo, uri) in ET.iterparse(io.BytesIO(xml_bytes), events=["start-ns"]):
        ET.register_namespace(prefijo, uri)
    root = ET.fromstring(xml_bytes)
    cambiados = 0
    for item in root.iter("item"):
        enc = item.find(CONTENT)
        if enc is None or not (enc.text or "").strip():
            continue
        desc = item.find("description")
        if desc is None:
            desc = ET.SubElement(item, "description")
        desc.text = enc.text
        item.remove(enc)  # así ningún lector vuelve al texto corto
        cambiados += 1
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), cambiados


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    opml, base = sys.argv[1], sys.argv[2].rstrip("/")
    (OUT / "feeds").mkdir(parents=True, exist_ok=True)

    salida = []  # (carpeta, titulo, url_nueva)
    errores = 0
    for carpeta, titulo, url in leer_opml(opml):
        nombre = slug(titulo) + ".xml"
        destino = OUT / "feeds" / nombre
        try:
            datos, n = arreglar(descargar(url))
            destino.write_bytes(datos)
            print(f"OK   {titulo}: {n} abstracts completos")
        except Exception as e:  # si falla, se conserva la versión anterior
            errores += 1
            print(f"FALLO {titulo}: {e}", file=sys.stderr)
        if destino.exists():
            salida.append((carpeta, titulo, f"{base}/feeds/{nombre}"))
        time.sleep(1)  # amable con NCBI

    # OPML para importar en Legi
    lineas = ['<?xml version="1.0" encoding="UTF-8"?>', '<opml version="1.0">',
              "<head><title>PubMed abstracts completos</title></head>", "<body>"]
    carpetas = {}
    for c, t, u in salida:
        carpetas.setdefault(c, []).append((t, u))
    for c, items in carpetas.items():
        if c:
            lineas.append(f"<outline text={quoteattr(c)} title={quoteattr(c)}>")
        for t, u in items:
            lineas.append(f'<outline type="rss" text={quoteattr(t)} '
                          f"title={quoteattr(t)} xmlUrl={quoteattr(u)}/>")
        if c:
            lineas.append("</outline>")
    lineas += ["</body>", "</opml>"]
    (OUT / "legi.opml").write_text("\n".join(lineas), encoding="utf-8")
    print(f"\n{len(salida)} feeds publicados, {errores} errores")


if __name__ == "__main__":
    main()
