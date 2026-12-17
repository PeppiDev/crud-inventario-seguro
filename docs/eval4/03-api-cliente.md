## 3. API y cliente web local

### 3.1 Orígenes, contrato de endpoints y autenticación

En el laboratorio operan dos orígenes separados:

| Componente | Origen | Función |
|---|---|---|
| API Django + DRF | `http://localhost:8000` | Valida credenciales, aplica permisos por propietario, consulta la base y devuelve JSON. |
| Cliente web estático (`cliente/`) | `http://localhost:5500` | Interfaz HTML, CSS y JavaScript sin frameworks que consume `/api/` mediante `fetch`. |

Para el navegador, cambiar esquema, nombre de host o puerto define un origen distinto: `http://127.0.0.1:5500` y `http://localhost:5501` no coinciden con `http://localhost:5500`.

| Método y ruta | Entrada JSON | Respuestas |
|---|---|---|
| `POST /api/token/` | `username`, `password` | `200` `{"token"}` · `400` faltan campos · `401` credenciales inválidas · `429` límite de 10 intentos/min por cuenta |
| `DELETE /api/token/` | — | `204` token revocado · `401` sin token válido |
| `GET /api/productos/` | `?page=` (opcional) | `200` `{"count","next","previous","results"}` · `401` |
| `POST /api/productos/` | `nombre`, `categoria`, `cantidad`, `correo_proveedor` | `201` producto creado · `400` errores por campo · `401` |
| `GET /api/productos/<id>/` | — | `200` detalle · `401` · `404` |
| `PATCH /api/productos/<id>/` | cualquiera de los 4 campos editables | `200` actualizado · `400` · `401` · `403` · `404` |
| `DELETE /api/productos/<id>/` | — | `204` eliminado · `401` · `403` · `404` |
| `GET /healthz/` | — | `200` `{"status","database","commit"}` · `503` base caída sin detalles internos |

**Autenticación y resguardo en el cliente.** Cada petición privada lleva la cabecera `Authorization: Token <token>`. El cliente conserva ese token solo en una variable privada de JavaScript en memoria, nunca en `localStorage`, `sessionStorage` ni cookies, y nunca lo muestra en pantalla. Al cerrar sesión envía `DELETE /api/token/`, lo que borra la fila en el servidor, y limpia la variable local. Todos los datos recibidos se insertan con `textContent` para evitar XSS. En las capturas tapamos tokens y contraseñas con bloques negros sólidos.

### 3.2 Qué es privado y para quién

| Rol / cuenta | Qué puede leer | Qué puede escribir | Respuesta ante recurso ajeno |
|---|---|---|---|
| Anónimo | Solo `/healthz/` | Solo `POST /api/token/` | `401` en toda ruta de `/api/productos/` |
| Operador (`ana`, `beto`) | Solo sus propios productos, con `correo_proveedor` completo | Crear productos propios; `PATCH` y `DELETE` solo sobre los suyos | `404`, para no revelar si el ID existe |
| Supervisora (`sofia`, `inventario.ver_todos`) | Sus productos completos y los ajenos con el correo de contacto enmascarado (`v***@dominio`) | Crear, editar y eliminar solo los propios | `403` al intentar `PATCH` o `DELETE` sobre uno ajeno |

Los campos `id`, `propietario`, `creado` y `actualizado` son de solo lectura: el propietario siempre se toma del usuario asociado al token.

### 3.3 Pruebas P1–P4 en navegador

Ejecutamos los cuatro escenarios desde Chromium con DevTools abierto en **Network** y *Keep log* (*Preserve log*) activado.

#### P1. Consulta, escritura válida y rechazo de entrada inválida

No repetimos el rango `0–9999` en el cliente (`novalidate`): el valor `10000` viaja hasta `POST /api/productos/` para comprobar la validación del servidor. Verificamos que la entrada inválida no modificó datos comparando el contador `count` de `GET /api/productos/`: era `2` antes del intento y siguió en `2` en la consulta posterior de ana (última captura de P4). La respuesta `400` indicó el error en el campo `cantidad`. La prueba automática `test_entrada_invalida_no_modifica_datos` comprueba lo mismo directamente en la base.

![P1 consulta](evidencia/cliente/p1_consulta.png)

<p class="pie">P1 consulta: se comprobó la lectura autenticada como ana. Se ve GET http://localhost:8000/api/productos/ con estado 200 y su producto listado. Importa porque confirma que el token en memoria autentica las lecturas desde el origen autorizado.</p>

![P1 escritura](evidencia/cliente/p1_escritura.png)

<p class="pie">P1 escritura: se comprobó el alta de un producto válido como ana. Se ve POST http://localhost:8000/api/productos/ con estado 201 Created y el nuevo registro incorporado a la tabla (total 2). Importa porque verifica la persistencia y la asignación automática de propietario.</p>

