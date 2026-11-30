# Backend 2026 - Grupo 3

API REST para gestionar el catálogo, el inventario, los clientes y los pedidos de una cafetería universitaria.

## Integrantes y Responsabilidades

| Integrante | Rol Principal | Responsabilidades |
| :--- | :--- | :--- |
| **Benjamín Varela** *(Líder)* | Coordinación y seguimiento + Documentación e integración | Organización del backlog, seguimiento de hitos, integración de entregables, Swagger/OpenAPI, README y configuración de migraciones Alembic. |
| **Benjamín Riquelme.** | Dominio y datos | Modelado de las 4 entidades ORM, relaciones 1:N, esquemas Pydantic/DTOs, reglas de validación y seeders de carga inicial. |
| **Diego Manquicoy** | API y lógica de negocio | Implementación de la arquitectura por capas, endpoints REST, servicios transaccionales, control ACID y manejo uniforme de errores HTTP. |
| **Mauricio Valdés** | Calidad y pruebas | Verificación funcional de endpoints, colección de pruebas en Swagger, validación de persistencia y consultas con filtro, orden y paginación. |

## 1. Problemática y Alcance

### P1. Situación Concreta
Los administradores y operadores comerciales registran productos, clientes y transacciones de pedidos en planillas desconectadas o sistemas descentralizados, lo que genera inconsistencias en el stock disponible, falta de trazabilidad en las compras y tiempos elevados de auditoría operativa.

### P2. Actores
* **Cliente / Comprador:** Persona cuyos datos y pedidos registra el personal de la cafetería.
* **Administrador / Operador:** Cuenta autorizada para gestionar el catálogo, el inventario, los clientes y los pedidos.
* **Usuario autenticado:** Cuenta con acceso de lectura al catálogo y a la gestión de su propia sesión.

### P3. Consecuencias
* Venta de productos sin stock físico real debido al desfase en la actualización manual de inventarios.
* Incapacidad para auditar de forma rápida y automatizada el historial transaccional de los clientes.

### P4. Información Administrada
El sistema administra de forma persistente cuatro entidades principales: **Clientes**, **Categorías**, **Productos** y **Pedidos** (con su respectiva relación de detalle/asociación).

### P5. Acciones de la API (Requisitos funcionales)
1. El sistema debe permitir registrar y listar clientes con validación de datos estrictos.
2. El sistema debe permitir gestionar categorías de productos mediante un CRUD completo.
3. El sistema debe permitir administrar el inventario de productos vinculados a categorías.
4. El sistema debe permitir registrar pedidos asociados a clientes específicos.
5. El sistema debe permitir verificar la disponibilidad de stock antes de confirmar cualquier pedido.
6. El sistema debe permitir filtrar, ordenar y paginar productos y pedidos, y paginar clientes.
7. El sistema debe permitir actualizar de manera segura los registros existentes.
8. El sistema debe permitir eliminar registros con respuestas estructuradas en JSON.

### P6. Exclusiones de Alcance
* No incluye pasarela de pagos real ni procesamiento de tarjetas de crédito transaccionales externas.
* No incluye interfaz gráfica de usuario (Frontend web o móvil), limitándose al contrato OpenAPI y pruebas de integración.
* No incluye boletas electrónicas ni un sistema de facturación tributaria.

### P7. Criterios de Aceptación
* Una categoría válida se crea con `201`, se consulta con `200` y un nombre duplicado devuelve `409`.
* Las referencias inexistentes devuelven `404` y los datos fuera del esquema devuelven `422` con la estructura de error documentada.
* Las consultas paginadas devuelven `items`, `total`, `pagina`, `limite` y `total_paginas`. Los totales corresponden a los resultados filtrados.
* Con una unidad en stock, dos pedidos simultáneos producen un solo pedido aceptado y stock final cero.
* Un registro conserva su ID y contenido al recrear solo la API.
* Crear una categoría devuelve `401` sin Bearer, `403` para el rol usuario y `201` para el rol administrador con datos válidos.
* El restablecimiento válido invalida la contraseña y las sesiones anteriores. El segundo uso del JWT se rechaza.

## 2. Tecnologías y Stack Tecnológico

* **Lenguaje:** Python 3.14.10 en la imagen de la API.
* **Framework Web:** FastAPI (con Uvicorn como servidor ASGI)
* **Validación de Datos:** Pydantic (DTOs estrictos)
* **ORM y Base de Datos:** SQLAlchemy y PostgreSQL 15.20.
* **Migraciones de Esquema:** Alembic
* **Pruebas de Contrato:** OpenAPI (Swagger UI)

