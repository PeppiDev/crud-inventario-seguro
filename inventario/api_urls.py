from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .api import ProductoViewSet, TokenView

router = SimpleRouter()
router.register('productos', ProductoViewSet, basename='api-producto')

urlpatterns = [
    path('token/', TokenView.as_view(), name='api-token'),
    path('', include(router.urls)),
]