![P1 entrada inválida](evidencia/cliente/p1_invalida.png)

<p class="pie">P1 entrada inválida: se comprobó el envío de cantidad 10000. Se ve POST http://localhost:8000/api/productos/ con estado 400 Bad Request, el error del campo cantidad y el total de 2 registros que había informado el GET previo. Importa porque demuestra que el servidor protege la integridad aunque alguien evite el cliente.</p>

#### P2. CORS desde origen autorizado y bloqueo en origen no autorizado

CORS lo aplica el navegador, no el servidor. El servidor anuncia qué orígenes acepta en `Access-Control-Allow-Origin` (restringido a `/api/` y a `http://localhost:5500` en local) y el navegador impide que otro origen lea la respuesta. Como nuestras peticiones envían JSON (`Content-Type: application/json`) o cabecera `Authorization`, el navegador hace antes una consulta previa (`OPTIONS`); si el origen no está autorizado, la petición real ni siquiera se envía. CORS no reemplaza la autenticación ni los permisos: una herramienta fuera del navegador ignora CORS, por lo que el servidor sigue exigiendo token y propiedad en cada endpoint.

![P2 origen autorizado](evidencia/cliente/p2_autorizado.png)

<p class="pie">P2 autorizado: se comprobó una petición desde http://localhost:5500. En las cabeceras de DevTools se ven Origin: http://localhost:5500 y Access-Control-Allow-Origin: http://localhost:5500 junto con estado 200. Importa porque confirma que solo el origen declarado recibe permiso de lectura cruzada.</p>

![P2 origen bloqueado](evidencia/cliente/p2_bloqueado.png)

<p class="pie">P2 bloqueado: se sirvió el mismo cliente en http://localhost:5501 y se intentó iniciar sesión. Network marca CORS error tras el preflight OPTIONS y Console informa el bloqueo por falta de Access-Control-Allow-Origin. El encabezado de la página es un texto fijo; el origen real, http://localhost:5501, es el que informa la consola. Importa porque evita que otro sitio abierto en el navegador del usuario invoque la API y lea sus respuestas.</p>

#### P3. Rechazo sin sesión y con credenciales inválidas

![P3 anónimo](evidencia/cliente/p3_anonimo.png)

<p class="pie">P3 sin sesión: se comprobó la consulta sin token. Se ve GET http://localhost:8000/api/productos/ con estado 401 Unauthorized y la tabla vacía. Importa porque ningún dato del inventario queda expuesto a peticiones anónimas.</p>

![P3 credenciales erróneas](evidencia/cliente/p3_credenciales.png)

<p class="pie">P3 credenciales erróneas: se comprobó el login con clave incorrecta (el cliente vacía el campo al enviarla). Se ve POST http://localhost:8000/api/token/ con estado 401 y un mensaje genérico que no distingue si falló el usuario o la contraseña. Importa porque impide obtener un token e inhibe la enumeración de cuentas.</p>

#### P4. Aislamiento entre operadores y rol de supervisión

![P4 beto recibe 404](evidencia/cliente/p4_beto.png)

<p class="pie">P4 operador ajeno: beto intentó consultar (GET), editar (PATCH) y eliminar (DELETE) por ID un producto de ana. Con Keep log activo se ven las tres peticiones a /api/productos/&lt;id&gt;/ con estado 404 Not Found. Importa porque impide accesos horizontales (IDOR) sin confirmar que el ID existe.</p>

![P4 sofia recibe 403](evidencia/cliente/p4_sofia.png)

<p class="pie">P4 supervisora: sofia ve los productos de ana con el correo enmascarado (p***@higiene.cl y v***@papelera.cl), pero al enviar PATCH sobre el ID de ana recibe 403 Forbidden. Importa porque separa el permiso de auditoría de lectura respecto de la modificación.</p>

![P4 producto de ana intacto](evidencia/cliente/p4_sin_cambios.png)

<p class="pie">P4 verificación final: ana vuelve a consultar su producto por ID (GET 200 OK) y comprueba que nombre, categoría, cantidad (40) y correo completo siguen intactos tras los intentos rechazados de beto y sofia.</p>

### 3.4 Qué cambiaría con un cliente móvil nativo

Si este inventario se consumiera desde una aplicación móvil nativa en vez de un navegador, CORS dejaría de actuar como barrera porque es una política exclusiva de los motores web. El token tampoco podría vivir solo en memoria volátil si se requiere mantener la sesión al cerrar la app: debería guardarse cifrado en el almacén seguro del sistema operativo (*Keystore* en Android o *Keychain* en iOS), siempre sobre HTTPS. La validación de datos, la autenticación en cada petición y los permisos por propietario y rol seguirían residiendo íntegramente en el servidor, ya que ningún cliente externo es confiable.
