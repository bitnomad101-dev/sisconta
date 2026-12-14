from django.db import models
from decimal import Decimal


class Invoice(models.Model):
    TYPES = [('SALE', 'Venta'), ('PURCHASE', 'Compra')]
    STATUS = [
        ('DRAFT', 'Borrador'),
        ('ISSUED', 'Emitida'),
        ('PAID', 'Pagada'),
        ('PARTIAL', 'Parcialmente pagada'),
        ('VOID', 'Anulada'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='invoices')
    invoice_type = models.CharField('Tipo', max_length=10, choices=TYPES)
    number = models.CharField('Número', max_length=30)
    contact = models.ForeignKey('contacts.Contact', on_delete=models.PROTECT, related_name='invoices')
    date = models.DateField('Fecha')
    due_date = models.DateField('Vencimiento', null=True, blank=True)
    currency = models.ForeignKey('core.Currency', on_delete=models.PROTECT, related_name='invoices')
    exchange_rate = models.DecimalField('Tasa de cambio', max_digits=18, decimal_places=6, default=Decimal('1'))
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='invoices')
    status = models.CharField('Estado', max_length=10, choices=STATUS, default='DRAFT')
    subtotal = models.DecimalField('Subtotal', max_digits=18, decimal_places=2, default=Decimal('0'))
    discount_total = models.DecimalField('Descuento', max_digits=18, decimal_places=2, default=Decimal('0'))
    tax_total = models.DecimalField('Impuestos', max_digits=18, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField('Total', max_digits=18, decimal_places=2, default=Decimal('0'))
    amount_paid = models.DecimalField('Pagado', max_digits=18, decimal_places=2, default=Decimal('0'))
    notes = models.TextField('Observaciones', blank=True)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='invoices')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'
        ordering = ['-date', '-number']
        unique_together = ('company', 'invoice_type', 'number')

    def __str__(self):
        return f'{self.number} - {self.contact}'

    @property
    def balance(self):
        return self.total - self.amount_paid

    @property
    def is_overdue(self):
        from django.utils import timezone
        return self.status in ('ISSUED', 'PARTIAL') and self.due_date and self.due_date < timezone.localdate()


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('inventory.Product', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='invoice_lines')
    description = models.CharField('Descripción', max_length=500)
    quantity = models.DecimalField('Cantidad', max_digits=18, decimal_places=4, default=Decimal('1'))
    unit_price = models.DecimalField('Precio unitario', max_digits=18, decimal_places=4, default=Decimal('0'))
    discount_pct = models.DecimalField('Descuento %', max_digits=7, decimal_places=4, default=Decimal('0'))
    tax = models.ForeignKey('taxes.Tax', on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice_lines')
    subtotal = models.DecimalField('Subtotal', max_digits=18, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField('Impuesto', max_digits=18, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField('Total', max_digits=18, decimal_places=2, default=Decimal('0'))
    cost_amount = models.DecimalField('Costo', max_digits=18, decimal_places=2, default=Decimal('0'))

    class Meta:
        verbose_name = 'Línea de factura'
        verbose_name_plural = 'Líneas de factura'

    def __str__(self):
        return self.description


class Payment(models.Model):
    TYPES = [('RECEIPT', 'Cobro'), ('PAYMENT', 'Pago')]
    METHODS = [
        ('CASH', 'Efectivo'),
        ('TRANSFER', 'Transferencia'),
        ('CHECK', 'Cheque'),
        ('CARD', 'Tarjeta'),
        ('CRYPTO', 'Criptoactivo'),
        ('OTHER', 'Otro'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='payments')
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='payments')
    payment_type = models.CharField('Tipo', max_length=10, choices=TYPES)
    date = models.DateField('Fecha')
    amount = models.DecimalField('Importe', max_digits=18, decimal_places=2)
    currency = models.ForeignKey('core.Currency', on_delete=models.PROTECT, related_name='payments')
    exchange_rate = models.DecimalField('Tasa de cambio', max_digits=18, decimal_places=6, default=Decimal('1'))
    method = models.CharField('Forma de pago', max_length=20, choices=METHODS, default='TRANSFER')
    bank_account = models.ForeignKey('banking.BankAccount', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='payments')
    crypto_transaction = models.ForeignKey('crypto.CryptoTransaction', on_delete=models.SET_NULL, null=True, blank=True,
                                           related_name='payments')
    reference = models.CharField('Referencia', max_length=120, blank=True)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='payments')
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Cobro/Pago'
        verbose_name_plural = 'Cobros y pagos'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_payment_type_display()} {self.amount} {self.currency.code}'
