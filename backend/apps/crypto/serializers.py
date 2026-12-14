from rest_framework import serializers
from .models import CryptoWallet, CryptoTransaction


class CryptoWalletSerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source='currency.code', read_only=True)
    book_value = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = CryptoWallet
        fields = '__all__'
        read_only_fields = ['company', 'quantity', 'average_cost']


class CryptoTransactionSerializer(serializers.ModelSerializer):
    wallet_name = serializers.CharField(source='wallet.name', read_only=True)
    currency_code = serializers.CharField(source='wallet.currency.code', read_only=True)

    class Meta:
        model = CryptoTransaction
        fields = '__all__'
        read_only_fields = ['company']
