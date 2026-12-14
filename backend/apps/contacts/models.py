from django.db import models


class Contact(models.Model):
    TYPES = [
        ('CUSTOMER', 'Cliente'),
        ('SUPPLIER', 'Proveedor'),
        ('BOTH', 'Cliente y proveedor'),
        ('OTHER', 'Otro'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='contacts')
    contact_type = models.CharField('Tipo', max_length=20, choices=TYPES, default='CUSTOMER')
    name = models.CharField('Nombre', max_length=255)
    tax_id = models.CharField('NIT/CI', max_length=32, blank=True)
    address = models.TextField('Dirección', blank=True)
    municipality = models.CharField('Municipio', max_length=120, blank=True)
    province = models.CharField('Provincia', max_length=120, blank=True)
    phone = models.CharField('Teléfono', max_length=50, blank=True)
    email = models.EmailField('Correo', blank=True)
    currency = models.ForeignKey('core.Currency', on_delete=models.SET_NULL, null=True, blank=True)
    credit_days = models.PositiveIntegerField('Días de crédito', default=0)
    receivable_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                            related_name='contacts_receivable')
    payable_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='contacts_payable')
    active = models.BooleanField('Activo', default=True)
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Tercero'
        verbose_name_plural = 'Terceros'
        ordering = ['name']

    def __str__(self):
        return self.name
