"""Crea las cuentas iniciales del despliegue con contraseñas tomadas del entorno.

Render Free no tiene consola, por eso se ejecuta desde build.sh. Solo crea las
cuentas cuya variable está definida y que todavía no existen; nunca cambia una
contraseña. Después de confirmar el acceso, las variables se borran de Render.
"""
import os

from django.contrib.auth.models import Permission, User
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand

CUENTAS = {
    'admin': 'BOOTSTRAP_ADMIN_PASSWORD',
    'ana': 'BOOTSTRAP_ANA_PASSWORD',
    'beto': 'BOOTSTRAP_BETO_PASSWORD',
    'sofia': 'BOOTSTRAP_SOFIA_PASSWORD',
}


class Command(BaseCommand):
    help = 'Crea admin, ana, beto y sofia si su variable BOOTSTRAP_*_PASSWORD está definida.'

    def handle(self, *args, **options):
        for nombre, variable in CUENTAS.items():
            clave = os.getenv(variable)
            if not clave:
                continue
            if User.objects.filter(username=nombre).exists():
                self.stdout.write(f'{nombre}: ya existe, sin cambios')
                continue
            validate_password(clave, User(username=nombre))
            if nombre == 'admin':
                User.objects.create_superuser(nombre, password=clave)
            else:
                usuario = User.objects.create_user(nombre, password=clave)
                if nombre == 'sofia':
                    usuario.user_permissions.add(Permission.objects.get(
                        codename='ver_todos', content_type__app_label='inventario'))
            self.stdout.write(f'{nombre}: creada')
