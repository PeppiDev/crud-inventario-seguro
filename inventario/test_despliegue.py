"""Pruebas de CORS, /healthz/, límite de intentos y cuentas iniciales (Evaluación 4).

Las reglas de acceso y validación de la API están en test_api.py.
"""
import os
import secrets
from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase, override_settings

AUTORIZADO = 'http://localhost:5500'
NO_AUTORIZADO = 'http://localhost:5501'


@override_settings(CORS_ALLOWED_ORIGINS=[AUTORIZADO])
class CorsTests(TestCase):
    def preflight(self, origen, ruta='/api/productos/'):
        return self.client.options(ruta, headers={
            'origin': origen, 'access-control-request-method': 'POST',
            'access-control-request-headers': 'authorization,content-type'})

    def test_origen_autorizado(self):
        r = self.preflight(AUTORIZADO)
        self.assertEqual(r['Access-Control-Allow-Origin'], AUTORIZADO)
        self.assertNotIn('Access-Control-Allow-Credentials', r)

    def test_origen_no_autorizado_no_recibe_permiso(self):
        self.assertNotIn('Access-Control-Allow-Origin', self.preflight(NO_AUTORIZADO))

    def test_un_401_tambien_lleva_cors(self):
        r = self.client.get('/api/productos/', headers={'origin': AUTORIZADO})
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r['Access-Control-Allow-Origin'], AUTORIZADO)

    def test_fuera_de_la_api_no_hay_cors(self):
        r = self.client.get('/cuentas/login/', headers={'origin': AUTORIZADO})
        self.assertNotIn('Access-Control-Allow-Origin', r)


class HealthzTests(TestCase):
    @override_settings(COMMIT='abc123')
    def test_informa_base_y_commit(self):
        r = self.client.get('/healthz/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'status': 'ok', 'database': 'ok', 'commit': 'abc123'})

    def test_base_caida_da_503_sin_detalles(self):
        error = OperationalError('host interno clave-secreta')
        with mock.patch('config.salud.connection.cursor', side_effect=error), \
                self.assertLogs('config.salud', 'ERROR'):
            r = self.client.get('/healthz/')
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('secreta', r.content.decode())


class LimiteDeIntentosTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def intento(self, usuario):
        return self.client.post('/api/token/', {'username': usuario, 'password': 'incorrecta'},
                                content_type='application/json').status_code

    def test_bloquea_la_cuenta_atacada_y_no_las_demas(self):
        self.assertEqual([self.intento('ana') for _ in range(10)], [401] * 10)
        self.assertEqual(self.intento('ANA'), 429)
        self.assertEqual(self.intento('beto'), 401)

    def test_cuerpo_que_no_es_objeto_da_400(self):
        r = self.client.post('/api/token/', '[]', content_type='application/json')
        self.assertEqual(r.status_code, 400)


class BootstrapTests(TestCase):
    def ejecutar(self, **variables):
        salida = StringIO()
        with mock.patch.dict(os.environ, variables):
            call_command('bootstrap_cuentas', stdout=salida)
        return salida.getvalue()

    def test_sin_variables_no_crea_nada(self):
        self.ejecutar()
        self.assertFalse(User.objects.exists())

    def test_crea_una_vez_y_no_muestra_ni_cambia_la_clave(self):
        clave = secrets.token_urlsafe(16)
        self.assertNotIn(clave, self.ejecutar(BOOTSTRAP_SOFIA_PASSWORD=clave))
        self.ejecutar(BOOTSTRAP_SOFIA_PASSWORD=secrets.token_urlsafe(16))
        sofia = User.objects.get()
        self.assertTrue(sofia.check_password(clave))
        self.assertTrue(sofia.has_perm('inventario.ver_todos'))
        self.assertFalse(sofia.is_superuser)
