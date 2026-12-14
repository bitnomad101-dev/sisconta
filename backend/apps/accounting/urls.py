from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (AccountViewSet, FiscalYearViewSet, JournalEntryViewSet,
                    trial_balance, ledger, income_statement, balance_sheet)

router = DefaultRouter()
router.register('accounts', AccountViewSet, basename='account')
router.register('fiscal-years', FiscalYearViewSet, basename='fiscal-year')
router.register('entries', JournalEntryViewSet, basename='entry')

urlpatterns = router.urls + [
    path('reports/trial-balance/', trial_balance),
    path('reports/ledger/<int:account_id>/', ledger),
    path('reports/income-statement/', income_statement),
    path('reports/balance-sheet/', balance_sheet),
]
