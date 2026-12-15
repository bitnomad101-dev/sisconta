from decimal import Decimal
from django.db.models import Sum, Q, F
from django.utils import timezone
from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from .models import Account, FiscalYear, JournalEntry, JournalLine
from .serializers import (AccountSerializer, FiscalYearSerializer,
                          JournalEntryReadSerializer, JournalEntryWriteSerializer)
from .services import void_entry, post_entry
from apps.core.models import Company


def get_company(request):
    company_id = request.query_params.get('company') or request.data.get('company')
    user = request.user
    if company_id:
        if user.is_superuser:
            company = Company.objects.filter(pk=company_id).first()
        else:
            company = Company.objects.filter(pk=company_id, memberships__user=user).first()
        return company
    company = Company.objects.filter(memberships__user=user).first()
    if not company and user.is_superuser:
        company = Company.objects.first()
    return company


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        company = get_company(self.request)
        qs = Account.objects.filter(company=company) if company else Account.objects.none()
        return qs.select_related('parent', 'currency').order_by('code')

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class FiscalYearViewSet(viewsets.ModelViewSet):
    serializer_class = FiscalYearSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        company = get_company(self.request)
        return FiscalYear.objects.filter(company=company) if company else FiscalYear.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class JournalEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    # Los asientos contabilizados no se editan ni eliminan; se anulan mediante
    # el reverso correspondiente para mantener la trazabilidad.
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        company = get_company(self.request)
        qs = JournalEntry.objects.filter(company=company) if company else JournalEntry.objects.none()
        return qs.select_related('created_by').prefetch_related('lines__account', 'lines__contact')

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return JournalEntryWriteSerializer
        return JournalEntryReadSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['company'] = get_company(self.request)
        return ctx

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save()
        out = JournalEntryReadSerializer(entry, context=self.get_serializer_context())
        return Response(out.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def post_entry(self, request, pk=None):
        entry = self.get_object()
        post_entry(entry, request.user)
        return Response(JournalEntryReadSerializer(entry).data)

    @action(detail=True, methods=['post'])
    def void(self, request, pk=None):
        entry = self.get_object()
        reason = request.data.get('reason', '')
        reversal = void_entry(entry, reason)
        return Response({'entry': JournalEntryReadSerializer(entry).data,
                         'reversal': JournalEntryReadSerializer(reversal).data})


def _range(request):
    start = request.query_params.get('start')
    end = request.query_params.get('end')
    return start, end


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def trial_balance(request):
    company = get_company(request)
    if not company:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    start, end = _range(request)
    qs = JournalLine.objects.filter(entry__company=company, entry__status='POSTED')
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)
    rows = qs.values('account__code', 'account__name', 'account__account_type', 'account__nature').annotate(
        debit=Sum('debit_cup'), credit=Sum('credit_cup')
    ).order_by('account__code')
    data = []
    for r in rows:
        d = r['debit'] or Decimal('0')
        c = r['credit'] or Decimal('0')
        balance = d - c
        data.append({
            'code': r['account__code'], 'name': r['account__name'],
            'type': r['account__account_type'], 'nature': r['account__nature'],
            'debit': d, 'credit': c, 'balance': balance,
        })
    return Response({'start': start, 'end': end, 'rows': data,
                     'total_debit': sum(x['debit'] for x in data),
                     'total_credit': sum(x['credit'] for x in data)})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def ledger(request, account_id):
    company = get_company(request)
    account = Account.objects.filter(pk=account_id, company=company).first()
    if not account:
        return Response({'detail': 'Cuenta no encontrada.'}, status=404)
    start, end = _range(request)
    qs = JournalLine.objects.filter(entry__company=company, entry__status='POSTED', account=account)
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)
    qs = qs.select_related('entry').order_by('entry__date', 'entry__number', 'id')
    running = Decimal('0')
    rows = []
    for line in qs:
        running += line.debit_cup - line.credit_cup
        rows.append({
            'date': line.entry.date, 'entry': line.entry.number,
            'description': line.description or line.entry.description,
            'debit': line.debit_cup, 'credit': line.credit_cup, 'balance': running,
        })
    return Response({'account': {'id': account.id, 'code': account.code, 'name': account.name},
                     'opening': Decimal('0'), 'rows': rows, 'closing': running})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def income_statement(request):
    company = get_company(request)
    if not company:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    start, end = _range(request)
    qs = JournalLine.objects.filter(entry__company=company, entry__status='POSTED')
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)
    rows = qs.values('account__code', 'account__name', 'account__account_type').annotate(
        debit=Sum('debit_cup'), credit=Sum('credit_cup')).order_by('account__code')
    income, costs, expenses = [], [], []
    for r in rows:
        t = r['account__account_type']
        if t not in ('INCOME', 'COST', 'EXPENSE'):
            continue
        d = r['debit'] or Decimal('0')
        c = r['credit'] or Decimal('0')
        item = {'code': r['account__code'], 'name': r['account__name'], 'amount': c - d if t == 'INCOME' else d - c}
        if t == 'INCOME':
            income.append(item)
        elif t == 'COST':
            costs.append(item)
        else:
            expenses.append(item)
    total_income = sum(x['amount'] for x in income)
    total_costs = sum(x['amount'] for x in costs)
    total_expenses = sum(x['amount'] for x in expenses)
    return Response({
        'start': start, 'end': end,
        'income': income, 'costs': costs, 'expenses': expenses,
        'total_income': total_income, 'total_costs': total_costs,
        'total_expenses': total_expenses,
        'gross_profit': total_income - total_costs,
        'net_profit': total_income - total_costs - total_expenses,
    })


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, CompanyRolePermission])
def balance_sheet(request):
    company = get_company(request)
    if not company:
        return Response({'detail': 'No hay empresa seleccionada.'}, status=400)
    end = request.query_params.get('end')
    qs = JournalLine.objects.filter(entry__company=company, entry__status='POSTED')
    if end:
        qs = qs.filter(entry__date__lte=end)
    rows = qs.values('account__code', 'account__name', 'account__account_type').annotate(
        debit=Sum('debit_cup'), credit=Sum('credit_cup')).order_by('account__code')
    assets, liabilities, equity = [], [], []
    for r in rows:
        t = r['account__account_type']
        if t not in ('ASSET', 'LIABILITY', 'EQUITY'):
            continue
        d = r['debit'] or Decimal('0')
        c = r['credit'] or Decimal('0')
        item = {'code': r['account__code'], 'name': r['account__name'],
                'amount': d - c if t == 'ASSET' else c - d}
        if t == 'ASSET':
            assets.append(item)
        elif t == 'LIABILITY':
            liabilities.append(item)
        else:
            equity.append(item)
    total_assets = sum(x['amount'] for x in assets)
    total_liabilities = sum(x['amount'] for x in liabilities)
    total_equity = sum(x['amount'] for x in equity)
    # Resultado del ejercicio aún no cerrado
    pnl = qs.filter(account__account_type__in=['INCOME', 'COST', 'EXPENSE']).aggregate(
        d=Sum('debit_cup'), c=Sum('credit_cup'))
    result = (pnl['c'] or Decimal('0')) - (pnl['d'] or Decimal('0'))
    total_equity += result
    return Response({
        'end': end, 'assets': assets, 'liabilities': liabilities, 'equity': equity,
        'total_assets': total_assets, 'total_liabilities': total_liabilities,
        'total_equity': total_equity, 'result': result,
        'balanced': abs(total_assets - (total_liabilities + total_equity)) < Decimal('0.01'),
    })
