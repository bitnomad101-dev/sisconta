from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from .models import Company, Currency, ExchangeRate
from .serializers import CompanySerializer, CurrencySerializer, ExchangeRateSerializer


class CurrencyViewSet(viewsets.ModelViewSet):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]


class ExchangeRateViewSet(viewsets.ModelViewSet):
    serializer_class = ExchangeRateSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        qs = ExchangeRate.objects.select_related('currency').all()
        currency = self.request.query_params.get('currency')
        if currency:
            qs = qs.filter(currency__code=currency)
        return qs


class CompanyViewSet(viewsets.ModelViewSet):
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Company.objects.all()
        return Company.objects.filter(memberships__user=user).distinct()

    def _require_admin(self, company):
        user = self.request.user
        if user.is_superuser:
            return
        if not company.memberships.filter(user=user, role='admin').exists():
            raise PermissionDenied('Se requiere rol de administrador de la empresa.')

    def perform_create(self, serializer):
        if not self.request.user.is_superuser:
            raise PermissionDenied('Solo un superusuario puede crear empresas.')
        serializer.save()

    def perform_update(self, serializer):
        self._require_admin(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        if not self.request.user.is_superuser:
            raise PermissionDenied('Solo un superusuario puede eliminar empresas.')
        super().perform_destroy(instance)


from datetime import date
from decimal import Decimal
from django.db.models import Sum, Q, F
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def dashboard(request):
    from apps.accounting.views import get_company
    from apps.accounting.models import JournalLine
    from apps.billing.models import Invoice
    from apps.inventory.models import Stock
    from apps.taxes.services import monthly_sales_summary

    company = get_company(request)
    if not company:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    today = timezone.localdate()
    year_start = date(today.year, 1, 1)
    month_start = today.replace(day=1)

    def invoice_sum(kind, start=None, statuses=('ISSUED', 'PAID', 'PARTIAL')):
        qs = Invoice.objects.filter(company=company, invoice_type=kind, status__in=statuses)
        if start:
            qs = qs.filter(date__gte=start)
        return qs.aggregate(total=Sum(F('total') * F('exchange_rate')))['total'] or Decimal('0')

    receivables = Invoice.objects.filter(company=company, invoice_type='SALE', status__in=['ISSUED', 'PARTIAL']).aggregate(
        total=Sum(F('total') * F('exchange_rate')), paid=Sum(F('amount_paid') * F('exchange_rate')))
    payables = Invoice.objects.filter(company=company, invoice_type='PURCHASE', status__in=['ISSUED', 'PARTIAL']).aggregate(
        total=Sum(F('total') * F('exchange_rate')), paid=Sum(F('amount_paid') * F('exchange_rate')))
    recv = (receivables['total'] or Decimal('0')) - (receivables['paid'] or Decimal('0'))
    pay = (payables['total'] or Decimal('0')) - (payables['paid'] or Decimal('0'))

    cash_codes = ['101', '101.01', '101.02', '109', '109.01', '109.02']
    cash = JournalLine.objects.filter(
        entry__company=company, entry__status='POSTED', account__code__in=cash_codes
    ).aggregate(d=Sum('debit_cup'), c=Sum('credit_cup'))
    cash_balance = (cash['d'] or Decimal('0')) - (cash['c'] or Decimal('0'))

    inventory_value = sum((s.quantity * s.average_cost for s in Stock.objects.filter(product__company=company)), Decimal('0'))

    # Serie mensual de ingresos y gastos (últimos 6 meses)
    series = []
    for i in range(5, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        start = date(y, m, 1)
        end = date(y + (1 if m == 12 else 0), 1 if m == 12 else m + 1, 1)
        agg = JournalLine.objects.filter(
            entry__company=company, entry__status='POSTED',
            entry__date__gte=start, entry__date__lt=end,
        ).aggregate(d=Sum('debit_cup'), c=Sum('credit_cup'))
        inc = JournalLine.objects.filter(
            entry__company=company, entry__status='POSTED', account__account_type='INCOME',
            entry__date__gte=start, entry__date__lt=end,
        ).aggregate(d=Sum('debit_cup'), c=Sum('credit_cup'))
        exp = JournalLine.objects.filter(
            entry__company=company, entry__status='POSTED', account__account_type__in=['EXPENSE', 'COST'],
            entry__date__gte=start, entry__date__lt=end,
        ).aggregate(d=Sum('debit_cup'), c=Sum('credit_cup'))
        series.append({
            'month': f'{y}-{m:02d}',
            'income': float((inc['c'] or Decimal('0')) - (inc['d'] or Decimal('0'))),
            'expense': float((exp['d'] or Decimal('0')) - (exp['c'] or Decimal('0'))),
        })

    recent = Invoice.objects.filter(company=company).select_related('contact', 'currency').order_by('-date', '-id')[:6]
    recent_data = [{
        'id': inv.id, 'number': inv.number, 'contact': inv.contact.name, 'date': inv.date,
        'total': str(inv.total), 'currency': inv.currency.code,
        'total_cup': str((inv.total * inv.exchange_rate).quantize(Decimal('0.01'))),
        'status': inv.status, 'type': inv.invoice_type,
    } for inv in recent]

    rates = []
    for cur in Currency.objects.filter(active=True).exclude(code='CUP'):
        r = cur.rates.order_by('-date').first()
        if r:
            rates.append({'code': cur.code, 'rate': str(r.rate), 'date': str(r.date), 'source': r.source})

    taxes = monthly_sales_summary(company, month_start, today)
    tax_total = sum((r['tax_amount'] or Decimal('0')) for r in taxes)

    return Response({
        'company': {'id': company.id, 'name': company.name, 'code': company.code},
        'kpis': {
            'sales_year': str(invoice_sum('SALE', year_start)),
            'sales_month': str(invoice_sum('SALE', month_start)),
            'purchases_month': str(invoice_sum('PURCHASE', month_start)),
            'receivables': str(recv),
            'payables': str(pay),
            'cash': str(cash_balance),
            'inventory_value': str(inventory_value),
            'tax_month': str(tax_total),
        },
        'series': series,
        'recent_invoices': recent_data,
        'rates': rates,
        'alerts': {
            'overdue_invoices': Invoice.objects.filter(
                company=company, invoice_type='SALE', status__in=['ISSUED', 'PARTIAL'],
                due_date__lt=today).count(),
            'low_stock': Stock.objects.filter(
                product__company=company, product__min_stock__gt=0,
                quantity__lte=F('product__min_stock')).count(),
        },
    })
