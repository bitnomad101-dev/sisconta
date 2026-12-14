from django.db import models
from decimal import Decimal


class CryptoWallet(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='crypto_wallets')
    name = models.CharField('Nombre', max_length=120)
    currency = models.ForeignKey('core.Currency', on_delete=models.PROTECT, related_name='crypto_wallets')
    address = models.CharField('Dirección/ID', max_length=255, blank=True)
    exchange = models.CharField('Casa de cambio/Plataforma', max_length=120, blank=True)
    account = models.ForeignKey('accounting.Account', on_delete=models.PROTECT, null=True, blank=True,
                                related_name='crypto_wallets', verbose_name='Cuenta contable')
    quantity = models.DecimalField('Cantidad', max_digits=28, decimal_places=10, default=Decimal('0'))
    average_cost = models.DecimalField('Costo promedio (CUP)', max_digits=28, decimal_places=8, default=Decimal('0'))
    active = models.BooleanField('Activa', default=True)
    notes = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Billetera cripto'
        verbose_name_plural = 'Billeteras cripto'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.currency.code})'

    @property
    def book_value(self):
        return self.quantity * self.average_cost


class CryptoTransaction(models.Model):
    TYPES = [
        ('BUY', 'Compra'),
        ('SELL', 'Venta'),
        ('RECEIVE', 'Cobro en cripto'),
        ('PAY', 'Pago en cripto'),
        ('REVALUATION', 'Revaluación'),
        ('FEE', 'Comisión'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='crypto_transactions')
    wallet = models.ForeignKey(CryptoWallet, on_delete=models.CASCADE, related_name='transactions')
    date = models.DateField('Fecha')
    transaction_type = models.CharField('Tipo', max_length=20, choices=TYPES)
    quantity = models.DecimalField('Cantidad', max_digits=28, decimal_places=10, default=Decimal('0'))
    unit_price = models.DecimalField('Precio unitario CUP', max_digits=28, decimal_places=8, default=Decimal('0'))
    total_cup = models.DecimalField('Total CUP', max_digits=18, decimal_places=2, default=Decimal('0'))
    fee = models.DecimalField('Comisión CUP', max_digits=18, decimal_places=2, default=Decimal('0'))
    reference = models.CharField('Referencia', max_length=120, blank=True)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='crypto_transactions')
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Transacción cripto'
        verbose_name_plural = 'Transacciones cripto'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_transaction_type_display()} {self.quantity} {self.wallet.currency.code}'
