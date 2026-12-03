#!/usr/bin/env python3
"""
Limpieza única del histórico (data/AAAA-Www.json).

Hasta dic. 2026 cada pasada del scraper añadía otra copia del mismo hilo,
porque las fechas "hace N días" cambiaban en cada ejecución. Este script deja
una sola entrada por hilo y semana, marca las fechas aproximadas y decodifica
las entidades HTML (&ordm;, …) que quedaron en títulos y extractos.

Uso (desde la raíz del repo):  python scripts/limpiar_historico.py
"""
import html, json
from pathlib import Path

DATA = Path("data")

def aprox(a):
    # Las fechas "hace N …" se calculaban restando a la hora actual,
    # por eso son las únicas que llevan microsegundos.
    return a.get("fecha_aprox", "." in a["fecha"])

def mejor(a, b):
    """De dos copias del mismo hilo, la más completa (más mensajes);
    a igualdad, la de fecha exacta; si no, la más reciente."""
    ka = (a["n_comentarios"], not aprox(a), a["fecha"])
    kb = (b["n_comentarios"], not aprox(b), b["fecha"])
    return a if ka >= kb else b

total_antes = total_despues = 0
for f in sorted(DATA.glob("????-W??.json")):
    filas = json.loads(f.read_text(encoding="utf-8"))
    por_url = {}
    for a in filas:
        a["fecha_aprox"] = aprox(a)
        for k in ("titulo", "extracto", "tema", "autor"):
            if isinstance(a.get(k), str):
                a[k] = html.unescape(a[k]).replace("\xa0", " ")
        for v in a.get("vecinos", []):
            v["autor"] = html.unescape(v["autor"])
        por_url[a["url"]] = mejor(a, por_url[a["url"]]) if a["url"] in por_url else a
    limpio = sorted(por_url.values(), key=lambda x: x["fecha"])
    f.write_text(json.dumps(limpio, ensure_ascii=False, indent=0), encoding="utf-8")
    total_antes += len(filas); total_despues += len(limpio)
    print(f"{f.name}: {len(filas)} → {len(limpio)}")

print(f"\nTotal: {total_antes} → {total_despues}")
