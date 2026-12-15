from django.contrib.auth import get_user_model, update_session_auth_hash
from rest_framework import permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounting.views import get_company
from apps.core.models import Company, CompanyMembership
from .models import UserProfile
from .permissions import CompanyRolePermission
from .serializers import (
    AdminResetPasswordSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    ManagedUserSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)

User = get_user_model()


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login(request):
    ser = LoginSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    user = ser.validated_data['user']
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key, 'user': UserSerializer(user).data})


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({'detail': 'Sesión cerrada.'})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def me(request):
    return Response(UserSerializer(request.user).data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def change_password(request):
    ser = ChangePasswordSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    if not request.user.check_password(ser.validated_data['old_password']):
        return Response({'detail': 'Contraseña actual incorrecta.'}, status=400)
    request.user.set_password(ser.validated_data['new_password'])
    request.user.save()
    update_session_auth_hash(request, request.user)
    return Response({'detail': 'Contraseña actualizada.'})


class UserManagementViewSet(viewsets.ModelViewSet):
    """Gestion de usuarios por empresa. Solo administradores/superusuario."""
    serializer_class = ManagedUserSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    required_role = 'admin'
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        company = get_company(self.request)
        if not company:
            return User.objects.none()
        return User.objects.filter(memberships__company=company).distinct().order_by('username')

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ('partial_update', 'update'):
            return UserUpdateSerializer
        return ManagedUserSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        company = get_company(self.request)
        ctx['company_id'] = company.id if company else None
        return ctx

    def create(self, request, *args, **kwargs):
        ser = UserCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        company = Company.objects.filter(pk=data['company']).first()
        if not company:
            return Response({'detail': 'Empresa no valida.'}, status=400)
        if not request.user.is_superuser and not request.user.memberships.filter(company=company, role='admin').exists():
            raise PermissionDenied('Se requiere rol de administrador de la empresa.')
        user = User.objects.create_user(
            username=data['username'],
            email=data.get('email', ''),
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
        )
        CompanyMembership.objects.create(user=user, company=company, role=data['role'])
        return Response(ManagedUserSerializer(user, context={'company_id': company.id}).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        user = self.get_object()
        company = get_company(request)
        if not company:
            return Response({'detail': 'Empresa no especificada.'}, status=400)
        if not request.user.is_superuser and not request.user.memberships.filter(company=company, role='admin').exists():
            raise PermissionDenied('Se requiere rol de administrador de la empresa.')
        ser = UserUpdateSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        for field in ('email', 'first_name', 'last_name', 'is_active'):
            if field in data:
                setattr(user, field, data[field])
        user.save()
        if 'role' in data:
            CompanyMembership.objects.update_or_create(
                user=user, company=company, defaults={'role': data['role']})
        return Response(ManagedUserSerializer(user, context={'company_id': company.id}).data)

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        user = self.get_object()
        company = get_company(request)
        if not company:
            return Response({'detail': 'Empresa no especificada.'}, status=400)
        if not request.user.is_superuser and not request.user.memberships.filter(company=company, role='admin').exists():
            raise PermissionDenied('Se requiere rol de administrador de la empresa.')
        ser = AdminResetPasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user.set_password(ser.validated_data['new_password'])
        user.save()
        return Response({'detail': 'Contrasena actualizada.'})
