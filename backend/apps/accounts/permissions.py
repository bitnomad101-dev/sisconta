from rest_framework import permissions


class CompanyRolePermission(permissions.BasePermission):
    """Permiso por rol dentro de la empresa activa.

    - superusuario: acceso total
    - admin/accountant: lectura y escritura
    - viewer: solo lectura
    - required_role='admin': solo administradores de empresa (o superusuario)
    """

    message = 'No tiene permisos para realizar esta acción en la empresa seleccionada.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True

        required = getattr(view, 'required_role', None)
        company_id = self._company_id(request)

        if required == 'admin':
            return self._has_role(user, company_id, {'admin'})

        if request.method in permissions.SAFE_METHODS:
            return self._is_member(user, company_id)

        # Escritura en módulos de negocio: admin o contador.
        return self._has_role(user, company_id, {'admin', 'accountant'})

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True

        company_id = getattr(obj, 'company_id', None)
        required = getattr(view, 'required_role', None)
        if required == 'admin':
            return self._has_role(user, company_id, {'admin'})
        if request.method in permissions.SAFE_METHODS:
            return self._is_member(user, company_id)
        return self._has_role(user, company_id, {'admin', 'accountant'})

    def _company_id(self, request):
        # query param, body, or view kwargs
        cid = request.query_params.get('company')
        if cid:
            return cid
        data = getattr(request, 'data', None)
        if isinstance(data, dict):
            return data.get('company') or data.get('company_id')
        return None

    def _is_member(self, user, company_id):
        qs = user.memberships.all()
        if company_id:
            return qs.filter(company_id=company_id).exists()
        return qs.exists()

    def _has_role(self, user, company_id, roles):
        qs = user.memberships.filter(role__in=roles)
        if company_id:
            return qs.filter(company_id=company_id).exists()
        # Sin empresa explícita, exigir que tenga el rol en alguna empresa.
        return qs.exists()
