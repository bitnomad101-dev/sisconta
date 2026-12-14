from django.db import models
from decimal import Decimal


class BankAccount(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='bank_accounts')
    name = models.CharField('Nombre', max_length=120)
    bank_name = models.CharField('Banco', max_length=120, default='BANDEC')
    number = models.CharField('Número de cuenta', max_length=40, blank=True)
    currency = models.ForeignKey('core.Currency', on_delete=models.PROTECT, related_name='bank_accounts')
    account = models.ForeignKey('accounting.Account', on_delete=models.PROTECT, null=True, blank=True,
                                related_name='bank_accounts', verbose_name='Cuenta contable')
    opening_balance = models.DecimalField('Saldo inicial', max_digits=18, decimal_places=2, default=Decimal('0'))
    active = models.BooleanField('Activa', default=True)

    class Meta:
        verbose_name = 'Cuenta bancaria'
        verbose_name_plural = 'Cuentas bancarias'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.number})'

    @property
    def balance(self):
        if not self.account:
            return self.opening_balance
        from django.db.models import Sum
        agg = self.account.journal_lines.filter(entry__status='POSTED').aggregate(
            d=Sum('debit_cup'), c=Sum('credit_cup'))
        return (self.opening_balance + (agg['d'] or Decimal('0')) - (agg['c'] or Decimal('0')))


class BankTransaction(models.Model):
    TYPES = [
        ('DEPOSIT', 'Depósito'),
        ('WITHDRAWAL', 'Retiro'),
        ('TRANSFER_IN', 'Transferencia recibida'),
        ('TRANSFER_OUT', 'Transferencia enviada'),
        ('FEE', 'Comisión bancaria'),
        ('INTEREST', 'Interés'),
        ('OTHER', 'Otro'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='bank_transactions')
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='transactions')
    date = models.DateField('Fecha')
    description = models.CharField('Descripción', max_length=500)
    reference = models.CharField('Referencia', max_length=120, blank=True)
    transaction_type = models.CharField('Tipo', max_length=20, choices=TYPES, default='OTHER')
    debit = models.DecimalField('Débito', max_digits=18, decimal_places=2, default=Decimal('0'))
    credit = models.DecimalField('Crédito', max_digits=18, decimal_places=2, default=Decimal('0'))
    reconciled = models.BooleanField('Conciliado', default=False)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='bank_transactions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Movimiento bancario'
        verbose_name_plural = 'Movimientos bancarios'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.date} {self.description} {self.debit or self.credit}'


class Reconciliation(models.Model):
    STATUS = [('OPEN', 'Abierta'), ('CLOSED', 'Cerrada')]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='reconciliations')
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='reconciliations')
    period_start = models.DateField('Inicio')
    period_end = models.DateField('Fin')
    bank_balance = models.DecimalField('Saldo según banco', max_digits=18, decimal_places=2, default=Decimal('0'))
    book_balance = models.DecimalField('Saldo según libros', max_digits=18, decimal_places=2, default=Decimal('0'))
    difference = models.DecimalField('Diferencia', max_digits=18, decimal_places=2, default=Decimal('0'))
    status = models.CharField('Estado', max_length=10, choices=STATUS, default='OPEN')
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Conciliación bancaria'
        verbose_name_plural = 'Conciliaciones bancarias'
        ordering = ['-period_end']

    def __str__(self):
        return f'{self.bank_account} {self.period_start} - {self.period_end}'
