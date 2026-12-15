from decimal import Decimal
from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import FixedAsset, DepreciationEntry
from .serializers import FixedAssetSerializer, DepreciationEntrySerializer
from .services import depreciate_asset, dispose_asset
from apps.accounting.views import get_company


class FixedAssetViewSet(viewsets.ModelViewSet):
    serializer_class = FixedAssetSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    # Un activo con depreciaciones o baja no se elimina; se conserva para auditoría.
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return FixedAsset.objects.filter(company=c) if c else FixedAsset.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))

    @action(detail=True, methods=['post'])
    def depreciate(self, request, pk=None):
        asset = self.get_object()
        dep = depreciate_asset(asset, int(request.data['year']), int(request.data['month']),
                               request.data['date'], request.user)
        return Response(DepreciationEntrySerializer(dep).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def dispose(self, request, pk=None):
        asset = self.get_object()
        entry = dispose_asset(asset, request.data['date'], Decimal(str(request.data.get('proceeds', 0))),
                              user=request.user, reason=request.data.get('reason', ''))
        return Response({'journal_entry': entry.id, 'status': asset.status})


class DepreciationEntryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DepreciationEntrySerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return DepreciationEntry.objects.filter(company=c) if c else DepreciationEntry.objects.none()
