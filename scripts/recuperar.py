#!/usr/bin/env python3
"""
Recuperación del Buzón Ciudadano hacia atrás (enero–septiembre de 2026).
Reutiliza el parseo de scrape.py, pero guarda en archivo/ y no toca data/ ni docs/.
Se puede interrumpir: al volver a lanzarlo sigue por donde iba.

Uso: recuperar.py [--desde 2026-01-01] [--minutos 55] [--prueba]
Código de salida: 0 = terminado, 3 = quedan hilos por leer.
"""
import argparse, json, sys, time
from datetime import datetime
from pathlib import Path

import scrape as s

# Desde esta fecha data/ ya está completo: de ahí en adelante solo interesan
# los hilos con varios mensajes, que pueden venir de antes.
CUBIERTO = datetime(2026, 9, 21)
MAX_PAGINAS = 600


def listar_hoja(clave, desde, max_pag):
    """Asuntos de un tema con actividad desde `desde`. Devuelve (asuntos, aviso)."""
    out, vistas = [], set()
    for pag in range(1, max_pag + 1):
        url = (f"{s.BASE}/wb021/was/areaAction.do?idioma=es&accion=areas&claveArea={clave}"
               if pag == 1 else
               f"{s.BASE}/wb021/was/asuntoAction.do?idioma=es&accionAsunto=navegarAsuntos"
               f"&pagActual={pag}&claveAreaAsunto={clave}&responsableAreaAsunto=")
        try:
            html = s.fetch(url)
        except Exception as e:
            return out, f"error en la página {pag}: {e}"
        asuntos = s.parse_asuntos(html)
        nuevos = [a for a in asuntos if a["url"] not in vistas]
        if not nuevos:                       # vacía o repetida: no hay más
            return out, f"sin asuntos nuevos en la página {pag}" if pag > 1 else ""
        vistas.update(a["url"] for a in nuevos)
        out += [a for a in nuevos if a["fecha"] >= desde]
        if asuntos[-1]["fecha"] < desde or not s.tiene_siguiente(html):
            return out, ""
        time.sleep(s.PAUSA)
    return out, f"cortado en la página {max_pag}"


def listar(desde, prueba):
    hojas = s.descubrir_hojas()
    print(f"{len(hojas)} temas")
    if prueba:
        hojas = hojas[:2]
    todos, avisos = {}, []
    for clave, nombre, raiz in hojas:
        asuntos, aviso = listar_hoja(clave, desde, MAX_PAGINAS)
        antiguo = min((a["fecha"] for a in asuntos), default=None)
        print(f"  {raiz} › {nombre}: {len(asuntos)} (hasta {antiguo:%d/%m/%Y})" if antiguo
              else f"  {raiz} › {nombre}: 0", f"⚠ {aviso}" if aviso else "", flush=True)
        if aviso:
            avisos.append(f"{raiz} › {nombre}: {aviso}")
        for a in asuntos:
            if a["extracto"].startswith(s.TRASLADO):
                continue
            if a["fecha"] >= CUBIERTO and a["n_comentarios"] <= 1:
                continue
            todos[a["url"]] = {**a, "fecha": a["fecha"].isoformat(), "tema": nombre, "area": raiz}
    return {"desde": desde.isoformat(), "avisos": avisos, "fallos": [],
            "hilos": sorted(todos.values(), key=lambda a: a["fecha"])}


def guardar(f, datos):
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=0), encoding="utf-8")
    tmp.replace(f)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--desde", default="2026-01-01")
    p.add_argument("--minutos", type=float, default=55)
    p.add_argument("--prueba", action="store_true", help="dos temas y 30 hilos, en /tmp")
    o = p.parse_args()
    desde, fin = datetime.fromisoformat(o.desde), time.time() + o.minutos * 60
    dest = Path("/tmp/archivo_prueba" if o.prueba else "archivo")
    dest.mkdir(exist_ok=True)

    flista = dest / "_lista.json"
    if flista.exists():
        lista = json.loads(flista.read_text(encoding="utf-8"))
    else:
        lista = listar(desde, o.prueba)
        if not lista["hilos"]:
            sys.exit("No se ha encontrado ningún hilo: no se guarda nada")
        guardar(flista, lista)

    semanas = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in dest.glob("????-W??.json")}
    hechos = {a["url"] for v in semanas.values() for a in v} | set(lista["fallos"])
    pend = [a for a in lista["hilos"] if a["url"] not in hechos]
    print(f"{len(lista['hilos'])} hilos en la lista, {len(pend)} por leer", flush=True)
    if o.prueba:
        pend = pend[:15] + pend[-15:]

    sucias, seguidos, leidos = set(), 0, 0
    for a in pend:
        if time.time() > fin:
            break
        try:
            mensajes = s.parse_hilo(s.fetch(a["url"]))
            seguidos = 0
        except Exception as e:
            print(f"  ⚠ {a['url']}: {e}", file=sys.stderr)
            seguidos += 1
            if seguidos >= 10:               # la web no responde: seguir otro rato
                print("Diez fallos seguidos, se para aquí")
                break
            lista["fallos"].append(a["url"])
            continue
        a = {**a, "mensajes": [
            {"autor": au, "fecha": f.isoformat(), "ayto": ayto, "texto": txt[:3000]}
            for au, f, ayto, _, txt in mensajes if f >= desde]}
        y, w, _ = datetime.fromisoformat(a["fecha"]).isocalendar()
        sem = f"{y}-W{w:02d}"
        semanas.setdefault(sem, []).append(a)
        sucias.add(sem)
        leidos += 1
        if leidos % 250 == 0:
            print(f"  {leidos} leídos", flush=True)
        time.sleep(s.PAUSA)

    for sem in sucias:
        guardar(dest / f"{sem}.json", sorted(semanas[sem], key=lambda x: x["fecha"]))
    guardar(flista, lista)
    n_msj = sum(len(a["mensajes"]) for v in semanas.values() for a in v)
    quedan = len(lista["hilos"]) - sum(map(len, semanas.values())) - len(lista["fallos"])
    print(f"Leídos {leidos}; {n_msj} mensajes guardados; {len(lista['fallos'])} fallos; quedan {quedan}")
    if o.prueba:
        for v in semanas.values():
            for a in v[:3]:
                m = a["mensajes"]
                print(" ·", a["fecha"][:10], a["titulo"][:60], "|", len(m), "de", a["n_comentarios"],
                      "|", m[0]["texto"][:80] if m else "SIN MENSAJES")
    elif quedan:
        sys.exit(3)


if __name__ == "__main__":
    main()
