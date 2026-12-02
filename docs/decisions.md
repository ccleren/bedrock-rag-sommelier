# Decisiones de arquitectura (ADR)

Registros cortos de las decisiones del proyecto: contexto, decisión y consecuencias.

---

## ADR-01 · Región `eu-west-1` (Irlanda)

- **Contexto**: hacen falta Bedrock Knowledge Bases, S3 Vectors, Titan Text Embeddings V2 y Nova 2 Lite en la misma región, y conviene que los datos se queden en la UE.
- **Decisión**: `eu-west-1`, como variable de Terraform.
- **Consecuencias**: tiene todos los servicios necesarios, y el *inference profile* EU de Nova 2 Lite admite eu-west-1 como región de origen. Cambiar de región solo exige cambiar la variable y comprobar la disponibilidad de los servicios.

## ADR-02 · S3 Vectors en lugar de OpenSearch Serverless

- **Contexto**: la Knowledge Base necesita un almacén vectorial. OpenSearch Serverless era la opción por defecto en la consola, pero tiene un coste mínimo por hora (OCU) aunque no se use.
- **Decisión**: **Amazon S3 Vectors**, con un bucket vectorial y un índice creados con Terraform.
- **Consecuencias**:
  - sin costes fijos: unos cientos de vectores cuestan céntimos al mes;
  - la latencia es algo mayor y las capacidades de búsqueda, menores (sin búsqueda híbrida), algo aceptable para un catálogo pequeño;
  - el índice debe declarar `AMAZON_BEDROCK_TEXT` y `AMAZON_BEDROCK_METADATA` como no filtrables, o la ingesta falla.

## ADR-03 · Titan Text Embeddings V2 (1024 dimensiones)

- **Contexto**: el ejercicio original usaba Titan G1, la generación anterior.
- **Decisión**: `amazon.titan-embed-text-v2:0` con 1024 dimensiones, `FLOAT32` y distancia euclídea (la recomendación de AWS para Knowledge Bases con S3 Vectors).
- **Consecuencias**: es multilingüe (el contenido está en español), más barato y con mejor recuperación que G1. Si en algún momento se cambian las dimensiones, hay que recrear el índice.

## ADR-04 · Nova 2 Lite mediante el *inference profile* EU

- **Contexto**: el original usaba Claude 3 Sonnet, un modelo caro y antiguo. Para un sumiller de catálogo basta un modelo pequeño y rápido que siga bien las instrucciones.
- **Decisión**: Amazon Nova 2 Lite a través de `eu.amazon.nova-2-lite-v1:0`, configurable por variable. Se empezó con Nova Lite (`eu.amazon.nova-lite-v1:0`), pero en las pruebas reales a veces nombraba los vinos por la uva («Albariño») y mezclaba precios. Con los mismos documentos, Nova 2 Lite usaba siempre el nombre exacto y el precio de la ficha.
- **Consecuencias**:
  - coste muy bajo por pregunta;
  - el perfil reparte las peticiones entre varias regiones europeas, así que IAM debe permitir el modelo en todas ellas. Se usa un comodín de región, limitado con la condición `bedrock:InferenceProfileArn`;
  - el prompt es propio, en español, y pide respuestas breves, tipo chat (como mucho unas 80 palabras y tres vinos).

## ADR-05 · Un documento por fragmento, indexado con un resumen

- **Contexto**: los documentos son cortos (fichas de una pantalla y guías de pocas secciones). En la primera versión (fragmentos fijos de 400 tokens, con el Markdown tal cual) la búsqueda funcionaba mal: el *front matter* YAML (colores, listas, fechas) ensuciaba los embeddings, y el nombre y el precio de un vino podían quedar en un fragmento distinto del de su maridaje.
- **Decisión**:
  - *chunking* `NONE`: cada documento es un único vector;
  - `sync-kb.sh` sube a S3 una versión preparada por `validate-kb.py --build-dir`, sin el YAML y con un resumen en lenguaje natural delante («Piedramar 2025 es un vino blanco… Precio: 14,50 €… Marida con: marisco, pescado, arroces…»). El Markdown de `knowledge-base/` sigue siendo la única fuente.
- **Consecuencias**: con la pregunta «¿qué vino para una paella de marisco?», los vinos más cercanos pasan a ser los blancos y espumosos adecuados, en lugar de un moscatel o un tinto reserva. Cambiar la estrategia de *chunking* recrea la fuente de datos y obliga a volver a ingerir.

## ADR-06 · La aplicación se ejecuta en local con docker compose

- **Contexto**: el objetivo del proyecto es la parte de RAG sobre AWS. Desplegar el frontend y la API (ECS, App Runner, ALB…) añadiría costes fijos y complejidad sin aportar a ese objetivo.
- **Decisión**: la app corre en local con `docker compose`. En AWS solo vive la parte de IA. Las imágenes se publican igualmente en GHCR.
- **Consecuencias**:
  - coste cero de cómputo y nada que mantener encendido;
  - el backend usa credenciales temporales del perfil `envero-app`, que asume un rol de mínimo privilegio;
  - desplegar la app en AWS queda como mejora futura.