## 3. Arquitectura por capas

| Responsabilidad | Archivos |
| --- | --- |
| Ensamblaje y configuración | `app/main.py` registra rutas, CORS, errores y salud. `app/config.py` lee el entorno. |
| Presentación | `app/routers/`, `app/schemas/`, `app/dependencies.py` y `app/http_security.py` validan las entradas, resuelven permisos y manejan Bearer, cookies y CSRF. |
| Aplicación | `app/services/` coordina casos de uso. `auth_service.py` administra cuentas, rotación y restablecimiento. `recuperacion.py` coordina el envío del correo tras guardar el permiso. |
| Dominio | `app/domain/auth.py` define roles, políticas y errores. Los modelos ORM de negocio siguen en `app/domain/models.py`. Una cuenta `Usuario` y un perfil comercial `Cliente` son registros independientes. |
| Infraestructura | `app/database.py`, `app/repositories/`, `app/infrastructure/` y `alembic/` se ocupan de persistencia, Argon2id, firma y verificación JWT, SMTP y migraciones. |

En `POST /auth/restablecer`, el router valida el DTO y delega al servicio. El servicio valida el JWT de recuperación, obtiene el usuario a partir de `sub` y bloquea su fila en PostgreSQL. Tras comprobar el `jti`, guarda el nuevo hash, consume el permiso, aumenta la versión de acceso y revoca los refresh en una misma transacción. La siguiente petición Bearer comprueba esa versión contra la guardada en la cuenta.

Los diagramas describen las relaciones de negocio y las cuentas de acceso. [Diagrama de clases](docs/diagrama-clases.md) · [Diagrama de datos](docs/diagrama-datos.md) · [Reglas y validaciones](docs/dominio-reglas.md)

## 4. Inicio con Docker Compose

Se requiere Docker Desktop o Docker Engine con Compose V2. Desde la raíz del repositorio, copia `.env.example` a `.env` (`Copy-Item .env.example .env` en PowerShell o `cp .env.example .env` en Bash). Completa `POSTGRES_PASSWORD` y `JWT_SECRET` con valores distintos. Puedes generar cada valor por separado con `python -c "import secrets; print(secrets.token_urlsafe(48))"` o `openssl rand -hex 32`.

```bash
docker compose up -d --build --wait
docker compose ps -a
```

| Servicio | Acceso local |
| --- | --- |
| API y Swagger | `http://127.0.0.1:8000/docs` |
| Comprobación de disponibilidad | `http://127.0.0.1:8000/health` |
| Adminer | `http://127.0.0.1:8080`. En el formulario selecciona PostgreSQL, servidor `db` y los valores de `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`. |
| Capturador Mailpit | `http://127.0.0.1:8025`. Recibe el correo SMTP desde la red de Compose. |

Los puertos publicados se pueden cambiar en `.env` mediante `API_PORT`, `ADMINER_PORT` y `MAILPIT_PORT`. PostgreSQL escucha en la red interna de Compose. El volumen `postgres_data` conserva los datos al recrear la API, ejecutar `stop` o ejecutar `down`. Si ya existe un volumen, utiliza su usuario, contraseña y base de datos. PostgreSQL aplica esas variables de inicialización solo al crear un volumen vacío.

| Operación | Comando |
| --- | --- |
| Construir la imagen | `docker compose build migrate` |
| Iniciar o actualizar | `docker compose up -d --build --wait` |
| Aplicar migraciones manualmente | `docker compose run --rm migrate` |
| Consultar la revisión de la base | `docker compose exec web python -m alembic current` |
| Cargar datos de demostración en una base de negocio vacía | `docker compose exec web python seeders.py` |
| Crear una cuenta administrativa | `docker compose exec web python -m app.crear_admin admin@example.com` |
| Consultar logs | `docker compose logs -f web migrate db mailpit` |
| Detener o retirar los contenedores | `docker compose stop` o `docker compose down` |

El servicio `migrate` ejecuta Alembic después del chequeo de PostgreSQL y la API arranca cuando la migración termina correctamente. El comando administrativo solicita la contraseña sin mostrarla y requiere un correo nuevo. Usa correos de demostración válidos. Mantén Adminer y Mailpit en la interfaz local.

