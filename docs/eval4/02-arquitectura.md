## 2. Arquitectura y despliegue

### 2.1 Entornos

![Diagrama](evidencia/diagrama.svg)

<p class="pie">El laboratorio local y el despliegue no comparten base ni secretos. GitHub Actions prueba el código, pide el despliegue a Render y verifica el resultado.</p>

| Secreto | Dónde se guarda | Quién lo usa |
|---|---|---|
| `DJANGO_SECRET_KEY`, `DATABASE_URL` | Variables de entorno de Render | La aplicación |
| `RENDER_DEPLOY_HOOK_URL` | Secreto de GitHub Actions | Solo un paso del job `deploy` |
| Clave local de desarrollo | Archivo `.env`, excluido de Git | El laboratorio |

### 2.2 Configuración de Render

| Opción | Valor | Motivo |
|---|---|---|
| Build | `./build.sh` | Instala dependencias, revisa la configuración, recolecta estáticos y aplica migraciones. Si un paso falla, sigue en línea la versión anterior |
| Start | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --access-logfile -` | Un proceso ocupa poca memoria y mantiene exacto el límite de intentos de login, que se cuenta en memoria |
| `DJANGO_DEBUG` | `False` | Con `True`, un error mostraría rutas, configuración y fragmentos de código |
| `DJANGO_HTTPS` | `True` | Cookies `Secure`, HSTS y redirección de HTTP a HTTPS |
| Auto-Deploy | Off | Un push no se publica antes de que CI lo apruebe |

Usamos un solo `settings.py`, que lee las variables del entorno. El enunciado menciona `SECRET_KEY`; en este proyecto la variable se llama `DJANGO_SECRET_KEY` desde la Evaluación 2. Si falta esa variable o `DATABASE_URL` en Render, la aplicación no arranca. Lo comprobamos sin querer: el primer despliegue falló porque las variables no estaban cargadas.

```text
==> Running build command './build.sh'...
django.core.exceptions.ImproperlyConfigured: Falta la variable de entorno DJANGO_SECRET_KEY (ver .env.example).
==> Build failed
```

El proyecto no usa Tailwind: los estáticos son CSS propio y los del administrador de Django, que sirve WhiteNoise. Ambos responden 200 en el despliegue.

![Servicio en Render](evidencia/render/log_arranque.jpg)

<p class="pie">Se comprobó el arranque en Render. El log muestra el comando de inicio, el servicio activo y una respuesta 200 de /healthz/. Confirma que la URL pública ejecuta nuestra aplicación.</p>

![Peticiones en Render](evidencia/render/log_peticiones.jpg)

<p class="pie">Se probó la API publicada. Se ven 401 sin token, 201 al crear, 404 al pedir un producto ajeno y 403 cuando la supervisora intenta modificarlo. Las reglas de acceso funcionan también en la nube.</p>

También comprobamos que HTTP redirige a HTTPS (301), que una ruta inexistente no revela información de depuración y que en Render ningún origen externo recibe permiso CORS, porque el cliente solo se usa en local.

### 2.3 Cuentas iniciales

El plan gratuito no tiene consola, así que `build.sh` ejecuta `bootstrap_cuentas`. El comando lee las contraseñas de variables temporales, crea las cuentas que no existan y nunca muestra ni cambia una contraseña. Tras confirmar el acceso, borramos esas variables.

![Antes](evidencia/render/variables_bootstrap.jpg)

![Después](evidencia/render/variables_finales.jpg)

<p class="pie">Variables antes y después de retirar las cuatro BOOTSTRAP_*. Los valores están ocultos. Así las contraseñas iniciales no quedan guardadas en el servicio.</p>

![Auto-Deploy](evidencia/render/autodeploy_off.jpg)

<p class="pie">Se comprobó que Auto-Deploy está en Off y que Render oculta el deploy hook. Así un push no se publica por sí solo, sin pasar por CI.</p>

### 2.4 Límites de los planes

| Servicio | Restricción | Efecto en el proyecto |
|---|---|---|
| Render Free | Se suspende tras 15 minutos sin tráfico | La primera petición puede tardar cerca de un minuto; CD espera hasta 20 |
| Render Free | Disco no persistente | Ningún dato se guarda en el servidor: todo va a Neon |
| Render Free | Sin consola ni *pre-deploy command* | Migraciones y cuentas iniciales se ejecutan en el build |
| Render Free | 750 horas al mes por espacio de trabajo | Alcanza para un servicio |
| Neon Free | 1 GB por proyecto y 100 CU-hora al mes | Suficiente para datos de prueba |
| Neon Free | La base se suspende tras 5 minutos sin uso | Django revisa la conexión antes de reutilizarla. No configuramos `/healthz/` como verificación periódica de Render, para no mantenerla despierta |
| Neon Free | Restauración de hasta 6 horas | Un error antiguo no se podría recuperar sin respaldo propio |
