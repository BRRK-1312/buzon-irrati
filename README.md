# Buzón Ciudadano · Herramienta para radio

Recoge los comentarios del Buzón Ciudadano de Vitoria-Gasteiz de los últimos
días y los publica como página web consultable, para preparar el programa
BUZON ZIUDADANO (Hala Bedi irratia).

**URL de la herramienta:** https://brrk-1312.github.io/buzon-irrati/

## Uso

- **Actualización automática:** dos veces al día, con los datos listos hacia
  las 7:00 y las 17:00 en invierno (8:00 y 18:00 en verano).
- **Actualizar cuando quieras:** Actions → *Actualizar Buzón* → Run workflow.
  Puedes indicar cuántos días hacia atrás quieres (7 por defecto).
- **Pasar la selección a otro ordenador:** los ★ se guardan en el navegador.
  *Exportar* descarga un archivo con los marcados; en el otro ordenador,
  *Importar* lo carga y lo suma a lo que ya hubiera marcado allí.

## Cómo funciona

El buzón organiza los comentarios en áreas (Espacio público, Movilidad…) y
dentro de cada una en temas concretos (Alumbrado público, Zonas verdes…).
`scripts/scrape.py` descubre todos los temas, recorre sus asuntos hasta
llegar al período pedido, lee los hilos con varios mensajes y genera
`docs/index.html`, que GitHub Actions publica en Pages.

La página agrupa los comentarios por día y permite filtrar por tema, estado
de ánimo, idioma y texto libre, marcar comentarios para el programa y copiarlos.

- **Idioma:** se detecta en la propia página contando palabras frecuentes de
  cada lengua en el título y el extracto. *Euskera* incluye los hilos
  bilingües (etiqueta «elebiduna»).
- **Por interés:** ordena por una puntuación sencilla: +3 por cada persona
  distinta que escribe en el hilo esta semana (a partir de la segunda), +1 por
  mensaje de vecinos esta semana (máx. 8), hasta +4 por lo largo que es el hilo
  (log2 de participantes), +4 si vuelven a escribir tras la respuesta
  municipal y +3 / +1 si el ánimo es muy triste / triste. Se ajusta en la
  función `interes()` de `scripts/scrape.py`. Suman además +2 cada uno: tema
  en pico, hilo crónico y una semana o más sin respuesta.
- **Sin respuesta:** hilos en los que un vecino escribió después de la última
  respuesta municipal (o en los que nunca hubo respuesta), con los días que
  llevan esperando. Debajo, los temas con la mediana de respuesta más lenta
  (respuestas dadas en el período, mínimo 3).
- **Dónde:** barrios de una lista fija y calles, plazas y avenidas nombradas
  en el texto; muestra los lugares que salen en varios hilos.
- **Crónicos y picos:** «N semanas» si el hilo ha tenido actividad en 3 o más
  de las últimas 8 semanas; ▲ y «tema en pico» si un tema tiene al menos 4
  comentarios y dobla su media de las 4 semanas anteriores.
- **Texto completo:** se guarda el mensaje que abre cada hilo (hasta 3.000
  caracteres); pulsando el extracto se lee entero y es lo que copia
  «Copiar selección».

## Tarjetas para Instagram

`instagram.html` se publica en https://brrk-1312.github.io/buzon-irrati/instagram.html
junto con una copia de `data/`. Genera posts 4:5, stories 9:16 y el carrusel semanal
con la estética del programa, más el pie de foto en euskera. Las fotos que el vecino
adjunta al abrir el hilo se descargan en cada ejecución a `docs/fotos/<clave>.jpg`
(1080 px) y su clave queda en el campo `fotos` del asunto; solo están las del período
de la última ejecución. Para otras, la página permite añadir la imagen a mano.

## Histórico

Cada ejecución guarda los asuntos en `data/AAAA-Www.json` (una entrada por
hilo y semana ISO). Con eso la página compara cada tema con el período
anterior y con la media de las 4 semanas previas, y cuenta quién escribe más.
`data/_cobertura.json` indica desde cuándo el histórico está completo.

Cuando el buzón solo dice «hace N días/horas», la hora no se conoce: el
script intenta leerla dentro del hilo y, si no puede, guarda
`"fecha_aprox": true` y la página muestra `≈` en lugar de la hora.

`scripts/limpiar_historico.py` es una limpieza única (dic. 2026) que quitó
las copias repetidas que generaban las versiones anteriores del scraper.

## Puesta en marcha desde cero

1. **Settings → Actions → General → Workflow permissions** → *Read and
   write permissions*.
2. **Settings → Pages** → Source: *GitHub Actions*.
3. **Actions → Actualizar Buzón → Run workflow**.
