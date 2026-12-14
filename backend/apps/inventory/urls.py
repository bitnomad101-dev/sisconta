from rest_framework.routers import DefaultRouter
from .views import WarehouseViewSet, ProductViewSet, StockViewSet, MovementViewSet

router = DefaultRouter()
router.register('warehouses', WarehouseViewSet, basename='warehouse')
router.register('products', ProductViewSet, basename='product')
router.register('stock', StockViewSet, basename='stock')
router.register('movements', MovementViewSet, basename='movement')
urlpatterns = router.urls
