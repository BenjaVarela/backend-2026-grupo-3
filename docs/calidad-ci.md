# Calidad y entrega

La suite se ejecuta con Python 3.14.10. Usa PostgreSQL 15.20 para integración y E2E, y Mailpit para comprobar el correo de recuperación.

## Reproducir las pruebas

Con el entorno virtual activo, instala las dependencias de desarrollo y comprueba formato y lint desde la raíz del repositorio.

~~~bash
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
python -m pytest tests/unit -v
~~~

Las unitarias no abren conexiones. Antes de ejecutar integración o E2E, inicia los servicios de prueba.

~~~bash
docker compose -p cafeteria-qa -f compose.test.yml up -d --wait postgres-test
python -m pytest tests/integration -v

docker compose -p cafeteria-qa -f compose.test.yml up -d --wait
python -m pytest tests/e2e -v
~~~

La suite crea una base con nombre aleatorio en la instancia local de pruebas, aplica todas las migraciones con Alembic y elimina esa base al finalizar. Cada prueba de integración empieza con las tablas de negocio y autenticación vacías y usa sus propios datos. Los casos E2E levantan Uvicorn en un proceso con puerto local libre, usan un cliente HTTP externo y buscan el mensaje en Mailpit por el destinatario único de cada prueba.

El Compose de pruebas usa los puertos locales 55432 para PostgreSQL, 11025 para SMTP y 18025 para la API de Mailpit. Si ya tienes servicios de prueba en otros puertos, configura `TEST_POSTGRES_URL`, `TEST_SMTP_PORT` y `TEST_MAILPIT_PORT` según corresponda. La URL de PostgreSQL debe apuntar a la base de mantenimiento `postgres` de una instancia local desechable. El usuario necesita permiso para crear bases.

Ejecuta la misma comprobación de pruebas y cobertura que CI. Se miden líneas y ramas del código propio en `app/`, `alembic/` y `seeders.py`, incluido el código de la API que ejecuta el proceso E2E. La comprobación falla por debajo del 85 %.

~~~bash
python -m pytest tests -v --junitxml=reports/junit.xml --cov --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-report=html:reports/html
python tests/reporte_resultados.py reports/junit.xml
docker compose -p cafeteria-qa -f compose.test.yml down
~~~

| Nivel | Qué verifica |
| --- | --- |
| Unitarias | Cálculo y confirmación del pedido, falta de stock o referencias, rollback ante conflicto, política de contraseñas, Argon2id y rechazo de JWT alterados, vencidos o de otro propósito. |
| Integración | Migraciones y relaciones, unicidad, CRUD y consultas paginadas, persistencia, concurrencia y rollback de pedidos, bloqueo de login, rotación y revocación de refresh y consumo persistente de la recuperación. Comprueba por HTTP que una firma alterada, el vencimiento, un propósito distinto o un identificador de otra cuenta no modifican las credenciales. |
| E2E | Login, creación y consulta de una categoría con Bearer, protección CSRF, rotación y logout. La misma escritura devuelve 401 sin credencial, 403 a un usuario y 201 al administrador. La recuperación por SMTP invalida contraseña, access y refresh anteriores. |

