from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Warehouse, Product, Stock, InventoryMovement
from .serializers import WarehouseSerializer, ProductSerializer, StockSerializer, MovementSerializer
from .services import register_movement
from apps.accounting.views import get_company


class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return Warehouse.objects.filter(company=c) if c else Warehouse.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        if not c:
            return Product.objects.none()
        qs = Product.objects.filter(company=c).select_related('stock', 'default_tax')
        q = self.request.query_params.get('q')
        if q:
            from django.db.models import Q
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q))
        return qs

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class StockViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StockSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return Stock.objects.filter(product__company=c) if c else Stock.objects.none()


class MovementViewSet(viewsets.ModelViewSet):
    serializer_class = MovementSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return InventoryMovement.objects.filter(company=c).select_related('product', 'warehouse') if c else InventoryMovement.objects.none()

    def create(self, request, *args, **kwargs):
        c = get_company(request)
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        mv = register_movement(c, data['product'], data['warehouse'], data['movement_type'],
                               data['quantity'], data['date'], unit_cost=request.data.get('unit_cost'),
                               reference=data.get('reference', ''))
        return Response(self.get_serializer(mv).data, status=status.HTTP_201_CREATED)
