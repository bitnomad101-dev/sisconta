from django.contrib import admin
from .models import Invoice, InvoiceLine, Payment


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('number', 'invoice_type', 'contact', 'date', 'total', 'status')
    list_filter = ('invoice_type', 'status')
    inlines = [InvoiceLineInline]


admin.site.register(Payment)