## ADR-07 · `terraform apply` manual, no en CI

- **Contexto**: es un entorno de demostración que se crea y se destruye a voluntad, con una sola persona al mando.
- **Decisión**: el `apply` se hace en local con `scripts/setup.sh`. En CI solo hay `plan`, comentado en cada PR, con un rol OIDC de solo lectura.
- **Consecuencias**:
  - ningún workflow tiene permisos de escritura sobre la infraestructura;
  - los cambios se revisan en la PR y se aplican de forma consciente;
  - si el entorno no existe, los workflows que dependen de AWS se omiten en lugar de fallar.

## ADR-08 · Bloqueo del estado nativo de S3, sin DynamoDB

- **Contexto**: la convención del portfolio usaba DynamoDB para bloquear el estado, pero desde Terraform 1.11 el parámetro `dynamodb_table` está obsoleto.
- **Decisión**: el bucket de estado usa `use_lockfile = true` (un fichero `.tflock` en S3), y se exige Terraform ≥ 1.10.
- **Consecuencias**: hay un recurso menos que crear y destruir y no aparecen avisos de obsolescencia. El rol de `plan` solo necesita permisos sobre el objeto de estado y su `.tflock`.

## ADR-09 · Contexto real, productos ficticios

- **Contexto**: un sumiller creíble necesita datos reales (denominaciones, uvas, crianzas, servicio), pero usar bodegas, marcas o notas de cata reales plantea problemas de derechos y de veracidad.
- **Decisión**:
  - **Real y verificable**: las guías de denominaciones, uvas, elaboración, envejecimiento, jerez, espumosos, servicio, conservación, maridaje y cata. Se redactaron con palabras propias a partir de fuentes oficiales, y son deliberadamente básicas.
  - **Ficticio pero verosímil**: las 24 bodegas y vinos (con nombres comprobados frente a marcas conocidas), sus precios y las políticas de la tienda.
- **Consecuencias**:
  - el sumiller puede responder con rigor a preguntas de cultura del vino y recomendar solo productos que existen en el catálogo;
  - si alguien pregunta por una marca real, la respuesta correcta es «no lo tenemos» y una alternativa parecida;
  - la tienda indica en el pie y en las preguntas frecuentes que es una demostración.

## ADR-10 · Frontend sin framework y sin `innerHTML`

- **Contexto**: el original tenía XSS (insertaba con `innerHTML` los mensajes del usuario y las respuestas del modelo) y una CSP casi vacía.
- **Decisión**:
  - HTML, CSS y JS nativos con módulos ES, sin paso de *build*;
  - todo el contenido dinámico se crea con nodos DOM y `textContent`, y el Markdown con un renderizador mínimo propio;
  - las botellas son SVG generados con `createElementNS`;
  - fuentes autoalojadas y CSP `'self'` estricta.
- **Consecuencias**: no hay dependencias que actualizar en el navegador, y un mensaje como `<img src=x onerror=alert(1)>` se muestra como texto. A cambio, la interfaz se escribe más a mano.

## ADR-11 · Dos búsquedas (`Retrieve`) y generación con `Converse`

- **Contexto**: la primera versión usaba `RetrieveAndGenerate`, que hace una sola búsqueda. Para «¿qué vino para una paella?», las siete guías de maridaje se parecen más a la pregunta que cualquier ficha y ocupaban todos los resultados (también con 10 o 20). Sin fichas en el prompt, el modelo recomendaba uvas («Albariño 12,50 €») con precios inventados. Pasaba igual con Nova Lite, Nova 2 Lite y Nova Pro.
- **Decisión**: el backend hace dos llamadas a `Retrieve` sobre la misma Knowledge Base, una filtrada por metadatos a `doc_type = wine` y otra sin filtro (5 resultados cada una), las junta sin duplicados y genera la respuesta con `Converse`. Si la pregunta llega desde una ficha, ese vino se añade siempre. El precio de cada vino se inserta desde el catálogo. El modelo termina con una línea `FUENTES: …` que el backend retira del texto y cruza con los documentos que le dio; los vinos que nombra se comprueban contra el catálogo.
- **Consecuencias**:
  - siempre llegan vinos reales al prompt, así que recomienda solo lo que hay en la web, con su nombre y su precio exactos;
  - el rol `app-runtime` ya no necesita `bedrock:RetrieveAndGenerate` (que solo admite `Resource: "*"`): basta `Retrieve` sobre la KB e `InvokeModel` sobre el perfil;
  - las fuentes dependen de que el modelo cite bien; si no lo hace, siguen saliendo como tarjeta los vinos que nombra.
