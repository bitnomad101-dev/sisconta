from django.contrib import admin
from django.urls import path, include

api_patterns = [
    path('auth/', include('apps.accounts.urls')),
    path('', include('apps.core.urls')),
    path('accounting/', include('apps.accounting.urls')),
    path('contacts/', include('apps.contacts.urls')),
    path('billing/', include('apps.billing.urls')),
    path('inventory/', include('apps.inventory.urls')),
    path('taxes/', include('apps.taxes.urls')),
    path('banking/', include('apps.banking.urls')),
    path('payroll/', include('apps.payroll.urls')),
    path('assets/', include('apps.assets.urls')),
    path('crypto/', include('apps.crypto.urls')),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include(api_patterns)),
    # Alias sin versión para compatibilidad
    path('api/', include(api_patterns)),
]
