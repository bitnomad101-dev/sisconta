from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import BankAccount, BankTransaction, Reconciliation
from .serializers import BankAccountSerializer, BankTransactionSerializer, ReconciliationSerializer
from .services import create_transaction, calculate_reconciliation
from apps.accounting.views import get_company


class BankAccountViewSet(viewsets.ModelViewSet):
    serializer_class = BankAccountSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    # No se eliminan cuentas con movimientos: se desactivan para conservar el historial.
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return BankAccount.objects.filter(company=c).select_related('currency', 'account') if c else BankAccount.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class BankTransactionViewSet(viewsets.ModelViewSet):
    serializer_class = BankTransactionSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return BankTransaction.objects.filter(company=c).select_related('bank_account') if c else BankTransaction.objects.none()

    def create(self, request, *args, **kwargs):
        c = get_company(request)
        data = request.data
        from apps.accounting.models import Account
        from decimal import Decimal
        bank = BankAccount.objects.get(pk=data['bank_account'], company=c)
        contra = Account.objects.filter(pk=data.get('contra_account'), company=c).first() if data.get('contra_account') else None
        tx = create_transaction(c, bank, data['date'], data['description'], data['transaction_type'],
                                Decimal(str(data['amount'])), reference=data.get('reference', ''),
                                contra_account=contra, user=request.user)
        return Response(self.get_serializer(tx).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def reconcile(self, request, pk=None):
        tx = self.get_object()
        tx.reconciled = True
        tx.save(update_fields=['reconciled'])
        return Response(self.get_serializer(tx).data)


class ReconciliationViewSet(viewsets.ModelViewSet):
    serializer_class = ReconciliationSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return Reconciliation.objects.filter(company=c) if c else Reconciliation.objects.none()

    def create(self, request, *args, **kwargs):
        c = get_company(request)
        data = request.data
        bank = BankAccount.objects.get(pk=data['bank_account'], company=c)
        from decimal import Decimal
        bank_balance = Decimal(str(data.get('bank_balance', 0)))
        diff, book = calculate_reconciliation(c, bank, data['period_start'], data['period_end'], bank_balance)
        rec = Reconciliation.objects.create(
            company=c, bank_account=bank, period_start=data['period_start'], period_end=data['period_end'],
            bank_balance=bank_balance, book_balance=book, difference=diff,
            notes=data.get('notes', ''),
        )
        return Response(self.get_serializer(rec).data, status=status.HTTP_201_CREATED)
