# Base de conocimiento de Envero

Esta carpeta es la **única fuente de verdad** de la tienda:
- el backend la lee para el catálogo, las fichas de vino y las páginas de la tienda;
- los mismos ficheros se sincronizan a S3 y la Knowledge Base de Bedrock los indexa para el sumiller.

Solo se sincronizan las carpetas `wines/`, `guides/` y `store/`. Este README no se indexa.

## Contexto real, productos ficticios

| | Contenido | Carpeta |
|---|---|---|
| **Real y verificado** | Denominaciones de origen, uvas, normativa de crianza, tipos de jerez, espumosos, servicio, conservación, maridaje y glosario | `guides/` |
| **Ficticio pero verosímil** | Bodegas, vinos, precios y políticas de la tienda | `wines/`, `store/` |

Las bodegas y los vinos son inventados, pero coherentes: uvas autorizadas en su D.O., crianzas que cumplen la normativa, graduaciones y temperaturas plausibles, y notas de cata típicas de esa uva y esa zona. Antes de fijar los nombres, se ha comprobado con búsquedas que no coinciden con bodegas ni marcas conocidas. En el repositorio no hay nombres, etiquetas, imágenes ni notas de cata de bodegas o vinos reales.

## Contenido actual

- `wines/`: 24 fichas (9 tintos, 6 blancos, 2 rosados, 3 espumosos, 2 generosos y 2 dulces) de 16 denominaciones, entre 7,50 € y 38 €.
- `guides/`: 31 guías, una por cada denominación del catálogo (`do-*.md`), y guías temáticas: uvas, elaboración, envejecimiento, tipos de jerez, espumosos, servicio, conservación, siete de maridaje y un glosario de cata.
- `store/`: 7 páginas de la tienda: envíos, devoluciones y roturas, venta responsable, formas de pago, regalos, filosofía y preguntas frecuentes.

## Formato

Todos los documentos son Markdown con front matter YAML, en español de España.

### Ficha de vino (`wines/<id>.md`)

```markdown
---
id: piedramar-2025            # igual que el nombre del fichero
doc_type: wine
name: Piedramar 2025
winery: Adega Castro Mareiro
type: blanco                  # tinto | blanco | rosado | espumoso | generoso | dulce
do: Rías Baixas               # nombre oficial; debe estar en KNOWN_DOS de validate-kb.py
subzone: Val do Salnés        # opcional, solo si es una subzona real
grapes: [Albariño]            # nombre canónico de la uva (Tempranillo, no "tinta del país")
vintage: 2025                 # null en vinos sin añada
aging: joven                  # joven | roble | crianza | reserva | gran reserva |
                              # crianza biológica | crianza oxidativa | otro
abv: 12.5
volume_ml: 750
price_eur: 14.50
serving_temp: "8–10 °C"
style_tags: [cítrico, salino, fresco]
pairing_tags: [marisco, pescado, arroces]
bottle:                       # colores de la botella ilustrada del frontend
  glass: "#b9c48a"
  capsule: "#4b5563"
updated: 2026-11-30
---

## La bodega
## Nota de cata
**Vista:** … **Nariz:** … **Boca:** …
## Maridaje
## Servicio y conservación
```

### Guía (`guides/<id>.md`) y página de tienda (`store/<id>.md`)

```markdown
---
id: do-rioja
doc_type: guide               # guide | store
title: "D.O.Ca. Rioja"
category: denominacion        # solo en guías: denominacion | uvas | elaboracion | envejecimiento |
                              # jerez | espumosos | servicio | conservacion | maridaje | glosario
do: Rioja                     # solo en guías de denominación
summary: "Una frase para tarjetas y enlaces."
updated: 2026-11-30
---
```

### Metadatos para Bedrock

Cada `.md` tiene al lado un `<fichero>.md.metadata.json` **generado** (no lo edites a mano):

```json
{ "metadataAttributes": { "doc_id": "piedramar-2025", "doc_type": "wine", "title": "Piedramar 2025" } }
```

Solo lleva textos y números, porque S3 Vectors y Bedrock Knowledge Bases no admiten listas en los metadatos. El backend usa `doc_id` para convertir las citas de Bedrock en fuentes y tarjetas de vino.

