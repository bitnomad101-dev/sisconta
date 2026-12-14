from rest_framework.routers import DefaultRouter
from .views import BankAccountViewSet, BankTransactionViewSet, ReconciliationViewSet

router = DefaultRouter()
router.register('accounts', BankAccountViewSet, basename='bank-account')
router.register('transactions', BankTransactionViewSet, basename='bank-transaction')
router.register('reconciliations', ReconciliationViewSet, basename='reconciliation')
urlpatterns = router.urls
