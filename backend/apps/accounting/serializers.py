from rest_framework import serializers
from .models import Account, FiscalYear, JournalEntry, JournalLine
from .services import create_entry, get_exchange_rate
from decimal import Decimal


class AccountSerializer(serializers.ModelSerializer):
    parent_code = serializers.CharField(source='parent.code', read_only=True)
    currency_code = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = Account
        fields = '__all__'
        read_only_fields = ['company']


class FiscalYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = FiscalYear
        fields = '__all__'
        read_only_fields = ['company']


class JournalLineReadSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source='account.code', read_only=True)
    account_name = serializers.CharField(source='account.name', read_only=True)
    contact_name = serializers.CharField(source='contact.name', read_only=True)
    currency_code = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = JournalLine
        fields = ['id', 'account', 'account_code', 'account_name', 'description', 'debit', 'credit',
                  'debit_cup', 'credit_cup', 'currency', 'currency_code', 'exchange_rate',
                  'original_amount', 'contact', 'contact_name', 'cost_center', 'document']


class JournalEntryReadSerializer(serializers.ModelSerializer):
    lines = JournalLineReadSerializer(many=True, read_only=True)
    total_debit = serializers.SerializerMethodField()
    total_credit = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = ['id', 'number', 'date', 'description', 'reference', 'status', 'source',
                  'source_id', 'reversal_of', 'created_at', 'lines', 'total_debit', 'total_credit']

    def get_total_debit(self, obj):
        return obj.total_debit

    def get_total_credit(self, obj):
        return obj.total_credit


class JournalLineWriteSerializer(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
    description = serializers.CharField(required=False, allow_blank=True, default='')
    debit = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    credit = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    currency = serializers.IntegerField(required=False, allow_null=True)
    exchange_rate = serializers.DecimalField(max_digits=18, decimal_places=6, required=False, allow_null=True)
    contact = serializers.IntegerField(required=False, allow_null=True)
    cost_center = serializers.CharField(required=False, allow_blank=True, default='')
    document = serializers.CharField(required=False, allow_blank=True, default='')


class JournalEntryWriteSerializer(serializers.Serializer):
    date = serializers.DateField()
    description = serializers.CharField()
    reference = serializers.CharField(required=False, allow_blank=True, default='')
    source = serializers.CharField(required=False, default='MANUAL')
    source_id = serializers.CharField(required=False, allow_blank=True, default='')
    lines = JournalLineWriteSerializer(many=True)

    def validate_lines(self, value):
        if len(value) < 2:
            raise serializers.ValidationError('Un asiento requiere al menos dos líneas.')
        for index, line in enumerate(value, start=1):
            if Decimal(str(line.get('debit') or 0)) < 0 or Decimal(str(line.get('credit') or 0)) < 0:
                raise serializers.ValidationError(f'La línea {index} no puede tener importes negativos.')
            if line.get('exchange_rate') is not None and line['exchange_rate'] <= 0:
                raise serializers.ValidationError(f'La tasa de cambio de la línea {index} debe ser mayor que cero.')
        # El balance definitivo se valida en moneda funcional (CUP) dentro de
        # create_entry, porque las líneas pueden estar en monedas distintas.
        return value

    def create(self, validated_data):
        from apps.core.models import Currency
        from apps.contacts.models import Contact
        company = self.context['company']
        lines = []
        for l in validated_data['lines']:
            account = l['account']
            if account.company_id != company.id:
                raise serializers.ValidationError('La cuenta no pertenece a la empresa.')
            if not account.postable:
                raise serializers.ValidationError(f'La cuenta {account.code} no acepta movimientos.')
            currency = None
            if l.get('currency'):
                currency = Currency.objects.filter(pk=l['currency']).first()
                if not currency:
                    raise serializers.ValidationError('Moneda no válida en una de las líneas.')
            contact = None
            if l.get('contact'):
                contact = Contact.objects.filter(pk=l['contact'], company=company).first()
                if not contact:
                    raise serializers.ValidationError('El tercero no pertenece a la empresa.')
            lines.append({
                'account': account,
                'description': l.get('description', ''),
                'debit': l.get('debit') or 0,
                'credit': l.get('credit') or 0,
                'currency': currency,
                'exchange_rate': l.get('exchange_rate'),
                'contact': contact,
                'cost_center': l.get('cost_center', ''),
                'document': l.get('document', ''),
            })
        return create_entry(
            company, validated_data['date'], validated_data['description'], lines,
            source=validated_data.get('source', 'MANUAL'),
            reference=validated_data.get('reference', ''),
            source_id=validated_data.get('source_id', ''),
            created_by=self.context['request'].user,
        )
