from rest_framework.routers import DefaultRouter
from .views import FixedAssetViewSet, DepreciationEntryViewSet

router = DefaultRouter()
router.register('fixed-assets', FixedAssetViewSet, basename='fixed-asset')
router.register('depreciations', DepreciationEntryViewSet, basename='depreciation')
urlpatterns = router.urls
