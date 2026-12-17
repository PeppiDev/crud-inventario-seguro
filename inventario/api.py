"""API JSON del inventario (Evaluación 4).

Autenticación: cabecera "Authorization: Token <token>". Reglas de acceso, las
mismas del CRUD web:
- Sin token válido: 401.
- Operador: solo sus productos; uno ajeno da 404 para no confirmar que existe.
- Supervisor (inventario.ver_todos): consulta todos, con el correo ajeno
  enmascarado. Como ya puede verlos, intentar modificarlos da 403.
"""
from django.contrib.auth import authenticate
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import SAFE_METHODS, AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import Producto


class CredencialesSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class IntentosPorCuenta(SimpleRateThrottle):
    """Limita los intentos de login por nombre de usuario (riesgo S-1 de la Eval 3).

    No se usa la IP: detrás de un proxy llega en una cabecera que el cliente puede alterar.
    """
    scope = 'token'

    def get_cache_key(self, request, view):
        if request.method != 'POST' or not isinstance(request.data, dict):
            return None
        usuario = str(request.data.get('username', ''))[:150].strip().lower()
        return self.cache_format % {'scope': self.scope, 'ident': usuario.encode().hex()}


@method_decorator(never_cache, name='dispatch')
class TokenView(APIView):
    """POST entrega el token; DELETE lo revoca."""
    throttle_classes = [IntentosPorCuenta]

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'POST' else [IsAuthenticated()]

    def post(self, request):
        datos = CredencialesSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        usuario = authenticate(request, **datos.validated_data)
        if usuario is None:
            # Mismo mensaje si el usuario no existe o la contraseña es incorrecta.
            raise AuthenticationFailed('Credenciales inválidas.')
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response({'token': token.key})

    def delete(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductoSerializer(serializers.ModelSerializer):
    # Solo lectura: el dueño sale del token, nunca de los datos enviados.
    propietario = serializers.CharField(source='propietario.username', read_only=True)

    class Meta:
        model = Producto
        fields = ['id', 'nombre', 'categoria', 'cantidad', 'correo_proveedor',
                  'propietario', 'creado', 'actualizado']

    def to_representation(self, producto):
        datos = super().to_representation(producto)
        if producto.propietario_id != self.context['request'].user.pk:
            datos['correo_proveedor'] = producto.correo_enmascarado()
        return datos


class SoloPropietarioModifica(BasePermission):
    message = 'Solo el propietario puede modificar este producto.'

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.propietario_id == request.user.pk


@method_decorator(never_cache, name='dispatch')
class ProductoViewSet(viewsets.ModelViewSet):
    serializer_class = ProductoSerializer
    permission_classes = [IsAuthenticated, SoloPropietarioModifica]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return Producto.objects.select_related('propietario').visibles_para(self.request.user)

    def perform_create(self, serializer):
        serializer.save(propietario=self.request.user)