## Cómo añadir un vino

1. Crea `wines/<id>.md` copiando una ficha parecida. El `id` va en minúsculas con guiones y debe coincidir con el nombre del fichero.
2. Comprueba la coherencia: uvas autorizadas en la D.O., crianza que cumpla su normativa (ver `guides/envejecimiento-crianza-reserva.md` y la guía de la D.O.), y graduación, temperatura y precio plausibles.
3. Si la D.O. es nueva, añádela a `KNOWN_DOS` en `scripts/validate-kb.py` y escribe su guía `guides/do-<nombre>.md`.
4. Valida y genera los metadatos:
   ```bash
   python scripts/validate-kb.py --write-metadata
   ```
5. Haz commit. Al hacer push a `main`, el workflow `kb-sync.yml` sincroniza S3 y lanza la ingesta. En local, también puedes ejecutar `scripts/sync-kb.sh`.

## Fuentes consultadas

Las guías están redactadas con palabras propias a partir de estas fuentes. Los datos que no se han podido verificar se han dejado fuera.

**Normativa general**
- Ley 24/2003, de 10 de julio, de la Viña y del Vino (BOE-A-2003-13864), texto original y consolidado: <https://www.boe.es/buscar/act.php?id=BOE-A-2003-13864>. El artículo 3, sobre las menciones de envejecimiento, fue derogado por la Ley 6/2015.
- Real Decreto 1363/2011 (etiquetado; menciones Noble, Añejo y Viejo): <https://www.boe.es/eli/es/rd/2011/10/07/1363/con>
- Reglamento Delegado (UE) 2019/33, anexo III (contenido de azúcar de los espumosos): <https://eur-lex.europa.eu/eli/reg_del/2019/33>

**Consejos Reguladores y pliegos de condiciones**
- D.O.Ca. Rioja, clasificación y crianzas: <https://riojawine.com/en/the-designation/classification/>
- D.O. Ribera del Duero, pliego de condiciones y dossier del Consejo: <https://www.riberadelduero.es/>; <https://webgate.ec.europa.eu/eambrosia-api/api/v1/attachments/34149>
- D.O. Rías Baixas, documento único y fichas técnicas (AGACAL, Xunta de Galicia): <https://agacal.xunta.gal/>
- D.O. Rueda, pliego de condiciones y nota sobre la reforma de 2019: <https://www.dorueda.com/>
- D.O.Q. Priorat, dossier de prensa del Consejo: <https://www.doqpriorat.org/>
- D.O. Bierzo, Consejo Regulador y pliego (MAPA): <https://www.crdobierzo.es/>
- D.O. Toro, normativa de etiquetado del Consejo y pliego (MAPA): <https://www.dotoro.com/>
- D.O. Jerez-Xérès-Sherry, pliego (Junta de Andalucía) y documentación del Consejo: <https://www.sherry.wine/>
- D.O. Cava, pliego de condiciones (MAPA): <https://www.mapa.gob.es/es/alimentacion/temas/calidad-diferenciada/pliegodecondicionesdopcava_tcm30-564756.pdf>
- D.O. Valdeorras, ficha técnica (AGACAL): <https://agacal.xunta.gal/>
- D.O. Somontano (Gobierno de Aragón): <https://www.aragon.es/-/denominacion-origen-protegida-somontano>
- D.O. Jumilla, pliego de condiciones (MAPA): <https://www.mapa.gob.es/>
- D.O. Navarra, pliego de condiciones: <https://navarrawine.com/>
- D.O. Penedès, pliego (INCAVI): <https://incavi.gencat.cat/>
- D.O. Montilla-Moriles, pliego y documento único (Junta de Andalucía): <https://www.juntadeandalucia.es/>
- D.O. Málaga, documento único (Junta de Andalucía): <https://www.juntadeandalucia.es/>

**Servicio y conservación**
- OCU, "Conservar vino en casa": <https://www.ocu.org/alimentacion/vino/consejos/conservar-vino-en-casa>
- Criterios generales de sumillería para las temperaturas de servicio y el maridaje. Son orientativos y no normativos.
