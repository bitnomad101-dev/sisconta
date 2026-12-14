from rest_framework.routers import DefaultRouter
from .views import CompanyViewSet, CurrencyViewSet, ExchangeRateViewSet, dashboard
from django.urls import path

router = DefaultRouter()
router.register('companies', CompanyViewSet, basename='company')
router.register('currencies', CurrencyViewSet, basename='currency')
router.register('exchange-rates', ExchangeRateViewSet, basename='exchange-rate')

urlpatterns = router.urls + [path('dashboard/', dashboard)]
