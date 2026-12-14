from django.db import models
from decimal import Decimal


class Tax(models.Model):
    TYPES = [
        ('SALES', 'Impuesto sobre las ventas'),
        ('SERVICES', 'Impuesto sobre los servicios'),
        ('PROFIT', 'Impuesto sobre utilidades'),
        ('LABOR', 'Impuesto por utilización de la fuerza de trabajo'),
        ('SOCIAL_SECURITY', 'Contribución a la seguridad social'),
        ('SPECIAL_SS', 'Contribución especial a la seguridad social'),
        ('LOCAL', 'Contribución territorial para el desarrollo local'),
        ('PERSONAL_INCOME', 'Impuesto sobre ingresos personales'),
        ('SPECIAL', 'Impuesto especial a productos y servicios'),
        ('WITHHOLDING', 'Retención'),
        ('OTHER', 'Otro'),
    ]
    BASES = [
        ('SALES', 'Ingresos por ventas'),
        ('PURCHASES', 'Compras'),
        ('PROFIT', 'Utilidad'),
        ('PAYROLL', 'Remuneraciones'),
        ('FIXED', 'Importe fijo'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, null=True, blank=True, related_name='taxes')
    code = models.CharField('Código', max_length=30)
    name = models.CharField('Nombre', max_length=160)
    tax_type = models.CharField('Tipo', max_length=30, choices=TYPES)
    rate = models.DecimalField('Tasa (%)', max_digits=7, decimal_places=4, default=Decimal('0'))
    base = models.CharField('Base imponible', max_length=20, choices=BASES, default='SALES')
    account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='taxes', help_text='Cuenta de pasivo o gasto donde se acumula')
    price_included = models.BooleanField('Incluido en el precio', default=False)
    onat_code = models.CharField('Código ONAT', max_length=30, blank=True)
    valid_from = models.DateField('Vigente desde', null=True, blank=True)
    valid_to = models.DateField('Vigente hasta', null=True, blank=True)
    active = models.BooleanField('Activo', default=True)
    notes = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Impuesto'
        verbose_name_plural = 'Impuestos'
        ordering = ['tax_type', 'code']
        unique_together = ('company', 'code')

    def __str__(self):
        return f'{self.name} ({self.rate}%)'


class TaxScale(models.Model):
    KINDS = [
        ('MONTHLY', 'Retención mensual'),
        ('ANNUAL', 'Liquidación anual'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, null=True, blank=True, related_name='tax_scales')
    name = models.CharField('Nombre', max_length=120)
    kind = models.CharField('Tipo', max_length=20, choices=KINDS, default='ANNUAL')
    year = models.PositiveIntegerField('Año', null=True, blank=True)
    exempt_minimum = models.DecimalField('Mínimo exento', max_digits=18, decimal_places=2, default=Decimal('0'))
    active = models.BooleanField('Activa', default=True)

    class Meta:
        verbose_name = 'Escala de impuesto'
        verbose_name_plural = 'Escalas de impuesto'
        ordering = ['kind', 'name']

    def __str__(self):
        return self.name

    def calculate(self, base):
        """Calcula impuesto progresivo marginal sobre la base."""
        from decimal import Decimal
        total = Decimal('0')
        remaining = Decimal(base)
        previous = Decimal('0')
        for b in self.brackets.order_by('lower_bound'):
            if remaining <= 0:
                break
            lower = Decimal(b.lower_bound)
            upper = Decimal(b.upper_bound) if b.upper_bound is not None else None
            if base <= lower:
                break
            taxable_top = upper if upper is not None else base
            taxable = min(base, taxable_top) - max(previous, lower)
            if taxable > 0:
                total += taxable * (Decimal(b.rate) / Decimal('100'))
            previous = taxable_top
        return total.quantize(Decimal('0.01'))


class TaxBracket(models.Model):
    scale = models.ForeignKey(TaxScale, on_delete=models.CASCADE, related_name='brackets')
    lower_bound = models.DecimalField('Desde', max_digits=18, decimal_places=2, default=Decimal('0'))
    upper_bound = models.DecimalField('Hasta', max_digits=18, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField('Tasa (%)', max_digits=7, decimal_places=4)

    class Meta:
        verbose_name = 'Tramo'
        verbose_name_plural = 'Tramos'
        ordering = ['lower_bound']

    def __str__(self):
        return f'{self.lower_bound} - {self.upper_bound or "∞"} @ {self.rate}%'


class TaxDeclaration(models.Model):
    STATUS = [('DRAFT', 'Borrador'), ('FILED', 'Presentada'), ('PAID', 'Pagada'), ('VOID', 'Anulada')]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='tax_declarations')
    tax = models.ForeignKey(Tax, on_delete=models.PROTECT, related_name='declarations')
    period_start = models.DateField('Inicio período')
    period_end = models.DateField('Fin período')
    base_amount = models.DecimalField('Base imponible', max_digits=18, decimal_places=2, default=Decimal('0'))
    rate = models.DecimalField('Tasa (%)', max_digits=7, decimal_places=4, default=Decimal('0'))
    amount = models.DecimalField('Importe', max_digits=18, decimal_places=2, default=Decimal('0'))
    due_date = models.DateField('Vencimiento', null=True, blank=True)
    status = models.CharField('Estado', max_length=10, choices=STATUS, default='DRAFT')
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='tax_declarations')
    payment_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='tax_declaration_payments')
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Declaración de impuesto'
        verbose_name_plural = 'Declaraciones de impuesto'
        ordering = ['-period_end', 'tax__name']

    def __str__(self):
        return f'{self.tax.name} {self.period_start} - {self.period_end}'
