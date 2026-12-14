from rest_framework.routers import DefaultRouter
from .views import CryptoWalletViewSet, CryptoTransactionViewSet

router = DefaultRouter()
router.register('wallets', CryptoWalletViewSet, basename='crypto-wallet')
router.register('transactions', CryptoTransactionViewSet, basename='crypto-transaction')
urlpatterns = router.urls
