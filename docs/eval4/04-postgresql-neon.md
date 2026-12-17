## 4. PostgreSQL en Neon

### 4.1 Conexión

Django lee `DATABASE_URL` del entorno y `dj-database-url` la convierte en la configuración de la base:

```python
DATABASES = {
    'default': dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=300,
        conn_health_checks=True,  # Neon suspende la base y corta conexiones inactivas
        ssl_require=EN_RENDER,
    )
}
```

- **Dónde se guarda.** Solo en las variables de entorno de Render. No está en el repositorio, en GitHub Actions ni en los logs. El formato, sin valores reales, es `postgresql://USUARIO:CLAVE@HOST/BASE?sslmode=require`.
- **Cifrado.** La conexión exige TLS. Lo comprobamos desde el cliente: la sesión va cifrada, y al intentar conectar con `sslmode=disable` Neon la rechazó.
- **Tipo de conexión.** Usamos la conexión directa y no la que pasa por el *pooler*, porque Neon la recomienda para migraciones y un solo proceso abre pocas conexiones.
- **Inyección SQL.** Las consultas de negocio pasan por el ORM de Django, que envía los valores como parámetros. La única consulta escrita a mano es `SELECT 1`, en `/healthz/`, y no recibe datos externos.
- **Riesgo pendiente.** La aplicación usa el rol propietario de la base. En un sistema real crearíamos un rol sin permiso para alterar tablas y dejaríamos el propietario solo para migraciones.

![Proyecto en Neon](evidencia/neon/proyecto.jpg)

<p class="pie">Proyecto en Neon: plan Free, región Ohio (la misma de Render) y rama production. La cadena de conexión no aparece.</p>

### 4.2 Persistencia después de un redespliegue

1. Con el commit `1088f00` publicado, ana creó por la API el producto «Registro de persistencia Eval 4».
2. Publicamos un cambio nuevo mediante CD, commit `{{SHA_EXITO_CORTO}}`, que reconstruyó y reinició el servicio.
3. Consultamos el mismo registro por la API y en Neon.

| | Antes | Después |
|---|---|---|
| Commit en `/healthz/` | `1088f00` | `{{SHA_EXITO_CORTO}}` |
| id | 1 | {{PERSIST_ID}} |
| Creado | 2026-12-16 21:33:54,692924 | {{PERSIST_CREADO}} |
| Consulta | {{PERSIST_ANTES_HORA}} | {{PERSIST_DESPUES_HORA}} |

![Antes](evidencia/neon/registro_antes.jpg)

<p class="pie">Registro en Neon antes del redespliegue.</p>

![Después](evidencia/neon/registro_despues.jpg)

<p class="pie">El mismo registro después: conserva su id y su fecha de creación. No se volvió a crear, así que los datos no dependen del disco de Render.</p>
