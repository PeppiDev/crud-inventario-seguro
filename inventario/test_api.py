"""Pruebas automatizadas de la API JSON (Evaluación 4).

Cada prueba envía peticiones HTTP con JSON directo a /api/, verificando:
- Creación válida y asignación del propietario desde el token.
- Rechazo de entradas inválidas (400) sin alterar registros existentes.
- Rechazo de peticiones sin token, con token falso o revocado (401).
- Aislamiento entre operadores (404 en recursos ajenos) y solo lectura con
  correo enmascarado para supervisión (403 al intentar modificar o eliminar).

Las contraseñas y tokens falsos se generan en cada ejecución; no hay secretos
escritos en el código.
"""
import json
import secrets

from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.test import TestCase
from rest_framework.authtoken.models import Token

from .models import Producto

RUTA_TOKEN = '/api/token/'
RUTA_PRODUCTOS = '/api/productos/'

DATOS_VALIDOS = {
    'nombre': 'Cloro gel',
    'categoria': 'limpieza',
    'cantidad': 12,
    'correo_proveedor': 'contacto@limpio.cl',
}


def crear_usuario(nombre, supervisor=False):
    clave = secrets.token_urlsafe(16)
    usuario = User.objects.create_user(nombre, password=clave)
    if supervisor:
        permiso = Permission.objects.get(
            codename='ver_todos',
            content_type__app_label='inventario',
        )
        usuario.user_permissions.add(permiso)
    return usuario, clave


def cabecera_token(token_key):
    return {'authorization': f'Token {token_key}'}


class ProductosApiTests(TestCase):
    """Pruebas de validación, autenticación y permisos sobre /api/productos/."""

    def setUp(self):
        self.ana, _ = crear_usuario('ana')
        self.beto, _ = crear_usuario('beto')
        self.sofia, _ = crear_usuario('sofia', supervisor=True)

        self.token_ana = Token.objects.create(user=self.ana)
        self.token_beto = Token.objects.create(user=self.beto)
        self.token_sofia = Token.objects.create(user=self.sofia)

        self.de_ana = Producto.objects.create(
            propietario=self.ana,
            nombre='Resma carta',
            categoria='oficina',
            cantidad=10,
            correo_proveedor='ventas@papel.cl',
        )

    def ruta_detalle(self, producto=None):
        pk = (producto or self.de_ana).pk
        return f'{RUTA_PRODUCTOS}{pk}/'

    def json_post(self, ruta, datos, token_key=None):
        headers = cabecera_token(token_key) if token_key else {}
        return self.client.post(
            ruta,
            data=json.dumps(datos),
            content_type='application/json',
            headers=headers,
        )

    def json_patch(self, ruta, datos, token_key=None):
        headers = cabecera_token(token_key) if token_key else {}
        return self.client.patch(
            ruta,
            data=json.dumps(datos),
            content_type='application/json',
            headers=headers,
        )

    def json_get(self, ruta, token_key=None):
        headers = cabecera_token(token_key) if token_key else {}
        return self.client.get(ruta, headers=headers)

    def json_delete(self, ruta, token_key=None):
        headers = cabecera_token(token_key) if token_key else {}
        return self.client.delete(ruta, headers=headers)

    def test_crear_producto_valido(self):
        r = self.json_post(RUTA_PRODUCTOS, DATOS_VALIDOS, self.token_ana.key)
        self.assertEqual(r.status_code, 201)
        cuerpo = r.json()
        self.assertEqual(cuerpo['propietario'], 'ana')
        self.assertEqual(cuerpo['nombre'], DATOS_VALIDOS['nombre'])
        self.assertEqual(cuerpo['cantidad'], DATOS_VALIDOS['cantidad'])

        guardado = Producto.objects.get(pk=cuerpo['id'])
        self.assertEqual(guardado.propietario, self.ana)
        self.assertEqual(guardado.categoria, DATOS_VALIDOS['categoria'])
        self.assertEqual(guardado.correo_proveedor, DATOS_VALIDOS['correo_proveedor'])

    def test_entrada_invalida_no_modifica_datos(self):
        total_inicial = Producto.objects.count()

        # Creación con cantidad fuera de rango (10000 > 9999): 400 y sin filas nuevas.
        r_crear = self.json_post(
            RUTA_PRODUCTOS,
            {**DATOS_VALIDOS, 'cantidad': 10000},
            self.token_ana.key,
        )
        self.assertEqual(r_crear.status_code, 400)
        self.assertIn('cantidad', r_crear.json())
        self.assertEqual(Producto.objects.count(), total_inicial)

        # PATCH inválido sobre registro existente: 400 y el registro no cambia.
        r_patch = self.json_patch(
            self.ruta_detalle(),
            {'nombre': 'Cambio inválido', 'cantidad': 10000},
            self.token_ana.key,
        )
        self.assertEqual(r_patch.status_code, 400)
        self.assertIn('cantidad', r_patch.json())

        self.de_ana.refresh_from_db()
        self.assertEqual(self.de_ana.nombre, 'Resma carta')
        self.assertEqual(self.de_ana.cantidad, 10)

    def test_sin_autenticacion_se_rechaza(self):
        token_falso = secrets.token_hex(20)
        url_detalle = self.ruta_detalle()

        for etiqueta, token in [('sin_token', None), ('token_falso', token_falso)]:
            with self.subTest(caso=etiqueta):
                self.assertEqual(self.json_get(RUTA_PRODUCTOS, token).status_code, 401)
                self.assertEqual(self.json_get(url_detalle, token).status_code, 401)
                self.assertEqual(self.json_post(RUTA_PRODUCTOS, DATOS_VALIDOS, token).status_code, 401)
                self.assertEqual(self.json_patch(url_detalle, {'nombre': 'X'}, token).status_code, 401)
                self.assertEqual(self.json_delete(url_detalle, token).status_code, 401)

        self.assertEqual(Producto.objects.count(), 1)
        self.de_ana.refresh_from_db()
        self.assertEqual(self.de_ana.nombre, 'Resma carta')
        self.assertEqual(self.de_ana.cantidad, 10)

    def test_usuario_sin_permiso_no_modifica_ajeno(self):
        url_detalle = self.ruta_detalle()

        # En el listado de beto no aparece el producto de ana.
        r_lista = self.json_get(RUTA_PRODUCTOS, self.token_beto.key)
        self.assertEqual(r_lista.status_code, 200)
        self.assertEqual(r_lista.json()['count'], 0)

        # GET, PATCH y DELETE sobre el recurso de ana responden 404.
        self.assertEqual(self.json_get(url_detalle, self.token_beto.key).status_code, 404)
        self.assertEqual(
            self.json_patch(url_detalle, {'nombre': 'Alterado por beto'}, self.token_beto.key).status_code,
            404,
        )
        self.assertEqual(self.json_delete(url_detalle, self.token_beto.key).status_code, 404)

        self.assertTrue(Producto.objects.filter(pk=self.de_ana.pk).exists())
        self.de_ana.refresh_from_db()
        self.assertEqual(self.de_ana.nombre, 'Resma carta')
        self.assertEqual(self.de_ana.propietario, self.ana)

    def test_supervisora_lee_ajeno_enmascarado_y_recibe_403_al_modificar(self):
        url_detalle = self.ruta_detalle()

        r_get = self.json_get(url_detalle, self.token_sofia.key)
        self.assertEqual(r_get.status_code, 200)
        datos = r_get.json()
        self.assertEqual(datos['nombre'], 'Resma carta')
        self.assertEqual(datos['correo_proveedor'], 'v***@papel.cl')
        self.assertNotIn('ventas@papel.cl', r_get.content.decode())

        r_patch = self.json_patch(url_detalle, {'cantidad': 99}, self.token_sofia.key)
        self.assertEqual(r_patch.status_code, 403)

        r_delete = self.json_delete(url_detalle, self.token_sofia.key)
        self.assertEqual(r_delete.status_code, 403)

        self.de_ana.refresh_from_db()
        self.assertEqual(self.de_ana.cantidad, 10)
        self.assertTrue(Producto.objects.filter(pk=self.de_ana.pk).exists())

    def test_enviar_propietario_al_crear_se_ignora(self):
        r = self.json_post(
            RUTA_PRODUCTOS,
            {**DATOS_VALIDOS, 'propietario': 'ana'},
            self.token_beto.key,
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['propietario'], 'beto')
        creado = Producto.objects.get(pk=r.json()['id'])
        self.assertEqual(creado.propietario, self.beto)


