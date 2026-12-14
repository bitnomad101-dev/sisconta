from django.contrib import admin
from .models import Company, CompanyMembership, Currency, ExchangeRate

admin.site.register(Company)
admin.site.register(CompanyMembership)
admin.site.register(Currency)
admin.site.register(ExchangeRate)
