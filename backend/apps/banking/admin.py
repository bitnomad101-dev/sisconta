from django.contrib import admin
from .models import BankAccount, BankTransaction, Reconciliation

admin.site.register(BankAccount)
admin.site.register(BankTransaction)
admin.site.register(Reconciliation)
