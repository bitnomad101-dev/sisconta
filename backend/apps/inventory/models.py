from django.db import models
from decimal import Decimal


class Warehouse(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='warehouses')
    name = models.CharField('Almacén', max_length=120)
    code = models.CharField('Código', max_length=30, blank=True)
    address = models.TextField('Dirección', blank=True)
    active = models.BooleanField('Activo', default=True)

    class Meta:
        verbose_name = 'Almacén'
        verbose_name_plural = 'Almacenes'
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    TYPES = [('GOOD', 'Bien'), ('SERVICE', 'Servicio')]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='products')
    code = models.CharField('Código', max_length=50)
    name = models.CharField('Nombre', max_length=255)
    description = models.TextField('Descripción', blank=True)
    product_type = models.CharField('Tipo', max_length=10, choices=TYPES, default='GOOD')
    unit = models.CharField('Unidad', max_length=20, default='U')
    sale_price = models.DecimalField('Precio de venta', max_digits=18, decimal_places=2, default=Decimal('0'))
    purchase_price = models.DecimalField('Precio de compra', max_digits=18, decimal_places=2, default=Decimal('0'))
    cost = models.DecimalField('Costo actual', max_digits=18, decimal_places=4, default=Decimal('0'))
    inventory_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                          related_name='products_inventory')
    purchase_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='products_purchase',
                                         verbose_name='Cuenta de compras/gastos')
    income_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='products_income')
    cost_account = models.ForeignKey('accounting.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='products_cost')
    default_tax = models.ForeignKey('taxes.Tax', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='products')
    controls_inventory = models.BooleanField('Controla inventario', default=True)
    min_stock = models.DecimalField('Stock mínimo', max_digits=18, decimal_places=4, default=Decimal('0'))
    active = models.BooleanField('Activo', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['name']
        unique_together = ('company', 'code')

    def __str__(self):
        return f'{self.code} {self.name}'


class Stock(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='stock')
    quantity = models.DecimalField('Cantidad', max_digits=18, decimal_places=4, default=Decimal('0'))
    average_cost = models.DecimalField('Costo promedio', max_digits=18, decimal_places=4, default=Decimal('0'))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Existencia'
        verbose_name_plural = 'Existencias'
        ordering = ['product__name']

    def __str__(self):
        return f'{self.product} ({self.quantity})'


class InventoryMovement(models.Model):
    TYPES = [
        ('IN', 'Entrada'),
        ('OUT', 'Salida'),
        ('ADJUST_IN', 'Ajuste positivo'),
        ('ADJUST_OUT', 'Ajuste negativo'),
        ('TRANSFER', 'Transferencia'),
    ]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='inventory_movements')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='movements')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='movements')
    movement_type = models.CharField('Tipo', max_length=20, choices=TYPES)
    date = models.DateField('Fecha')
    quantity = models.DecimalField('Cantidad', max_digits=18, decimal_places=4)
    unit_cost = models.DecimalField('Costo unitario', max_digits=18, decimal_places=4, default=Decimal('0'))
    total_cost = models.DecimalField('Costo total', max_digits=18, decimal_places=2, default=Decimal('0'))
    reference = models.CharField('Referencia', max_length=120, blank=True)
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='inventory_movements')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Movimiento de inventario'
        verbose_name_plural = 'Movimientos de inventario'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.get_movement_type_display()} {self.product} {self.quantity}'
