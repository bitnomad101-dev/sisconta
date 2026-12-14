from django.db import models
from decimal import Decimal


class Employee(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='employees')
    code = models.CharField('Código', max_length=30, blank=True)
    name = models.CharField('Nombre y apellidos', max_length=255)
    tax_id = models.CharField('CI', max_length=20, blank=True)
    social_security_number = models.CharField('Número de seguridad social', max_length=30, blank=True)
    position = models.CharField('Cargo', max_length=120, blank=True)
    department = models.CharField('Área', max_length=120, blank=True)
    hire_date = models.DateField('Fecha de alta', null=True, blank=True)
    base_salary = models.DecimalField('Salario básico mensual', max_digits=18, decimal_places=2, default=Decimal('0'))
    payment_method = models.CharField('Forma de pago', max_length=20, default='TRANSFER',
                                     choices=[('CASH', 'Efectivo'), ('TRANSFER', 'Transferencia'), ('CARD', 'Tarjeta')])
    bank_account = models.ForeignKey('banking.BankAccount', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='employees')
    active = models.BooleanField('Activo', default=True)
    notes = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['name']
        unique_together = ('company', 'code')

    def __str__(self):
        return self.name


class Payroll(models.Model):
    STATUS = [('DRAFT', 'Borrador'), ('APPROVED', 'Aprobada'), ('PAID', 'Pagada'), ('VOID', 'Anulada')]
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, related_name='payrolls')
    number = models.CharField('Número', max_length=30)
    month = models.PositiveSmallIntegerField('Mes')
    year = models.PositiveIntegerField('Año')
    date = models.DateField('Fecha de cálculo')
    status = models.CharField('Estado', max_length=10, choices=STATUS, default='DRAFT')
    gross_total = models.DecimalField('Total devengado', max_digits=18, decimal_places=2, default=Decimal('0'))
    deductions_total = models.DecimalField('Total deducciones', max_digits=18, decimal_places=2, default=Decimal('0'))
    net_total = models.DecimalField('Total neto', max_digits=18, decimal_places=2, default=Decimal('0'))
    employer_ss_total = models.DecimalField('Seguridad social empleador', max_digits=18, decimal_places=2, default=Decimal('0'))
    ift_total = models.DecimalField('Fuerza de trabajo', max_digits=18, decimal_places=2, default=Decimal('0'))
    journal_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='payrolls')
    payment_entry = models.ForeignKey('accounting.JournalEntry', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='payroll_payments')
    notes = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Nómina'
        verbose_name_plural = 'Nóminas'
        ordering = ['-year', '-month']
        unique_together = ('company', 'number')

    def __str__(self):
        return f'Nómina {self.number} {self.month:02d}/{self.year}'


class PayrollLine(models.Model):
    payroll = models.ForeignKey(Payroll, on_delete=models.CASCADE, related_name='lines')
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='payroll_lines')
    base_salary = models.DecimalField('Salario básico', max_digits=18, decimal_places=2, default=Decimal('0'))
    days_worked = models.DecimalField('Días trabajados', max_digits=6, decimal_places=2, default=Decimal('30'))
    other_income = models.DecimalField('Otros ingresos', max_digits=18, decimal_places=2, default=Decimal('0'))
    overtime = models.DecimalField('Horas extras', max_digits=18, decimal_places=2, default=Decimal('0'))
    absence_discount = models.DecimalField('Descuento por ausencias', max_digits=18, decimal_places=2, default=Decimal('0'))
    gross = models.DecimalField('Devengado', max_digits=18, decimal_places=2, default=Decimal('0'))
    iip = models.DecimalField('Impuesto ingresos personales', max_digits=18, decimal_places=2, default=Decimal('0'))
    special_ss = models.DecimalField('Contribución especial SS', max_digits=18, decimal_places=2, default=Decimal('0'))
    other_deductions = models.DecimalField('Otras deducciones', max_digits=18, decimal_places=2, default=Decimal('0'))
    net = models.DecimalField('Neto a pagar', max_digits=18, decimal_places=2, default=Decimal('0'))
    employer_ss = models.DecimalField('SS empleador', max_digits=18, decimal_places=2, default=Decimal('0'))
    ift = models.DecimalField('IFT', max_digits=18, decimal_places=2, default=Decimal('0'))

    class Meta:
        verbose_name = 'Línea de nómina'
        verbose_name_plural = 'Líneas de nómina'

    def __str__(self):
        return f'{self.employee} {self.gross}'
