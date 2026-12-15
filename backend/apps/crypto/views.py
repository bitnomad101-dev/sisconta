from decimal import Decimal
from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CryptoWallet, CryptoTransaction
from .serializers import CryptoWalletSerializer, CryptoTransactionSerializer
from .services import buy_crypto, sell_crypto, receive_crypto_payment, revalue_wallet
from apps.accounting.views import get_company


class CryptoWalletViewSet(viewsets.ModelViewSet):
    serializer_class = CryptoWalletSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    # Las billeteras con transacciones se conservan; se desactivan, no se eliminan.
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return CryptoWallet.objects.filter(company=c).select_related('currency') if c else CryptoWallet.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))

    @action(detail=True, methods=['post'])
    def revalue(self, request, pk=None):
        wallet = self.get_object()
        tx = revalue_wallet(get_company(request), wallet, request.data['date'],
                            request.data['market_price'], request.user)
        return Response(CryptoTransactionSerializer(tx).data)


class CryptoTransactionViewSet(viewsets.ModelViewSet):
    serializer_class = CryptoTransactionSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return CryptoTransaction.objects.filter(company=c).select_related('wallet__currency') if c else CryptoTransaction.objects.none()

    def create(self, request, *args, **kwargs):
        c = get_company(request)
        data = request.data
        wallet = CryptoWallet.objects.get(pk=data['wallet'], company=c)
        ttype = data['transaction_type']
        if ttype == 'BUY':
            tx = buy_crypto(c, wallet, data['date'], Decimal(str(data['quantity'])),
                            Decimal(str(data['unit_price'])), Decimal(str(data.get('fee', 0))),
                            data.get('reference', ''), request.user, data.get('method', 'TRANSFER'))
        elif ttype == 'SELL':
            tx = sell_crypto(c, wallet, data['date'], Decimal(str(data['quantity'])),
                             Decimal(str(data['unit_price'])), Decimal(str(data.get('fee', 0))),
                             data.get('reference', ''), request.user, data.get('method', 'TRANSFER'))
        elif ttype == 'RECEIVE':
            from apps.billing.models import Invoice
            invoice = Invoice.objects.get(pk=data['invoice'], company=c)
            payment = receive_crypto_payment(
                c, wallet, data['date'], invoice, Decimal(str(data['quantity'])),
                Decimal(str(data['unit_price'])), data.get('reference', ''), request.user,
            )
            return Response({'payment': payment.id, 'invoice': invoice.number,
                             'amount': str(payment.amount)}, status=status.HTTP_201_CREATED)
        else:
            return Response({'detail': 'Tipo no soportado.'}, status=400)
        return Response(CryptoTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)
