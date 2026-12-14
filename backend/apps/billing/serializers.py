from rest_framework import serializers
from decimal import Decimal
from django.db.models import Q
from .models import Invoice, InvoiceLine, Payment
from .services import create_invoice, register_payment


class InvoiceLineReadSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    tax_name = serializers.CharField(source='tax.name', read_only=True)
    tax_rate = serializers.DecimalField(source='tax.rate', max_digits=7, decimal_places=4, read_only=True)

    class Meta:
        model = InvoiceLine
        fields = ['id', 'product', 'product_name', 'description', 'quantity', 'unit_price',
                  'discount_pct', 'tax', 'tax_name', 'tax_rate', 'subtotal', 'tax_amount', 'total', 'cost_amount']


class InvoiceReadSerializer(serializers.ModelSerializer):
    lines = InvoiceLineReadSerializer(many=True, read_only=True)
    contact_name = serializers.CharField(source='contact.name', read_only=True)
    currency_code = serializers.CharField(source='currency.code', read_only=True)
    balance = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Invoice
        fields = ['id', 'invoice_type', 'number', 'contact', 'contact_name', 'date', 'due_date',
                  'currency', 'currency_code', 'exchange_rate', 'warehouse', 'status', 'subtotal',
                  'discount_total', 'tax_total', 'total', 'amount_paid', 'balance', 'notes',
                  'is_overdue', 'journal_entry', 'created_at', 'lines']


class InvoiceLineWriteSerializer(serializers.Serializer):
    product = serializers.IntegerField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    quantity = serializers.DecimalField(max_digits=18, decimal_places=4, default=Decimal('1'))
    unit_price = serializers.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0'))
    discount_pct = serializers.DecimalField(max_digits=7, decimal_places=4, default=Decimal('0'))
    tax = serializers.IntegerField(required=False, allow_null=True)


class InvoiceWriteSerializer(serializers.Serializer):
    invoice_type = serializers.ChoiceField(choices=['SALE', 'PURCHASE'])
    contact = serializers.IntegerField()
    date = serializers.DateField()
    due_date = serializers.DateField(required=False, allow_null=True)
    currency = serializers.IntegerField()
    exchange_rate = serializers.DecimalField(max_digits=18, decimal_places=6, required=False, default=Decimal('1'))
    warehouse = serializers.IntegerField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    price_includes_tax = serializers.BooleanField(required=False, default=False)
    lines = InvoiceLineWriteSerializer(many=True)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError('Debe incluir al menos una línea.')
        return value

    def validate(self, attrs):
        from apps.contacts.models import Contact
        from apps.core.models import Currency
        from apps.inventory.models import Product, Warehouse
        from apps.taxes.models import Tax

        company = self.context.get('company')
        if not company:
            raise serializers.ValidationError('No hay empresa seleccionada.')
        if not Contact.objects.filter(pk=attrs['contact'], company=company).exists():
            raise serializers.ValidationError({'contact': 'Tercero no válido para la empresa.'})
        if not Currency.objects.filter(pk=attrs['currency']).exists():
            raise serializers.ValidationError({'currency': 'Moneda no válida.'})
        if attrs.get('exchange_rate') is not None and attrs['exchange_rate'] <= 0:
            raise serializers.ValidationError({'exchange_rate': 'La tasa de cambio debe ser mayor que cero.'})
        if attrs.get('due_date') and attrs['due_date'] < attrs['date']:
            raise serializers.ValidationError({'due_date': 'El vencimiento no puede ser anterior a la fecha.'})
        warehouse_id = attrs.get('warehouse')
        if warehouse_id and not Warehouse.objects.filter(pk=warehouse_id, company=company).exists():
            raise serializers.ValidationError({'warehouse': 'Almacén no válido para la empresa.'})
        for index, line in enumerate(attrs['lines'], start=1):
            product_id = line.get('product')
            if product_id and not Product.objects.filter(pk=product_id, company=company).exists():
                raise serializers.ValidationError({'lines': f'Producto no válido en la línea {index}.'})
            tax_id = line.get('tax')
            if tax_id and not Tax.objects.filter(
                    Q(company=company) | Q(company__isnull=True), pk=tax_id).exists():
                raise serializers.ValidationError({'lines': f'Impuesto no válido en la línea {index}.'})
        return attrs

    def create(self, validated_data):
        from apps.contacts.models import Contact
        from apps.core.models import Currency
        from apps.inventory.models import Product, Warehouse
        from apps.taxes.models import Tax
        company = self.context['company']
        contact = Contact.objects.get(pk=validated_data['contact'], company=company)
        currency = Currency.objects.get(pk=validated_data['currency'])
        warehouse = None
        if validated_data.get('warehouse'):
            warehouse = Warehouse.objects.get(pk=validated_data['warehouse'], company=company)
        lines = []
        for l in validated_data['lines']:
            product = Product.objects.filter(pk=l.get('product'), company=company).first() if l.get('product') else None
            tax = (Tax.objects.filter(Q(company=company) | Q(company__isnull=True), pk=l.get('tax')).first()
                   if l.get('tax') else (product.default_tax if product else None))
            lines.append({
                'product': product, 'description': l.get('description', ''),
                'quantity': l.get('quantity'), 'unit_price': l.get('unit_price'),
                'discount_pct': l.get('discount_pct', 0), 'tax': tax,
            })
        return create_invoice(
            company, validated_data['invoice_type'], contact, validated_data['date'],
            validated_data.get('due_date'), currency, validated_data.get('exchange_rate', 1),
            lines, warehouse=warehouse, notes=validated_data.get('notes', ''),
            user=self.context['request'].user,
            price_includes_tax=validated_data.get('price_includes_tax', False),
        )


