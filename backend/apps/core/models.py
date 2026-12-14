from django.db import models
from django.conf import settings
from decimal import Decimal


class Company(models.Model):
    """Entidad/negocio (MIPYME, CNA, TCP) que usa el sistema."""
    name = models.CharField('Nombre', max_length=255)
    trade_name = models.CharField('Nombre comercial', max_length=255, blank=True)
    code = models.CharField('Código/NIT', max_length=32, blank=True)
    organism = models.CharField('Organismo/Grupo', max_length=255, blank=True)
    address = models.TextField('Dirección', blank=True)
    municipality = models.CharField('Municipio', max_length=120, blank=True)
    province = models.CharField('Provincia', max_length=120, blank=True)
    phone = models.CharField('Teléfono', max_length=50, blank=True)
    email = models.EmailField('Correo', blank=True)
    # Moneda funcional según NCIF (CUP por defecto)
    functional_currency = models.ForeignKey(
        'Currency', on_delete=models.PROTECT, related_name='companies',
        null=True, blank=True, verbose_name='Moneda funcional'
    )
    # Parámetros fiscales MIPYME (Res. 306/2023 y normas vigentes)
    fiscal_regime = models.CharField('Régimen fiscal', max_length=40, default='MIPYME',
        choices=[('MIPYME', 'MIPYME'), ('CNA', 'CNA'), ('TCP', 'TCP')])
    active = models.BooleanField('Activa', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['name']

    def __str__(self):
        return self.name


class CompanyMembership(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Administrador'),
        ('accountant', 'Contador'),
        ('viewer', 'Consulta'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='admin')

    class Meta:
        unique_together = ('user', 'company')
        verbose_name = 'Membresía'

    def __str__(self):
        return f'{self.user} @ {self.company} ({self.role})'


class Currency(models.Model):
    code = models.CharField('Código', max_length=10, unique=True)  # CUP, USD, EUR, MLC, BTC
    name = models.CharField('Nombre', max_length=80)
    symbol = models.CharField('Símbolo', max_length=10, blank=True)
    decimals = models.PositiveSmallIntegerField('Decimales', default=2)
    is_crypto = models.BooleanField('Criptoactivo', default=False)
    active = models.BooleanField('Activa', default=True)

    class Meta:
        verbose_name = 'Moneda'
        verbose_name_plural = 'Monedas'
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.name}'


class ExchangeRate(models.Model):
    """Tasa de cambio contra la moneda funcional (normalmente CUP).
    rate = cantidad de moneda funcional por 1 unidad de 'currency'.
    Ej: USD -> CUP, rate=896.58 significa 1 USD = 896.58 CUP.
    Para BTC se usa la misma convención (1 BTC = X CUP).
    """
    SOURCE_CHOICES = [
        ('BCC', 'Banco Central de Cuba'),
        ('CADECA', 'CADECA'),
        ('INFORMAL', 'Mercado informal'),
        ('MANUAL', 'Manual'),
    ]
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='rates', verbose_name='Moneda')
    date = models.DateField('Fecha')
    rate = models.DecimalField('Tasa (CUP por 1 unidad)', max_digits=20, decimal_places=8)
    source = models.CharField('Fuente', max_length=20, choices=SOURCE_CHOICES, default='MANUAL')
    note = models.CharField('Nota', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Tasa de cambio'
        verbose_name_plural = 'Tasas de cambio'
        ordering = ['-date', 'currency__code']
        unique_together = ('currency', 'date', 'source')

    def __str__(self):
        return f'{self.currency.code} {self.rate} CUP ({self.date} {self.source})'