Los casos automatizan comprobaciones descritas en [pruebas de dominio y datos](pruebas-dominio-datos.md), [pruebas de Docker y autenticación](guia-pruebas-docker-auth.md) y [casos de demostración](../README.md#casos-para-la-colección-de-demostración).

## Demostración manual

1. Inicia la API de demostración y crea un administrador local según el [README](../README.md#4-inicio-con-docker-compose).
2. Agrega `DEMO_ADMIN_EMAIL` y `DEMO_ADMIN_PASSWORD` a tu `.env` local con los datos de esa cuenta. Usa una contraseña de demostración que se pueda interpolar en JSON sin escapes.
3. Abre [demo.http](../demo.http) con [REST Client](https://github.com/Huachao/vscode-restclient) en VS Code. Ejecuta de arriba abajo las solicitudes y compara los estados, metadatos y stock con los resultados indicados. Cambia `@sufijo` antes de repetir el recorrido.

## Evidencias en GitHub Actions

- En un PR a `main`, el workflow **Calidad y construcción** ejecuta formato, lint, pruebas y cobertura. La construcción de revisión depende de que esas verificaciones terminen correctamente.
- En un push a `main`, el workflow verifica el commit de `main` y publica en GHCR la imagen con el SHA completo como etiqueta. El artefacto `imagen-aprobada-<SHA>` contiene `image-ref.txt` con el commit, la etiqueta y la referencia por digest.
- Para revisar resultados, abre el resumen de la ejecución del SHA correspondiente y descarga `reportes-calidad-<SHA>`. Incluye aprobadas, fallidas, errores y omitidas por nivel en `resultados.md`, además de JUnit XML, cobertura XML y `html/index.html`.
- Para comprobar el bloqueo, ejecuta manualmente el workflow sobre la rama de entrega con `simular_fallo` activado. La ejecución exige 100 % de cobertura y registra el rechazo del umbral. Comprueba que la construcción queda omitida y conserva también la ejecución verde del mismo PR con el umbral normal del 85 %.

## Traspaso y promoción en Kubero UCT

### Despliegue automático desde `main`

Después de que pasan las verificaciones, CI publica la imagen con su SHA. El trabajo **Desplegar imagen aprobada en Kubero** mueve `ghcr.io/benjavarela/grupo-3:latest` al mismo digest, comprueba esa coincidencia y solicita el reinicio. La publicación y el despliegue se ejecutan únicamente tras un push a `main`. Las promociones se ejecutan de una en una. Si `main` ya avanzó, la ejecución anterior omite el despliegue.

En Kubero, la aplicación de producción debe usar la estrategia Docker con `ghcr.io/benjavarela/grupo-3:latest` y política de descarga `Always` para obtener la imagen promovida al reiniciar. El secreto `KUBERO_TOKEN` de GitHub Actions autoriza la solicitud. El resultado del trabajo registra el digest de la imagen y la aceptación del reinicio. Para verificar el resultado en producción, comprueba el digest que está ejecutando Kubero, `/health` y `/docs`.

### Verificación de la entrega y promoción manual

Usa la promoción manual para fijar una versión concreta. Para retomar el despliegue automático, vuelve a configurar la etiqueta `latest` y la política `Always` en Kubero.

1. Entrega a Benjamín Varela el PR integrado, el SHA final de `main`, los enlaces del CI verde y del fallo controlado, los reportes y `image-ref.txt`.
2. Usa el artefacto de una ejecución verde de tipo `push` en `main`. Comprueba que el SHA de la ejecución coincide con `commit` en el artefacto y guarda la referencia del despliegue anterior para poder recuperarlo.
3. Configura en Kubero la estrategia Docker con la imagen aprobada. Usa la referencia por digest si la instancia admite ese formato. Si la interfaz pide repositorio y etiqueta, usa el repositorio GHCR y el SHA del artefacto, y verifica el digest de la imagen que descarga el clúster. Comprueba que Kubero posee acceso de lectura al paquete. [Documentación de Kubero](https://www.kubero.dev/docs/usermanual/deployment/).
4. Antes de activar la imagen, verifica la revisión de PostgreSQL mediante `python -m alembic current`. Si faltan migraciones, aplica `python -m alembic upgrade head` con la imagen aprobada y la configuración de la base de ese entorno. Conserva los valores de producción de la base, el JWT, los orígenes HTTPS y SMTP.
5. Tras la promoción, verifica en la URL del entorno que `GET /health` devuelva `200` con `{"status":"ok"}` y que `/docs` cargue. Registra URL, fecha, SHA y digest. El responsable de la entrega coordina el tag `v1.0` y la defensa con el equipo.

### Evidencia de operación y reversión

Deja en el registro de entrega el nombre del proyecto y de la aplicación en Kubero, la URL HTTPS, el SHA y el digest que ejecuta el clúster. Adjunta la salida de salud, la revisión de Alembic, logs de arranque sin secretos y la consulta de un dato de prueba antes y después de recrear solo la API.

Ante una regresión, identifica el último digest aprobado y compara primero sus migraciones con la revisión actual. Con un esquema compatible, selecciona ese digest en Kubero, verifica la salud, los logs y la persistencia y registra la reversión. Si la imagen anterior requiere otro esquema, coordina con el responsable de datos un respaldo y comprueba la restauración o una migración correctiva en un entorno aislado antes de intervenir la base institucional.

## Uso de IA

Se usó IA como apoyo para preparar las pruebas, configurar CI y revisar la documentación.
