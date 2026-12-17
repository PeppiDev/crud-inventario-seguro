### 6.3 Caso fallido

Para comprobar que una regresión de seguridad no puede llegar a producción, introdujimos un fallo deliberado en la rama `practica/ci-falla`, creada desde `main` cuando `/healthz/` en Render informaba el commit `ef99cdb5d2bb4d799b1c632eed304a431c36fd15`.

1. **Cambio introducido.** En `ProductoQuerySet.visibles_para` (`inventario/models.py`), reemplazamos `return self.filter(propietario=usuario)` por `return self.all()` (commit `af28c00`) y abrimos el [PR #5](https://github.com/PeppiDev/crud-inventario-seguro/pull/5) titulado `[PRÁCTICA, NO FUSIONAR] CI debe fallar`. Con ese cambio, un operador común pasaba a ver productos de otros usuarios.
2. **Pruebas que fallaron.** El job `test` terminó en `failure` en la [Ejecución 49947468645](https://github.com/PeppiDev/crud-inventario-seguro/actions/runs/49947468645). Fallaron tres pruebas de las 52: `test_usuario_sin_permiso_no_modifica_ajeno` en la API (`inventario.test_api`, donde el listado de `beto` devolvió 1 producto ajeno en vez de 0) y `test_detalle_ajeno_404` junto con `test_lista_muestra_solo_los_propios` en el CRUD web (`inventario.test_acceso`), porque ambos comparten `visibles_para`.
3. **Comprobación de no publicación.** GitHub dejó el PR con la fusión bloqueada (`mergeStateStatus: BLOCKED`). El workflow `CD` no se inició para `af28c00`, porque solo escucha ejecuciones de `CI` en `main` originadas por `push` y con resultado `success`. Al consultar `https://crud-inventario-seguro.onrender.com/healthz/`, el servicio siguió respondiendo `ef99cdb5d2bb4d799b1c632eed304a431c36fd15`.
4. **Corrección y cierre.** En un segundo commit (`06b06b5`) restauramos `return self.filter(propietario=usuario)`. CI volvió a verde en la [Ejecución 49947977440](https://github.com/PeppiDev/crud-inventario-seguro/actions/runs/49947977440). Finalmente cerramos el PR #5 sin fusionar y conservamos la rama `practica/ci-falla` como registro.

![CI en rojo](evidencia/ci-fallido/ci_rojo.png)

<p class="pie">Se comprobó el rechazo en CI sobre el PR #5 (ejecución 49947468645). Se ve el estado Failure en el check obligatorio test. Importa porque impide habilitar la fusión hacia main.</p>

![Log de pruebas fallidas](evidencia/ci-fallido/log_fallo.png)

<p class="pie">Extracto del log del job test. Se ven los tres fallos en test_acceso y test_api (FAILED, failures=3). Demuestra que las pruebas automáticas detectan de inmediato la pérdida del filtro por propietario.</p>

![Fusión bloqueada y healthz sin cambios](evidencia/ci-fallido/bloqueo_healthz.png)

<p class="pie">Verificación del bloqueo y del despliegue: el PR permanece en estado BLOCKED, no aparece ninguna ejecución de CD para practica/ci-falla y /healthz/ en Render conserva el commit ef99cdb.</p>

![CI en verde tras corregir](evidencia/ci-fallido/ci_verde.png)

<p class="pie">Ejecución 49947977440 tras restaurar el filtro en el commit 06b06b5: el check test vuelve a Success.</p>

![PR cerrado sin fusionar](evidencia/ci-fallido/pr_cerrado.png)

<p class="pie">Historial del PR #5 cerrado sin fusionar: queda trazabilidad del commit fallido (af28c00, cruz roja) y del commit corregido (06b06b5, marca verde) en la rama practica/ci-falla.</p>
