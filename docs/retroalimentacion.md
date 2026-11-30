# Retroalimentación y continuidad de las Entregas I y II

La sección 5.2 de la rúbrica pide registrar las observaciones reales y vincular cada corrección a una comprobación. Por ahora no contamos con copias de las devoluciones originales del equipo docente de las Entregas I y II. La matriz registra las comprobaciones hechas con la rúbrica final, el contrato de la API y las pruebas del repositorio.

## Registro de observaciones docentes

| Entrega | Fuente pendiente | Estado |
| --- | --- | --- |
| I | Devolución original del equipo docente | Sin copia disponible. |
| II | Devolución original del equipo docente | Sin copia disponible. |

Al disponer de las devoluciones, registra una fila por observación con su identificador y origen, la acción aplicada, el archivo y PR o commit correspondientes, la prueba que lo demuestra y su estado.

## Comprobaciones de continuidad

| Requisito comprobado | Implementación y evidencia | Estado |
| --- | --- | --- |
| Cuatro entidades de negocio, atributos, relaciones 1:N, tres reglas y seis validaciones | [Entidades, reglas y validaciones](dominio-reglas.md) y pruebas de [reglas de pedidos](../tests/unit/test_pedido_service.py) y [persistencia y relaciones](../tests/integration/test_negocio.py). | Implementado y con pruebas. |
| Al menos 15 operaciones de negocio, CRUD completo y un GET con filtro, orden y paginación | Las rutas de categorías, clientes, productos y pedidos suman 21 operaciones de negocio. Categorías permite crear, listar, consultar, actualizar y eliminar. `GET /productos/` combina los tres controles. [Pruebas de negocio](../tests/integration/test_negocio.py) y [recorrido HTTP](../demo.http). | Implementado y con pruebas. |
| Persistencia y cambios de esquema | PostgreSQL con Alembic y seeders. Las pruebas cubren relaciones y unicidad, pedidos persistidos, concurrencia y rollback. [Verificaciones de dominio y datos](pruebas-dominio-datos.md) y [pruebas de integración](../tests/integration/test_negocio.py). | Implementado y con pruebas. |
| Listados de la acción P5.6 | `GET /productos/` combina filtro, orden y paginación. `GET /clientes/` devuelve una página y `GET /pedidos/` filtra por estado. [README](../README.md#p5-acciones-de-la-api-requisitos-funcionales) y [pruebas de negocio](../tests/integration/test_negocio.py). | Comportamiento actual comprobado. Queda por confirmar si el alcance anterior exigía ordenar y paginar también los pedidos. |

Las evidencias ya integradas corresponden al [PR #32 de API de negocio](https://github.com/BenjaVarela/backend-2026-grupo-3/pull/32), al [PR #33 de calidad y CI](https://github.com/BenjaVarela/backend-2026-grupo-3/pull/33) y al [CI de main del commit fb99fec](https://github.com/BenjaVarela/backend-2026-grupo-3/actions/runs/46331590740). La [guía de calidad](calidad-ci.md) explica cómo localizar el reporte del commit que se etiquete para evaluación.
