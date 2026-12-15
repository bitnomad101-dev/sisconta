from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Sum, Q
from django.utils import timezone
from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from .models import Invoice, Payment
from .serializers import (InvoiceReadSerializer, InvoiceWriteSerializer,
                          PaymentReadSerializer, PaymentWriteSerializer)
from apps.accounting.views import get_company


class InvoiceViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    # Los documentos emitidos no se editan ni eliminan: se anulan y se crea
    # un documento nuevo para preservar la trazabilidad contable.
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        if not c:
            return Invoice.objects.none()
        qs = Invoice.objects.filter(company=c).select_related('contact', 'currency', 'journal_entry').prefetch_related('lines__product', 'lines__tax')
        itype = self.request.query_params.get('type')
        if itype:
            qs = qs.filter(invoice_type=itype)
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        q = self.request.query_params.get('q')
        if q:
            qs = qs.filter(Q(number__icontains=q) | Q(contact__name__icontains=q))
        return qs

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return InvoiceWriteSerializer
        return InvoiceReadSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['company'] = get_company(self.request)
        return ctx

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invoice = ser.save()
        return Response(InvoiceReadSerializer(invoice).data, status=status.HTTP_201_CREATED)


class PaymentViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return Payment.objects.filter(company=c).select_related('invoice', 'currency') if c else Payment.objects.none()

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return PaymentWriteSerializer
        return PaymentReadSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['company'] = get_company(self.request)
        return ctx

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        payment = ser.save()
        return Response(PaymentReadSerializer(payment).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def aging(request):
    c = get_company(request)
    if not c:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    kind = request.query_params.get('type', 'SALE')
    as_of = request.query_params.get('as_of')
    as_of = date.fromisoformat(as_of) if as_of else timezone.localdate()
    qs = Invoice.objects.filter(company=c, invoice_type=kind, status__in=['ISSUED', 'PARTIAL']).select_related('contact', 'currency')
    buckets = {'current': Decimal('0'), '1_30': Decimal('0'), '31_60': Decimal('0'), '61_90': Decimal('0'), 'over_90': Decimal('0')}
    rows = []
    for inv in qs:
        days = (as_of - (inv.due_date or inv.date)).days
        if days <= 0:
            bucket = 'current'
        elif days <= 30:
            bucket = '1_30'
        elif days <= 60:
            bucket = '31_60'
        elif days <= 90:
            bucket = '61_90'
        else:
            bucket = 'over_90'
        balance_cup = (inv.balance * inv.exchange_rate).quantize(Decimal('0.01'))
        rows.append({'invoice': inv.number, 'contact': inv.contact.name, 'date': inv.date,
                     'due_date': inv.due_date, 'total': inv.total, 'paid': inv.amount_paid,
                     'balance': inv.balance, 'currency': inv.currency.code,
                     'exchange_rate': inv.exchange_rate, 'balance_cup': balance_cup,
                     'days': days, 'bucket': bucket})
        buckets[bucket] += balance_cup
    return Response({'as_of': as_of, 'type': kind, 'rows': rows, 'buckets': buckets,
                     'total': sum(buckets.values())})
