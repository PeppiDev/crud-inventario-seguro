## 5. Pruebas automatizadas e integración continua

### 5.1 Qué comprueba cada prueba de la API

Agregamos ocho pruebas en `inventario/test_api.py`. Todas envían peticiones HTTP con JSON directo a `/api/`, sin depender de la interfaz del cliente. Las contraseñas y los tokens falsos se generan al azar en cada ejecución con `secrets`, sin credenciales escritas en el código.

| Prueba | Qué comprueba |
|---|---|
| `test_crear_producto_valido` | `POST /api/productos/` con token válido responde `201`, guarda el registro y asigna como `propietario` al dueño del token. |
| `test_entrada_invalida_no_modifica_datos` | Crear con `cantidad: 10000` responde `400` y no agrega filas; un `PATCH` con `cantidad: 10000` responde `400` y deja intacto el producto existente. |
| `test_sin_autenticacion_se_rechaza` | Sin cabecera `Authorization` y con un token falso, `GET`, `POST`, `PATCH` y `DELETE` responden `401` sin alterar la base de datos. |
| `test_usuario_sin_permiso_no_modifica_ajeno` | `beto` no ve el producto de `ana` en su listado y recibe `404` al hacer `GET`, `PATCH` y `DELETE` sobre ese ID; el registro sigue igual. |
| `test_supervisora_lee_ajeno_enmascarado_y_recibe_403_al_modificar` | `sofia` (`inventario.ver_todos`) lee el producto de `ana` (`200`) con `v***@papel.cl` en vez del correo real, pero recibe `403` en `PATCH` y `DELETE`. |
| `test_enviar_propietario_al_crear_se_ignora` | Si `beto` envía `"propietario": "ana"` al crear, el serializador lo ignora y el dueño guardado sigue siendo `beto`. |
| `test_credenciales_invalidas_dan_401` | `POST /api/token/` con contraseña incorrecta responde `401` y no emite ningún token. |
| `test_token_revocado_deja_de_servir` | Tras iniciar sesión (`200`) y cerrar sesión con `DELETE /api/token/` (`204`), reutilizar el mismo token en `/api/productos/` responde `401`. |

Sumadas a las 44 pruebas previas (validación de formularios, sesiones y CSRF, cabeceras CSP, CORS, `/healthz/`, límite de intentos y cuentas iniciales), la suite completa ejecuta **52 pruebas**. En las pruebas que usan `/api/token/` limpiamos la caché en `setUp` para que el contador de diez intentos por minuto no interfiera entre casos.

### 5.2 CI en pull request y en `main`, y el check `test`

`.github/workflows/ci.yml` define el job `test`, que se ejecuta en cada `pull_request` hacia `main` y en cada `push` a `main`. Instala dependencias, ejecuta `manage.py check --deploy`, verifica que no falten migraciones (`makemigrations --check --dry-run`) y corre las 52 pruebas.

| Evento | Rama y commit | Ejecución | Resultado |
|---|---|---|---|
| `pull_request` ([PR #3](https://github.com/PeppiDev/crud-inventario-seguro/pull/3)) | `eval4/cliente-pruebas` · `cbc07a5` | [Run 49945311838](https://github.com/PeppiDev/crud-inventario-seguro/actions/runs/49945311838) | `success` (52 pruebas en 37 s) |
| `push` tras fusionar PR #3 | `main` · `ef99cdb` | [Run 49946083299](https://github.com/PeppiDev/crud-inventario-seguro/actions/runs/49946083299) | `success` (52 pruebas en 53 s) |

La regla de protección activa en `main` exige el check `test` en verde y una revisión aprobada antes de habilitar el botón de fusión. Cuando el PR se fusiona, CI vuelve a correr sobre el commit resultante en `main`; recién ese segundo resultado exitoso habilita al workflow `CD`.

### 5.3 Aislamiento entre la base temporal de CI y Neon

CI nunca se conecta a Neon ni conoce `DATABASE_URL` de producción:

- El job levanta un contenedor efímero `postgres:18` (`services.postgres`) accesible solo en `localhost:5432` dentro del runner, con usuario `ci`, clave ficticia `solo-ci` y base `ci`.
- Las variables `DATABASE_URL` y `DJANGO_SECRET_KEY` definidas en `ci.yml` son exclusivas para esa ejecución temporal y no existen en Render.
- Django crea la base `test_ci` al iniciar las pruebas, aplica las migraciones desde cero y la destruye al terminar, junto con el contenedor. Así ninguna prueba lee, modifica ni borra registros reales de Neon.
