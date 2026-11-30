# Retroalimentación y continuidad de las Entregas I y II

La sección 5.2 de la rúbrica pide registrar las observaciones y vincular cada corrección a una comprobación. Las observaciones de la tabla fueron comunicadas por el equipo. Las copias de las devoluciones originales de las Entregas I y II siguen pendientes de recuperación.

## Registro de observaciones docentes

| ID y observación | Cambio y evidencia | Comprobación y estado |
| --- | --- | --- |
| R-01. Incorporar Docker | Se agregaron el [Dockerfile](../Dockerfile), el [Compose](../docker-compose.yml) y la [configuración de ejemplo](../.env.example). [PR #23](https://github.com/BenjaVarela/backend-2026-grupo-3/pull/23). | La API y sus dependencias arrancan desde una copia limpia. Implementada. |
| R-02. Usar PostgreSQL | PostgreSQL reemplazó a SQLite. Compose conserva los datos en un volumen y aplica las [migraciones](../alembic/versions). [Cambio inicial](https://github.com/BenjaVarela/backend-2026-grupo-3/commit/85550f6). | [Pruebas de migraciones, persistencia y concurrencia](pruebas-dominio-datos.md). Implementada. |
| R-03. Paginar clientes | `GET /clientes/` devuelve elementos y metadatos de la página. [Cambio de la API](https://github.com/BenjaVarela/backend-2026-grupo-3/commit/72fab7b). | [Prueba de paginación](../tests/integration/test_negocio.py) y [ejemplo HTTP](../demo.http). Implementada. |

## Comprobaciones de continuidad

| Requisito comprobado | Implementación y evidencia | Estado |
| --- | --- | --- |
| Cuatro entidades de negocio, atributos, relaciones 1:N, tres reglas y seis validaciones | [Entidades, reglas y validaciones](dominio-reglas.md) y pruebas de [reglas de pedidos](../tests/unit/test_pedido_service.py) y [persistencia y relaciones](../tests/integration/test_negocio.py). | Implementado y con pruebas. |
| Al menos 15 operaciones de negocio, CRUD completo y un GET con filtro, orden y paginación | Las rutas de categorías, clientes, productos y pedidos suman 21 operaciones de negocio. Categorías permite crear, listar, consultar, actualizar y eliminar. `GET /productos/` combina los tres controles. [Pruebas de negocio](../tests/integration/test_negocio.py) y [recorrido HTTP](../demo.http). | Implementado y con pruebas. |
| Persistencia y cambios de esquema | PostgreSQL con Alembic y seeders. Las pruebas cubren relaciones y unicidad, pedidos persistidos, concurrencia y rollback. [Verificaciones de dominio y datos](pruebas-dominio-datos.md) y [pruebas de integración](../tests/integration/test_negocio.py). | Implementado y con pruebas. |
| Listados de la acción P5.6 | `GET /productos/` y `GET /pedidos/` combinan filtro, orden y paginación. `GET /clientes/` devuelve una página. [Contrato](../README.md#5-contrato-openapi-y-flujos-de-autenticación) y [pruebas de negocio](../tests/integration/test_negocio.py). | Implementado y con pruebas. |

Las evidencias ya integradas corresponden al [PR #32 de API de negocio](https://github.com/BenjaVarela/backend-2026-grupo-3/pull/32), al [PR #33 de calidad y CI](https://github.com/BenjaVarela/backend-2026-grupo-3/pull/33) y al [CI de main del commit fb99fec](https://github.com/BenjaVarela/backend-2026-grupo-3/actions/runs/46331590740). La [guía de calidad](calidad-ci.md) explica cómo localizar el reporte del commit que se etiquete para evaluación.
