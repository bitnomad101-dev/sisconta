from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from decimal import Decimal


class Account(models.Model):
    TYPES = [
        ('ASSET', 'Activo'),
        ('LIABILITY', 'Pasivo'),
        ('EQUITY', 'Patrimonio'),
        ('INCOME', 'Ingreso'),
        ('EXPENSE', 'Gasto'),
        ('COST', 'Costo'),
        ('ORDER', 'Cuenta de orden'),
    ]
    NATURES = [
        ('D', 'Deudora'),
        ('C', 'Acreedora'),
        ('M', 'Mixta'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='accounts')
    code = models.CharField('Código', max_length=30)
    name = models.CharField('Nombre', max_length=255)
    account_type = models.CharField('Tipo', max_length=20, choices=TYPES)
    nature = models.CharField('Naturaleza', max_length=1, choices=NATURES, default='D')
    parent = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='children')
    level = models.PositiveSmallIntegerField('Nivel', default=1)
    postable = models.BooleanField('Acepta movimientos', default=True)
    requires_contact = models.BooleanField('Requiere tercero', default=False)
    currency = models.ForeignKey('core.Currency', on_delete=models.SET_NULL, null=True, blank=True,
                                 verbose_name='Moneda', help_text='Vacío = moneda funcional')
    opening_balance = models.DecimalField('Saldo inicial', max_digits=18, decimal_places=2, default=Decimal('0'))
    active = models.BooleanField('Activa', default=True)
    notes = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Cuenta contable'
        verbose_name_plural = 'Cuentas contables'
        ordering = ['code']
        unique_together = ('company', 'code')

    def __str__(self):
        return f'{self.code} {self.name}'

    def clean(self):
        if self.parent and self.parent.company_id != self.company_id:
            raise ValidationError('La cuenta padre debe ser de la misma empresa.')

    @property
    def signed_opening_balance(self):
        if self.nature == 'C':
            return -self.opening_balance
        return self.opening_balance


class FiscalYear(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='fiscal_years')
    name = models.CharField('Ejercicio', max_length=80)
    start_date = models.DateField('Inicio')
    end_date = models.DateField('Fin')
    closed = models.BooleanField('Cerrado', default=False)

    class Meta:
        verbose_name = 'Ejercicio fiscal'
        verbose_name_plural = 'Ejercicios fiscales'
        ordering = ['-start_date']
        unique_together = ('company', 'start_date')

    def __str__(self):
        return self.name


class JournalEntry(models.Model):
    STATUS = [
        ('DRAFT', 'Borrador'),
        ('POSTED', 'Contabilizado'),
        ('VOID', 'Anulado'),
    ]
    SOURCES = [
        ('MANUAL', 'Manual'),
        ('SALE', 'Factura de venta'),
        ('PURCHASE', 'Factura de compra'),
        ('PAYMENT', 'Cobro/Pago'),
        ('PAYROLL', 'Nómina'),
        ('DEPRECIATION', 'Depreciación'),
        ('INVENTORY', 'Inventario'),
        ('TAX', 'Impuesto'),
        ('BANK', 'Banco'),
        ('CRYPTO', 'Criptoactivo'),
        ('OPENING', 'Saldo inicial'),
        ('CLOSING', 'Cierre'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='journal_entries')
    number = models.CharField('Número', max_length=30)
    date = models.DateField('Fecha')
    description = models.CharField('Concepto', max_length=500)
    reference = models.CharField('Referencia', max_length=100, blank=True)
    status = models.CharField('Estado', max_length=10, choices=STATUS, default='DRAFT')
    source = models.CharField('Origen', max_length=20, choices=SOURCES, default='MANUAL')
    source_id = models.CharField('ID origen', max_length=50, blank=True)
    reversal_of = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='reversals')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Asiento'
        verbose_name_plural = 'Asientos'
        ordering = ['-date', '-number']
        unique_together = ('company', 'number')

    def __str__(self):
        return f'{self.number} {self.date} {self.description[:40]}'

    @property
    def total_debit(self):
        return sum((l.debit_cup for l in self.lines.all()), Decimal('0'))

    @property
    def total_credit(self):
        return sum((l.credit_cup for l in self.lines.all()), Decimal('0'))

    @property
    def is_balanced(self):
        return abs(self.total_debit - self.total_credit) < Decimal('0.01')

    def clean(self):
        if self.date and self.company_id:
            period = FiscalYear.objects.filter(
                company=self.company, start_date__lte=self.date, end_date__gte=self.date
            ).first()
            if not period:
                raise ValidationError('La fecha no cae dentro de un ejercicio fiscal.')


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='journal_lines')
    description = models.CharField('Descripción', max_length=500, blank=True)
    debit = models.DecimalField('Debe', max_digits=18, decimal_places=2, default=Decimal('0'))
    credit = models.DecimalField('Haber', max_digits=18, decimal_places=2, default=Decimal('0'))
    # Importes en moneda funcional (CUP) para reportes
    debit_cup = models.DecimalField('Debe CUP', max_digits=18, decimal_places=2, default=Decimal('0'))
    credit_cup = models.DecimalField('Haber CUP', max_digits=18, decimal_places=2, default=Decimal('0'))
    currency = models.ForeignKey('core.Currency', on_delete=models.SET_NULL, null=True, blank=True)
    exchange_rate = models.DecimalField('Tasa', max_digits=18, decimal_places=6, default=Decimal('1'))
    original_amount = models.DecimalField('Importe moneda original', max_digits=18, decimal_places=2, default=Decimal('0'))
    contact = models.ForeignKey('contacts.Contact', on_delete=models.SET_NULL, null=True, blank=True)
    cost_center = models.CharField('Centro de costo', max_length=100, blank=True)
    document = models.CharField('Documento', max_length=120, blank=True)

    class Meta:
        verbose_name = 'Línea de asiento'
        verbose_name_plural = 'Líneas de asiento'

    def __str__(self):
        return f'{self.account.code} D:{self.debit} H:{self.credit}'

    def clean(self):
        if self.debit and self.credit:
            raise ValidationError('Una línea no puede tener Debe y Haber simultáneamente.')
        if not self.debit and not self.credit:
            raise ValidationError('La línea debe tener Debe o Haber.')