Al ejecutar la API fuera de Compose, configura `DATABASE_URL` o las variables `POSTGRES_*`. Con HTTPS deja `COOKIE_SECURE=true` y configura `APP_ORIGINS` con orígenes exactos, separados por comas. Para un servidor de correo real, configura `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` y, según el proveedor, `SMTP_USERNAME`, `SMTP_PASSWORD` y `SMTP_TLS=starttls` o `ssl`.

## 5. Contrato OpenAPI y flujos de autenticación

| Operación | Autorización |
| --- | --- |
| Lectura de categorías y productos | Access Bearer de `usuario` o `admin` |
| Crear, actualizar o eliminar categorías y productos | Access Bearer de `admin` |
| Consultar o gestionar clientes y pedidos | Access Bearer de `admin` |

| Recurso | Colección | Rutas individuales |
| --- | --- | --- |
| Categorías | `GET`, `POST /categorias/` | `GET`, `PUT`, `DELETE /categorias/{categoria_id}` |
| Clientes | `GET`, `POST /clientes/` | `GET`, `PUT`, `DELETE /clientes/{cliente_id}` y `GET /clientes/{cliente_id}/pedidos` |
| Productos | `GET`, `POST /productos/` | `GET`, `PUT`, `DELETE /productos/{producto_id}` |
| Pedidos | `GET`, `POST /pedidos/` | `GET`, `DELETE /pedidos/{pedido_id}` y `PATCH /pedidos/{pedido_id}/estado` |

Swagger documenta el Bearer, los esquemas y los errores de las operaciones protegidas. Clientes y productos devuelven una página con `items`, `total`, `pagina`, `limite` y `total_paginas`. La página predeterminada es 1, con límite 20. Productos admite filtro por `categoria` y orden por `id`, `nombre`, `precio` o `stock`.

`GET /pedidos/` acepta `estado`. Al indicar `pagina`, `limite`, `ordenar_por` o `direccion`, devuelve la misma estructura paginada. Ofrece orden por `id`, `cantidad` o `monto_total` y calcula el total después de filtrar. Ejemplo: `GET /pedidos/?estado=pendiente&ordenar_por=monto_total&direccion=desc&pagina=1&limite=10`. La consulta sin parámetros de paginación u orden devuelve una lista.

| Ruta | Entrada y resultado |
| --- | --- |
| `POST /auth/registro` | JSON con `email` y `password`. Crea una cuenta `usuario` y responde 201. Un correo duplicado devuelve 409. |
| `POST /auth/login` | JSON con `email` y `password`. Devuelve el access y establece la cookie refresh. Tras cinco intentos fallidos consecutivos se bloquea temporalmente el login durante 15 minutos. |
| `GET /auth/me` | Devuelve el usuario y su rol para un Bearer válido. |
| `POST /auth/refresh` | Envía la cookie y `X-CSRF-Protection: 1`. Entrega otro access y rota la cookie. |
| `POST /auth/logout` | Envía la cookie y `X-CSRF-Protection: 1`. Revoca la familia de refresh, borra la cookie y responde 204. |
| `POST /auth/recuperacion` | JSON con `email`. Responde 202 con el mismo mensaje para cualquier correo válido. Se permite un envío por minuto por cuenta. |
| `POST /auth/restablecer` | JSON con `token` y `nueva_password`. Cambia la contraseña y responde 204. |

El access JWT dura 15 minutos. El refresh es opaco y se guarda como hash. La familia dura como máximo siete días desde el login y se revoca si se reutiliza un refresh rotado. Tras el logout, un access emitido conserva su ventana de validez. La cookie es HttpOnly, queda limitada a `/auth` y usa `SameSite=Lax` para el flujo de navegador del mismo sitio. Refresh y logout requieren una cabecera personalizada y verifican el origen cuando el navegador lo envía. En HTTPS se añade `Secure`.

Para demostrar la recuperación, registra una cuenta de prueba, inicia sesión y solicita la recuperación. Abre Mailpit y copia el JWT del correo a `POST /auth/restablecer`. El JWT de recuperación expira en diez minutos y cada cuenta tiene un único permiso vigente. Al cambiar la contraseña se invalidan ese permiso, las solicitudes anteriores y todos los access y refresh previos. Registro y restablecimiento usan la misma política de 12 a 128 caracteres y almacenan un hash Argon2id.

## 6. Pruebas Iniciales y Evidencias

