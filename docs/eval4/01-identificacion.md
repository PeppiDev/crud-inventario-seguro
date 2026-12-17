## 1. Identificación y alcance

| Dato | Detalle |
|---|---|
| Integrantes | Benjamín Ulloa (`PeppiDev`) · Vicente Castillo (`vicente134`) |
| Docente | Fernando Rosas |
| Proyecto | CRUD Inventario, continuación de las Evaluaciones 2 y 3 |
| URL pública | <https://crud-inventario-seguro.onrender.com> |
| Repositorio | <https://github.com/PeppiDev/crud-inventario-seguro> |
| Rama y commit entregados | `main` · `{{SHA_ENTREGA}}` (etiqueta `eval4-entrega`) |

**El proyecto.** Es un inventario de productos con inicio de sesión. Cada operador administra solo sus productos y una supervisora consulta los de todos, sin poder modificarlos. En esta etapa agregamos una API JSON, un cliente web local, PostgreSQL en Neon, el despliegue en Render y la publicación automática con GitHub Actions.

**Ramas.**

| Rama | Contenido |
|---|---|
| `main` | Versión entregada. Antes se llamaba `master` |
| `eval4/api-nube` | API, PostgreSQL, CI y CD ([PR #2](https://github.com/PeppiDev/crud-inventario-seguro/pull/2)) |
| `eval4/cliente-pruebas` | Cliente web y pruebas de la API |
| `practica/ci-falla` | Caso fallido de CI; nunca se fusionó |
| `eval4/informe-benjamin`, `eval4/informe-vicente` | Informe y evidencia |

**Aportes.**

| Integrante | Aporte |
|---|---|
| Benjamín Ulloa | API y CORS, conexión a PostgreSQL, `/healthz/`, configuración de Render y Neon, workflows de CI y CD, protección de `main`, caso exitoso y persistencia; secciones 1, 2, 4, 6 y 7; revisión de los PR de Vicente. |
| Vicente Castillo | {{APORTE_VICENTE}} |

El uso de herramientas de IA se declara en la sección 7.
