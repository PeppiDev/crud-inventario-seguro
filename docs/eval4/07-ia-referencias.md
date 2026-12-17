## 7. Uso de IA y referencias

### 7.1 Uso de IA

Usamos asistentes de programación con IA. El enunciado lo permite si se declara.

| Integrante | Herramienta y uso |
|---|---|
| Benjamín Ulloa | Claude Code (Anthropic): propuso el plan, escribió la API, la configuración, los workflows y sus pruebas, configuró GitHub, Neon y parte de Render, tomó capturas y redactó el borrador de estas secciones. Benjamín creó las cuentas y el servicio, cargó los secretos y autorizó cada acción en GitHub. |
| Vicente Castillo | {{IA_VICENTE}} |

La IA no aprobó ningún cambio: cada pull request lo aprobó el otro integrante desde su cuenta de GitHub. Para el PR #3, Claude Code ejecutó las pruebas, comprobó que detectaran cinco fallos introducidos a propósito y redactó el comentario de revisión que publicó Benjamín. Las capturas, los logs y los SHA vienen de ejecuciones reales del proyecto.

### 7.2 Referencias

Documentación oficial, consultada el 16 y 17 de diciembre de 2026:

- Django 5.2, lista de despliegue: <https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/>
- Django REST Framework, autenticación: <https://www.django-rest-framework.org/api-guide/authentication/>
- django-cors-headers: <https://github.com/adamchainz/django-cors-headers>
- Render, deploy hooks: <https://render.com/docs/deploy-hooks>
- Render, límites del plan gratuito: <https://render.com/docs/free>
- Render, variables de entorno: <https://render.com/docs/environment-variables>
- Neon, planes: <https://neon.com/docs/introduction/plans>
- Neon, guía para Django: <https://neon.com/docs/guides/django>
- GitHub Actions, eventos que activan workflows: <https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows>
- MDN, CORS: <https://developer.mozilla.org/es/docs/Web/HTTP/Guides/CORS>
- Material del curso: *Guía Git, PR y CI en pareja*, base de `ci.yml`.
