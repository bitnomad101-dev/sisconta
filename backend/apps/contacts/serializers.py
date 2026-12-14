from rest_framework import serializers
from .models import Contact


class ContactSerializer(serializers.ModelSerializer):
    currency_code = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = Contact
        fields = '__all__'
        read_only_fields = ['company']
