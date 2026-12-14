from rest_framework import serializers
from .models import Company, Currency, ExchangeRate


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = '__all__'


class ExchangeRateSerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = ExchangeRate
        fields = ['id', 'currency', 'currency_code', 'date', 'rate', 'source', 'note']


class CompanySerializer(serializers.ModelSerializer):
    functional_currency_code = serializers.CharField(source='functional_currency.code', read_only=True)

    class Meta:
        model = Company
        fields = '__all__'
