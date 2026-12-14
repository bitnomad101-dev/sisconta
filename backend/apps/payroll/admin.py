from django.contrib import admin
from .models import Employee, Payroll, PayrollLine


class PayrollLineInline(admin.TabularInline):
    model = PayrollLine
    extra = 0


@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):
    list_display = ('number', 'month', 'year', 'status', 'net_total')
    inlines = [PayrollLineInline]


admin.site.register(Employee)
