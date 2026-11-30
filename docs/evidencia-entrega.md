# Evidencia de entrega final

## Último despliegue observado

Consulta de solo lectura realizada el 30 de noviembre de 2026 (hora de Chile continental).

| Dato | Evidencia |
| --- | --- |
| Kubero UCT | Pipeline `grupo-3`, fase `production`, aplicación `backend-2026-grupo-3`. |
| API y OpenAPI | [`GET /health`](https://backend-2026-grupo-3.inf.uct.cl/health) respondió `200` con `{"status":"ok"}`. [`/docs`](https://backend-2026-grupo-3.inf.uct.cl/docs) y [`/openapi.json`](https://backend-2026-grupo-3.inf.uct.cl/openapi.json) respondieron `200`. |
| Commit verificado | [`4147622de226844fd494926c5e9627ce31d88035`](https://github.com/BenjaVarela/backend-2026-grupo-3/commit/4147622de226844fd494926c5e9627ce31d88035), revisión de `main` publicada por CI. |
| Imagen aprobada | GHCR devolvió el mismo digest para la etiqueta del commit y `latest`: `sha256:c436c62e2dcc31103d9f70badc5130399392ac082970dcf0228339d3b7fe93a1`. |
| Trazabilidad y reportes | La [ejecución en `main`](https://github.com/BenjaVarela/backend-2026-grupo-3/actions/runs/46503492858) superó formato, lint, pruebas y cobertura, publicó la imagen y completó la solicitud de despliegue. Los artefactos `reportes-calidad-<SHA>` e `imagen-aprobada-<SHA>` identifican la revisión. |
| Suite de calidad | 14 pruebas unitarias, 15 de integración y 3 E2E aprobadas en Linux con PostgreSQL y Mailpit. Cobertura de líneas y ramas de 90,58 %, con un mínimo de 85 %. |
| Bloqueo de una imagen no aprobada | En el [fallo controlado](https://github.com/BenjaVarela/backend-2026-grupo-3/actions/runs/46334645318), la cobertura de 90,58 % quedó por debajo del umbral de prueba del 100 % y se omitió la construcción. El umbral habitual es 85 %. |

El panel de Kubero mostraba el pod web `backend-2026-grupo-3-kuberoapp-web-55777ffbd4-vmlzm` configurado con `ghcr.io/benjavarela/grupo-3:latest` y el pod `backend-2026-grupo-3-postgres-0` activo. A las 17:13:41, Kubero registró la descarga de `latest` y la creación del contenedor. El digest de la tabla proviene de GHCR. El panel consultado no expone el digest del contenedor en ejecución.

### Extracto de los registros de Kubero

Solo se incluyen líneas de arranque, sin direcciones de clientes ni credenciales.

```text
30/11/2026 17:13:52 INFO: Started server process [1]
30/11/2026 17:13:52 INFO: Waiting for application startup.
30/11/2026 17:13:52 INFO: Application startup complete.
```

### Migraciones y persistencia

- La última migración versionada es `71fd6e842b19`. La suite de integración aplica migraciones reales en una base aislada de PostgreSQL y comprueba persistencia, relaciones y rollback. La revisión de la base institucional se debe constatar con `python -m alembic current` usando su configuración autorizada.
- La consulta de solo lectura observó el pod de PostgreSQL activo tras el arranque de la API. La comprobación pendiente en Kubero consiste en consultar el mismo registro de prueba antes y después de recrear únicamente la API, conservando su ID y contenido. La evidencia se registra sin tokens ni contraseñas.
- El procedimiento de promoción y regreso a una imagen compatible está en la [guía de calidad y CI](calidad-ci.md#evidencia-de-operación-y-reversión). La [guía de persistencia](guia-pruebas-docker-auth.md#ejecutar-las-pruebas) incluye el procedimiento equivalente en un entorno local de prueba.

## Comprobación local de los ajustes de entrega

La suite local de los ajustes pasó 34 pruebas con PostgreSQL y Mailpit (14 unitarias, 17 de integración y 3 E2E), con 90,88 % de cobertura. En una copia limpia, Docker Compose aplicó la revisión `71fd6e842b19`. Los seeders cargaron dos categorías, dos clientes, tres productos y dos pedidos, con dos productos asociados a una misma categoría. La segunda carga no duplicó datos. Tras recrear solo la API, PostgreSQL conservó esos conteos y `/health` respondió `200`.

## Fijar la versión `v1.0`

Integra primero el PR con esta documentación. Tras una ejecución verde de `main`, comprueba que su SHA coincide con el registrado en `image-ref.txt`, y confirma `/health` y `/docs` en Kubero. La evidencia anterior corresponde a la revisión observada antes de integrar esta documentación. Conserva también el enlace a la ejecución del commit definitivo.

Desde la raíz del repositorio, una vez verificada la revisión definitiva:

```bash
git fetch origin main --tags
git rev-parse origin/main
git tag -a v1.0 origin/main -m "Entrega final v1.0"
git push origin refs/tags/v1.0
```

Compara el SHA que imprime el segundo comando con el de la ejecución verde antes de crear la etiqueta. El PDF de apoyo consta de 15 diapositivas y se distribuye por separado.
