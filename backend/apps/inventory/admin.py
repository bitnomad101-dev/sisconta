from django.contrib import admin
from .models import Warehouse, Product, Stock, InventoryMovement

admin.site.register(Warehouse)
admin.site.register(Product)
admin.site.register(Stock)
admin.site.register(InventoryMovement)
