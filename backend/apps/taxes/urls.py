from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import TaxViewSet, TaxScaleViewSet, TaxDeclarationViewSet, tax_summary, payroll_tax_preview

router = DefaultRouter()
router.register('taxes', TaxViewSet, basename='tax')
router.register('scales', TaxScaleViewSet, basename='scale')
router.register('declarations', TaxDeclarationViewSet, basename='declaration')
urlpatterns = router.urls + [
    path('summary/', tax_summary),
    path('payroll-preview/', payroll_tax_preview),
]
