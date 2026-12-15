from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from apps.core.models import Company, CompanyMembership

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Credenciales inválidas.')
        if not user.is_active:
            raise serializers.ValidationError('Usuario inactivo.')
        data['user'] = user
        return data


class UserSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    is_superuser = serializers.BooleanField()
    companies = serializers.SerializerMethodField()

    def get_companies(self, user):
        return [{'id': m.company_id, 'name': m.company.name, 'role': m.role}
                for m in user.memberships.select_related('company')]


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=8)

class ManagedUserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    membership_id = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'is_superuser', 'role', 'membership_id']
        read_only_fields = ['id', 'is_superuser']

    def _membership(self, obj):
        company_id = self.context.get('company_id')
        if not company_id:
            return None
        # annotate/cache in view if needed; simple lookup is fine for small lists
        return obj.memberships.filter(company_id=company_id).first()

    def get_role(self, obj):
        m = self._membership(obj)
        return m.role if m else None

    def get_membership_id(self, obj):
        m = self._membership(obj)
        return m.id if m else None


class UserCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True, default='')
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')
    password = serializers.CharField(min_length=8, write_only=True)
    role = serializers.ChoiceField(choices=CompanyMembership.ROLE_CHOICES, default='viewer')
    company = serializers.IntegerField()

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('Ya existe un usuario con ese nombre.')
        return value

    def validate_company(self, value):
        if not Company.objects.filter(pk=value).exists():
            raise serializers.ValidationError('Empresa no válida.')
        return value


class UserUpdateSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    role = serializers.ChoiceField(choices=CompanyMembership.ROLE_CHOICES, required=False)
    company = serializers.IntegerField(required=False)


class AdminResetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=8)

