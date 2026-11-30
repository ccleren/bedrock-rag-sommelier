# Decisiones de arquitectura (ADR)

Registros cortos de las decisiones del proyecto: contexto, decisión y consecuencias.

---

## ADR-01 · Región `eu-west-1` (Irlanda)

- **Contexto**: hacen falta Bedrock Knowledge Bases, S3 Vectors, Titan Text Embeddings V2 y Nova Lite en la misma región, y conviene que los datos se queden en la UE.
- **Decisión**: `eu-west-1`, como variable de Terraform.
- **Consecuencias**: tiene todos los servicios necesarios, y el *inference profile* EU de Nova Lite admite eu-west-1 como región de origen. Cambiar de región solo exige cambiar la variable y comprobar la disponibilidad de los servicios.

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

## ADR-04 · Nova Lite mediante el *inference profile* EU

- **Contexto**: el original usaba Claude 3 Sonnet, un modelo caro y antiguo. Para un sumiller de catálogo basta un modelo pequeño y rápido que siga bien las instrucciones.
- **Decisión**: Amazon Nova Lite a través de `eu.amazon.nova-lite-v1:0`, configurable por variable. Nova 2 Lite (`eu.amazon.nova-2-lite-v1:0`) es una alternativa directa.
- **Consecuencias**:
  - coste muy bajo por pregunta;
  - el perfil reparte las peticiones entre varias regiones europeas, así que IAM debe permitir el modelo en todas ellas. Se usa un comodín de región, limitado con la condición `bedrock:InferenceProfileArn`;
  - el prompt es propio, en español, y pide respuestas breves, tipo chat.

## ADR-05 · Chunking fijo de 400 tokens con 15 % de solapamiento

- **Contexto**: los documentos son cortos (fichas de una pantalla y guías de pocas secciones).
- **Decisión**: `FIXED_SIZE`, 400 tokens y 15 % de solapamiento.
- **Consecuencias**: una ficha cabe en uno o dos fragmentos y conserva juntos el nombre, el precio y la nota de cata. El chunking semántico o jerárquico no compensa su coste extra con este volumen.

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