1. **Creación exitosa** de recursos con códigos 201.
2. **Validación fallida** (Retorno de error 422 por tipos o longitudes incorrectas).
3. **Recurso no encontrado** (Retorno de error 404 estructurado).
4. **Regla de negocio** (Validación de stock insuficiente con error controlado).
5. **Consulta avanzada** mediante filtros, ordenamiento (`asc`/`desc`) y paginación con metadatos exactos (`items`, `total`, `pagina`, `limite`, `total_paginas`).
6. **Persistencia** comprobada tras reiniciar el servicio de Uvicorn.

### Casos para la colección de demostración

Usa una base de prueba con los datos de demostración. Consulta los IDs de cliente, categoría y producto antes de preparar las solicitudes. Usa Bearer de administrador para las escrituras y para consultar clientes y pedidos.

| Caso | Solicitud | Resultado esperado |
| --- | --- | --- |
| Listar clientes | `GET /clientes/?pagina=1&limite=1` | `200` con un cliente en `items` si hay datos. El `total` cuenta todos los clientes y `total_paginas` coincide con `total` para un límite de 1. |
| Filtrar, ordenar y paginar productos | `GET /productos/?categoria=ID&ordenar_por=precio&direccion=asc&pagina=1&limite=1` | `200`, con el producto más barato de la categoría en `items` si hay datos. `total` y `total_paginas` cuentan solo los productos de esa categoría para un límite de 1. Un listado sin filtro admite productos con `categoria_id: null`. |
| Orden inválido | `GET /productos/?ordenar_por=color` | `422` con `error.code` igual a `UNPROCESSABLE_ENTITY`. |
| Categoría duplicada | Envía dos veces el mismo `{"nombre":"Bebidas de prueba"}` a `POST /categorias/`. Usa un nombre que aún no exista. | Primero `201` y luego `409` con `error.code` igual a `CONFLICT`, `error.message` y `error.details` vacío. Se guarda una sola categoría con ese nombre. |
| Pedido válido | `POST /pedidos/` con `cliente_id`, `producto_id` y `cantidad: 2`. Elige un producto con al menos 2 unidades. | `201`, estado `pendiente` y total igual a dos veces el precio. Se guarda un pedido y el stock baja en 2. |
| Pedido rechazado | Repite la solicitud con un cliente o producto inexistente, con `cantidad: 0` o con una cantidad válida mayor que el stock. | `404`, `422` o `409`, respectivamente. El stock y el número de pedidos se mantienen. |
| Ordenar y paginar pedidos | `GET /pedidos/?estado=pendiente&ordenar_por=monto_total&direccion=desc&pagina=1&limite=1` | `200` con el pedido pendiente de mayor monto y un total calculado solo sobre los pendientes. |

Para comprobar concurrencia y rollback en PostgreSQL, ejecuta `docker compose exec web python -m app.probar_pedidos` en la base de prueba. Debe terminar con un `201` y un `409`, stock 0 y un pedido en el caso simultáneo. En el fallo forzado debe conservar stock 5 y tener cero pedidos para ese producto. El script crea dos productos de prueba por ejecución.

Para verificar permisos, cookies y el restablecimiento completo, sigue la [guía de pruebas de Docker y autenticación](docs/guia-pruebas-docker-auth.md). Oculta los valores de los tokens y cookies al compartir evidencias.

## 7. Calidad y entrega

Con Python 3.14.10 en un entorno virtual, instala las dependencias y ejecuta los controles desde la raíz. Levanta PostgreSQL y Mailpit de prueba antes de integración y E2E.

~~~bash
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
python -m pytest tests/unit -v
docker compose -p cafeteria-qa -f compose.test.yml up -d --wait
python -m pytest tests/integration -v
python -m pytest tests/e2e -v
python -m pytest tests -v --junitxml=reports/junit.xml --cov --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-report=html:reports/html
python tests/reporte_resultados.py reports/junit.xml
docker compose -p cafeteria-qa -f compose.test.yml down
~~~

Consulta la [guía de calidad, promoción y reversión](docs/calidad-ci.md) y la [matriz de retroalimentación y continuidad](docs/retroalimentacion.md) para localizar las evidencias. Ejecuta [demo.http](demo.http) contra una instancia local de demostración.

## 8. Entrega final y defensa

La API institucional está disponible por HTTPS. La [evidencia de entrega](docs/evidencia-entrega.md) vincula la aplicación de Kubero con el commit, la imagen, los reportes de calidad y los registros de arranque. También explica cómo fijar el tag `v1.0` en el commit que se entregue.

- [API en Kubero UCT](https://backend-2026-grupo-3.inf.uct.cl/health)
- [Swagger institucional](https://backend-2026-grupo-3.inf.uct.cl/docs)