class TokenApiTests(TestCase):
    """Pruebas de emisión, rechazo y revocación de tokens en /api/token/."""

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.ana, self.clave_ana = crear_usuario('ana')

    def test_credenciales_invalidas_dan_401(self):
        clave_erronea = secrets.token_urlsafe(16)
        r = self.client.post(
            RUTA_TOKEN,
            data=json.dumps({'username': 'ana', 'password': clave_erronea}),
            content_type='application/json',
        )
        self.assertEqual(r.status_code, 401)
        self.assertNotIn('token', r.json())
        self.assertFalse(Token.objects.filter(user=self.ana).exists())

    def test_token_revocado_deja_de_servir(self):
        r_login = self.client.post(
            RUTA_TOKEN,
            data=json.dumps({'username': 'ana', 'password': self.clave_ana}),
            content_type='application/json',
        )
        self.assertEqual(r_login.status_code, 200)
        token_key = r_login.json()['token']

        # El token recién emitido permite consultar la API.
        r_antes = self.client.get(RUTA_PRODUCTOS, headers=cabecera_token(token_key))
        self.assertEqual(r_antes.status_code, 200)

        # Al cerrar sesión (DELETE /api/token/), el token se elimina en el servidor.
        r_logout = self.client.delete(RUTA_TOKEN, headers=cabecera_token(token_key))
        self.assertEqual(r_logout.status_code, 204)
        self.assertFalse(Token.objects.filter(user=self.ana).exists())

        # Reutilizar el token revocado responde 401.
        r_despues = self.client.get(RUTA_PRODUCTOS, headers=cabecera_token(token_key))
        self.assertEqual(r_despues.status_code, 401)
