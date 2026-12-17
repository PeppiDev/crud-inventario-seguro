"""Comprobación de disponibilidad que usa CD después de publicar."""
import logging

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
@never_cache
def healthz(request):
    """200 si la base responde, 503 si no. El detalle del error queda solo en el log."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except DatabaseError:
        logger.exception('healthz: la base de datos no responde')
        return JsonResponse({'status': 'error', 'database': 'error', 'commit': settings.COMMIT}, status=503)
    return JsonResponse({'status': 'ok', 'database': 'ok', 'commit': settings.COMMIT})
