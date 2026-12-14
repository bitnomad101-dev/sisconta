from rest_framework import serializers
from .models import Warehouse, Product, Stock, InventoryMovement


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = '__all__'
        read_only_fields = ['company']


class ProductSerializer(serializers.ModelSerializer):
    stock_quantity = serializers.DecimalField(source='stock.quantity', max_digits=18, decimal_places=4, read_only=True)
    stock_cost = serializers.DecimalField(source='stock.average_cost', max_digits=18, decimal_places=4, read_only=True)
    tax_rate = serializers.DecimalField(source='default_tax.rate', max_digits=7, decimal_places=4, read_only=True)

    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ['company']


class StockSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_code = serializers.CharField(source='product.code', read_only=True)

    class Meta:
        model = Stock
        fields = ['id', 'product', 'product_name', 'product_code', 'quantity', 'average_cost', 'updated_at']


class MovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = InventoryMovement
        fields = '__all__'
        read_only_fields = ['company', 'unit_cost', 'total_cost', 'journal_entry']
