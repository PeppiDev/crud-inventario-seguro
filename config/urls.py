from django.contrib import admin
from django.urls import include, path

from .salud import healthz

urlpatterns = [
    path('admin/', admin.site.urls),
    path('cuentas/', include('django.contrib.auth.urls')),
    path('healthz/', healthz, name='healthz'),
    path('api/', include('inventario.api_urls')),
    path('', include('inventario.urls')),
]
