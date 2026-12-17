# CRUD Inventario (Django) — Desarrollo Seguro

CRUD de productos de inventario con login y permisos por usuario.
Evaluación 2 (validación en servidor, SonarQube), Evaluación 3 (login,
Docker y OWASP ZAP) y Evaluación 4 (API, Render con Neon y CI/CD).

- Python 3.13, Django 5.2 LTS, Django REST Framework, gunicorn + WhiteNoise
- PostgreSQL en el despliegue y en CI; SQLite en el laboratorio local
- Modelo `Producto`: nombre, categoría (opción cerrada), cantidad (0–9999),
  correo del proveedor y propietario

## Reglas de acceso

| Usuario | Puede |
|---|---|
| Anónimo | Solo ver el login. Toda otra ruta redirige a `/cuentas/login/`. |
| Operador (`ana`, `beto`) | Listar, ver, crear, editar y eliminar **sus** productos. Un producto ajeno responde 404. |
| Supervisor (`sofia`, permiso `inventario.ver_todos`) | Además, consultar los productos de todos, con el correo del proveedor enmascarado. No edita ni elimina lo ajeno. |
| Superusuario | Administración en `/admin/`. |

El cierre de sesión solo acepta POST con token CSRF.

## API

Autenticación: cabecera `Authorization: Token <token>`. Entrada y salida en JSON.

| Método y ruta | Entrada | Respuestas |
|---|---|---|
| `POST /api/token/` | `username`, `password` | 200 `{"token"}`, 400, 401, 429 (10 intentos por minuto y cuenta) |
| `DELETE /api/token/` | — | 204 (token revocado), 401 |
| `GET /api/productos/` | `?page=` | 200 `{"count","next","previous","results"}`, 401 |
| `POST /api/productos/` | `nombre`, `categoria`, `cantidad`, `correo_proveedor` | 201, 400, 401 |
| `GET /api/productos/<id>/` | — | 200, 401, 404 |
| `PATCH /api/productos/<id>/` | cualquiera de los 4 campos | 200, 400, 401, 403, 404 |
| `DELETE /api/productos/<id>/` | — | 204, 401, 403, 404 |
| `GET /healthz/` | — | 200 `{"status","database","commit"}`, 503 |

Un producto ajeno da 404 a un operador. El supervisor puede verlo, así que al
intentar modificarlo recibe 403. CORS se aplica solo a `/api/` y autoriza los
orígenes de `DJANGO_CORS_ORIGINS` (en local, `http://localhost:5500`).

## Despliegue y CI/CD

| Render | Valor |
|---|---|
| Build | `./build.sh` |
| Start | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --access-logfile -` |
| Auto-Deploy | Off: publica solo `cd.yml` |
| Variables | `DJANGO_SECRET_KEY`, `DATABASE_URL` (Neon, conexión directa), `DJANGO_DEBUG=False`, `DJANGO_HTTPS=True` |
| Variables temporales | `BOOTSTRAP_{ADMIN,ANA,BETO,SOFIA}_PASSWORD`, se borran tras el primer acceso |

Un solo worker, porque el límite de intentos se cuenta en la memoria del proceso.

- `ci.yml` (job `test`): en PR y push a `main`, instala, comprueba la
  configuración y ejecuta las pruebas sobre un PostgreSQL temporal.
- `cd.yml`: cuando CI aprueba un push a `main`, pide a Render ese mismo commit y
  espera a que `/healthz/` lo informe. Usa el secreto `RENDER_DEPLOY_HOOK_URL` y
  la variable `RENDER_APP_URL`.

## Laboratorio con Docker Compose

Requisitos: Docker Engine o Docker Desktop con Compose v2 (probado con
Docker Compose 5.4 sobre Podman 5.8).

```bash
# 1. Variables de entorno (no se suben al repositorio)
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"   # pegar en DJANGO_SECRET_KEY

# 2. Construir y levantar (las migraciones se aplican al iniciar el contenedor)
docker compose up --build -d
docker compose ps            # estado Up; el healthcheck pasa a "healthy" a los ~30 s

# 3. Cuentas de prueba (las contraseñas aparecen una sola vez en pantalla)
docker compose exec web python manage.py crear_cuentas_prueba
docker compose exec web python manage.py createsuperuser   # opcional, para /admin/
```

Abrir <http://127.0.0.1:8000>. El puerto se publica solo en 127.0.0.1, así
que no es accesible desde otros equipos de la red.

Otros comandos:

```bash
docker compose exec web python manage.py migrate            # migraciones manuales
docker compose exec web python manage.py check --deploy     # revisión de configuración
docker compose logs -f web
docker compose down          # detener (los datos quedan en el volumen sqlite_data)
docker compose down -v       # detener y borrar la base de prueba
```

El perfil de laboratorio usa `DEBUG=False`, `ALLOWED_HOSTS=localhost,127.0.0.1`
y `DJANGO_HTTPS=False` (el laboratorio es HTTP local; en producción con HTTPS
se deja en `True` y las cookies llevan `Secure`).

## Pruebas

```bash
uv sync
cp .env.example .env    # si no existe; completar DJANGO_SECRET_KEY
uv run python manage.py test
```

O dentro del contenedor: `docker compose exec web python manage.py test`.

## Análisis de seguridad

- SonarQube: `sonar-project.properties` (las exclusiones son solo técnicas).
- OWASP ZAP: apuntar a `http://127.0.0.1:8000` y explorar con una cuenta de
  prueba. Usar solo datos ficticios; no escanear despliegues públicos.

## Ejecutar sin Docker

```bash
uv sync
cp .env.example .env    # poner una clave propia en DJANGO_SECRET_KEY y dejar DJANGO_HTTPS=False
uv run python manage.py migrate
uv run python manage.py crear_cuentas_prueba
uv run python manage.py runserver 8000
```

## Cliente web local (Evaluación 4)

Con la API corriendo en `http://localhost:8000` (y `DJANGO_CORS_ORIGINS=http://localhost:5500` en `.env`), levantar el cliente en otra terminal:

```bash
uv run python -m http.server 5500 --bind 127.0.0.1 --directory cliente
```

Abrir <http://localhost:5500> en el navegador (no `http://127.0.0.1:5500`, ya que el navegador los trata como orígenes distintos y CORS solo autoriza `http://localhost:5500`).

## Evaluación 3

Informe por secciones, evidencia y reportes ZAP en `docs/eval3/`. Scripts del laboratorio (recorrido ZAP, extracción de evidencia, capturas) en `scripts/lab/`. El PDF se genera con `uv run --with playwright --with markdown python docs/eval3/generar_pdf.py`.
