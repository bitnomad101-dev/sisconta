from django.db import models
from decimal import Decimal


class FixedAsset(models.Model):
    METHODS = [
        ('STRAIGHT_LINE', 'Línea recta'),
        ('DECLINING', 'Saldo decreciente'),
    ]
    STATUS = [('ACTIVE', 'En uso'), ('DISPOSED', 'Dado de baja'), ('FULLY_DEPRECIATED', 'Totalmente depreciado')]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='fixed_assets')
    code = models.CharField('Código', max_length=40)
    name = models.CharField('Nombre', max_length=255)
    category = models.CharField('Categoría', max_length=120, blank=True)
    description = models.TextField('Descripción', blank=True)
    acquisition_date = models.DateField('Fecha de adquisición')
    acquisition_cost = models.DecimalField('Costo de adquisición', max_digits=18, decimal_places=2, default=Decimal('0'))
    residual_value = models.DecimalField('Valor residual', max_digits=18, decimal_places=2, default=Decimal('0'))
    useful_life_years = models.PositiveIntegerField('Vida útil (años)', default=5)
    method = models.CharField('Método', max_length=20, choices=METHODS, default='STRAIGHT_LINE')
    accumulated_depreciation = models.DecimalField('Depreciación acumulada', max_digits=18, decimal_places=2, default=Decimal('0'))
    asset_account = models.ForeignKey('accounting.Account', on_delete=models.PROTECT, null=True, blank=True,
                                      related_name='fixed_assets')
    depreciation_account = models.ForeignKey('accounting.Account', on_delete=models.PROTECT, null=True, blank=True,
                                             related_name='assets_depreciation')
    expense_account = models.ForeignKey('accounting.Account', on_delete=models.PROTECT, null=True, blank=True,
                                        related_name='assets_expense')
    status = models.CharField('Estado', max_length=20, choices=STATUS, default='ACTIVE')
    disposal_date = models.DateField('Fecha de baja', null=True, blank=True)
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Activo fijo'
        verbose_name_plural = 'Activos fijos'
        ordering = ['code']
        unique_together = ('company', 'code')

    def __str__(self):
        return f'{self.code} {self.name}'

    @property
    def book_value(self):
        return self.acquisition_cost - self.accumulated_depreciation

    @property
    def monthly_depreciation(self):
        if not self.useful_life_years:
            return Decimal('0')
        base = self.acquisition_cost - self.residual_value
        return (base / (self.useful_life_years * 12)).quantize(Decimal('0.01'))


class DepreciationEntry(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='depreciations')
    asset = models.ForeignKey(FixedAsset, on_delete=models.CASCADE, related_name='depreciations')
    date = models.DateField('Fecha')
    month = models.PositiveSmallIntegerField('Mes')
    year = models.PositiveIntegerField('Año')
    amount = models.DecimalField('Importe', max_digits=18, decimal_places=2)
    accumulated_after = models.DecimalField('Acumulada después', max_digits=18, decimal_places=2)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='depreciations')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Depreciación'
        verbose_name_plural = 'Depreciaciones'
        ordering = ['-date']
        unique_together = ('asset', 'year', 'month')

    def __str__(self):
        return f'{self.asset} {self.month}/{self.year} {self.amount}'
