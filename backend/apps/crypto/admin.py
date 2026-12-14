from django.contrib import admin
from .models import CryptoWallet, CryptoTransaction

admin.site.register(CryptoWallet)
admin.site.register(CryptoTransaction)
