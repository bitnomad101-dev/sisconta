from datetime import date
from decimal import Decimal
from django.db.models import Q
from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from .models import Tax, TaxScale, TaxDeclaration
from .serializers import TaxSerializer, TaxScaleSerializer, TaxDeclarationSerializer
from .services import (monthly_sales_summary, calculate_iip, calculate_special_ss,
                       file_declaration, pay_declaration)
from apps.accounting.views import get_company


class TaxViewSet(viewsets.ModelViewSet):
    serializer_class = TaxSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return Tax.objects.filter(Q(company=c) | Q(company__isnull=True)) if c else Tax.objects.filter(company__isnull=True)

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class TaxScaleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TaxScaleSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return TaxScale.objects.filter(Q(company=c) | Q(company__isnull=True)).prefetch_related('brackets')


class TaxDeclarationViewSet(viewsets.ModelViewSet):
    serializer_class = TaxDeclarationSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return TaxDeclaration.objects.filter(company=c).select_related('tax') if c else TaxDeclaration.objects.none()

    def perform_create(self, serializer):
        company = get_company(self.request)
        tax = serializer.validated_data.get('tax')
        if tax and tax.company_id not in (None, company.id if company else None):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'tax': 'Impuesto no válido para la empresa.'})
        serializer.save(company=company)

    @action(detail=True, methods=['post'])
    def file(self, request, pk=None):
        declaration = file_declaration(self.get_object(), user=request.user)
        return Response(self.get_serializer(declaration).data)

    @action(detail=True, methods=['post'])
    def pay(self, request, pk=None):
        from apps.banking.models import BankAccount
        bank_account = None
        bank_account_id = request.data.get('bank_account')
        if bank_account_id:
            bank_account = BankAccount.objects.filter(
                id=bank_account_id, company=get_company(request)).first()
        declaration = pay_declaration(
            self.get_object(),
            date=request.data.get('date') or None,
            bank_account=bank_account,
            user=request.user,
        )
        return Response(self.get_serializer(declaration).data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def tax_summary(request):
    c = get_company(request)
    if not c:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    start = request.query_params.get('start')
    end = request.query_params.get('end')
    if not start or not end:
        today = date.today()
        start = today.replace(day=1)
        end = today
    rows = monthly_sales_summary(c, start, end)
    return Response({
        'start': start, 'end': end,
        'sales_taxes': rows,
        'total_sales_tax': sum((r['tax_amount'] or Decimal('0')) for r in rows),
    })


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def payroll_tax_preview(request):
    c = get_company(request)
    income = Decimal(request.query_params.get('income', '0'))
    return Response({
        'income': income,
        'iip': calculate_iip(c, income),
        'special_ss': calculate_special_ss(income),
    })