class PaymentWriteSerializer(serializers.Serializer):
    invoice = serializers.IntegerField()
    payment_type = serializers.ChoiceField(choices=['RECEIPT', 'PAYMENT'])
    date = serializers.DateField()
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.IntegerField()
    exchange_rate = serializers.DecimalField(max_digits=18, decimal_places=6, required=False, default=Decimal('1'))
    method = serializers.ChoiceField(choices=['CASH', 'TRANSFER', 'CHECK', 'CARD', 'CRYPTO', 'OTHER'], default='TRANSFER')
    bank_account = serializers.IntegerField(required=False, allow_null=True)
    reference = serializers.CharField(required=False, allow_blank=True, default='')
    notes = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        from apps.core.models import Currency
        from apps.banking.models import BankAccount

        company = self.context.get('company')
        if not company:
            raise serializers.ValidationError('No hay empresa seleccionada.')
        if not Invoice.objects.filter(pk=attrs['invoice'], company=company).exists():
            raise serializers.ValidationError({'invoice': 'Factura no válida para la empresa.'})
        if not Currency.objects.filter(pk=attrs['currency']).exists():
            raise serializers.ValidationError({'currency': 'Moneda no válida.'})
        if attrs.get('exchange_rate') is not None and attrs['exchange_rate'] <= 0:
            raise serializers.ValidationError({'exchange_rate': 'La tasa de cambio debe ser mayor que cero.'})
        bank_account_id = attrs.get('bank_account')
        if bank_account_id:
            bank_account = BankAccount.objects.filter(
                pk=bank_account_id, company=company).first()
            if not bank_account:
                raise serializers.ValidationError({'bank_account': 'Cuenta bancaria no válida para la empresa.'})
            if bank_account.currency_id != attrs['currency']:
                raise serializers.ValidationError({'bank_account': 'La cuenta bancaria debe estar en la moneda del cobro/pago.'})
        return attrs

    def create(self, validated_data):
        from apps.core.models import Currency
        from apps.banking.models import BankAccount
        company = self.context['company']
        invoice = Invoice.objects.get(pk=validated_data['invoice'], company=company)
        currency = Currency.objects.get(pk=validated_data['currency'])
        bank_account = None
        if validated_data.get('bank_account'):
            bank_account = BankAccount.objects.get(pk=validated_data['bank_account'], company=company)
        return register_payment(
            company, invoice, validated_data['payment_type'], validated_data['date'],
            validated_data['amount'], currency, validated_data.get('exchange_rate', 1),
            method=validated_data.get('method', 'TRANSFER'), bank_account=bank_account,
            reference=validated_data.get('reference', ''), notes=validated_data.get('notes', ''),
            user=self.context['request'].user,
        )


class PaymentReadSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source='invoice.number', read_only=True)
    currency_code = serializers.CharField(source='currency.code', read_only=True)

    class Meta:
        model = Payment
        fields = '__all__'
