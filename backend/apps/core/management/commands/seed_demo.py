from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from apps.core.models import Company, CompanyMembership, Currency, ExchangeRate
from apps.accounting.models import Account, FiscalYear
from apps.core.data.accounts import CHART
from apps.taxes.models import Tax, TaxScale, TaxBracket
from apps.contacts.models import Contact
from apps.inventory.models import Warehouse, Product, Stock
from apps.billing.services import create_invoice, register_payment
from apps.payroll.models import Employee
from apps.payroll.services import calculate_payroll, post_payroll

User = get_user_model()

TAXES = [
    ('IVS', 'Impuesto sobre las ventas', 'SALES', Decimal('10'), 'SALES', '440.0001', True),
    ('ISERV', 'Impuesto sobre los servicios', 'SERVICES', Decimal('10'), 'SALES', '440.0002', True),
    ('IU', 'Impuesto sobre utilidades', 'PROFIT', Decimal('35'), 'PROFIT', '440.0003', False),
    ('CTDL', 'Contribución territorial para el desarrollo local', 'LOCAL', Decimal('1'), 'SALES', '440.0004', False),
    ('IIP', 'Impuesto sobre ingresos personales', 'PERSONAL_INCOME', Decimal('0'), 'PAYROLL', '440.0005', False),
    ('CESS', 'Contribución especial a la seguridad social', 'SPECIAL_SS', Decimal('0'), 'PAYROLL', '440.0006', False),
    ('IFT', 'Impuesto por utilización de la fuerza de trabajo', 'LABOR', Decimal('5'), 'PAYROLL', '440.0007', False),
    ('SS', 'Contribución a la seguridad social', 'SOCIAL_SECURITY', Decimal('14'), 'PAYROLL', '440.0008', False),
]

ANNUAL_BRACKETS = [
    (0, 25000, 5), (25000, 50000, 10), (50000, 100000, 15), (100000, 200000, 20),
    (200000, 350000, 25), (350000, 500000, 30), (500000, 650000, 35),
    (650000, 800000, 40), (800000, 1000000, 45), (1000000, None, 50),
]
MONTHLY_BRACKETS = [
    (0, 2083.33, 5), (2083.33, 4166.67, 10), (4166.67, 8333.33, 15),
    (8333.33, 16666.67, 20), (16666.67, 29166.67, 25), (29166.67, 41666.67, 30),
    (41666.67, 54166.67, 35), (54166.67, 66666.67, 40), (66666.67, 83333.33, 45),
    (83333.33, None, 50),
]


class Command(BaseCommand):
    help = 'Crea datos iniciales y un negocio de demostración'

    def add_arguments(self, parser):
        parser.add_argument('--no-demo', action='store_true', help='Solo crear estructura y catálogos')

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Creando monedas...')
        currencies = {}
        for code, name, symbol, decimals, crypto in [
            ('CUP', 'Peso cubano', '$', 2, False),
            ('USD', 'Dólar estadounidense', '$', 2, False),
            ('EUR', 'Euro', '€', 2, False),
            ('MLC', 'Moneda libremente convertible', 'MLC', 2, False),
            ('BTC', 'Bitcoin', '₿', 8, True),
            ('USDT', 'Tether USD', '₮', 2, True),
        ]:
            obj, _ = Currency.objects.get_or_create(code=code, defaults={
                'name': name, 'symbol': symbol, 'decimals': decimals, 'is_crypto': crypto,
            })
            currencies[code] = obj
        cup = currencies['CUP']
        for code, rate in [('USD', Decimal('24')), ('EUR', Decimal('26')), ('MLC', Decimal('24'))]:
            ExchangeRate.objects.get_or_create(currency=currencies[code], date=date.today(),
                                               source='BCC', defaults={'rate': rate, 'note': 'Tasa oficial segmento I'})
        ExchangeRate.objects.get_or_create(currency=currencies['USD'], date=date.today(),
                                           source='INFORMAL', defaults={'rate': Decimal('890'), 'note': 'Mercado informal (referencia)'})
        ExchangeRate.objects.get_or_create(currency=currencies['BTC'], date=date.today(),
                                           source='MANUAL', defaults={'rate': Decimal('85000000'), 'note': 'Referencia manual'})

        self.stdout.write('Creando usuario administrador...')
        admin, created = User.objects.get_or_create(username='admin', defaults={
            'email': 'admin@sisconta.local', 'first_name': 'Administrador', 'is_staff': True, 'is_superuser': True,
        })
        if created:
            admin.set_password('admin123')
            admin.save()

        company, _ = Company.objects.get_or_create(code='DEMO001', defaults={
            'name': 'MIPYME Demo S.R.L.', 'trade_name': 'Sisconta Demo',
            'address': 'Calle 23 #123, Vedado', 'municipality': 'Plaza de la Revolución',
            'province': 'La Habana', 'phone': '+53 5555 1234', 'email': 'demo@sisconta.local',
            'functional_currency': cup, 'fiscal_regime': 'MIPYME',
        })
        CompanyMembership.objects.get_or_create(user=admin, company=company, defaults={'role': 'admin'})
        if not company.functional_currency:
            company.functional_currency = cup
            company.save(update_fields=['functional_currency'])

        self.stdout.write('Creando nomenclador de cuentas...')
        accounts = {}
        for code, name, tipo, nature, postable, parent_code in CHART:
            parent = accounts.get(parent_code) if parent_code else None
            level = code.count('.') + 1
            if '.' in code:
                level = 3
            obj, _ = Account.objects.get_or_create(company=company, code=code, defaults={
                'name': name, 'account_type': tipo, 'nature': nature,
                'postable': postable, 'parent': parent, 'level': level,
            })
            accounts[code] = obj

        self.stdout.write('Creando ejercicios fiscales...')
        year = date.today().year
        for y in (year - 1, year, year + 1):
            FiscalYear.objects.get_or_create(company=company, start_date=date(y, 1, 1), defaults={
                'name': f'Ejercicio {y}', 'end_date': date(y, 12, 31),
            })

        self.stdout.write('Creando impuestos...')
        tax_objs = {}
        for code, name, tipo, rate, base, account_code, price_included in TAXES:
            obj, _ = Tax.objects.get_or_create(company=company, code=code, defaults={
                'name': name, 'tax_type': tipo, 'rate': rate, 'base': base,
                'account': accounts.get(account_code), 'price_included': price_included,
                'valid_from': date(2024, 1, 1),
            })
            tax_objs[code] = obj

        annual, _ = TaxScale.objects.get_or_create(company=None, name='Escala anual IIP (Ley 174/2024)',
                                                   defaults={'kind': 'ANNUAL', 'exempt_minimum': Decimal('39120')})
        if not annual.brackets.exists():
            for lo, hi, rate in ANNUAL_BRACKETS:
                TaxBracket.objects.create(scale=annual, lower_bound=lo, upper_bound=hi, rate=rate)
        monthly, _ = TaxScale.objects.get_or_create(company=None, name='Retención mensual IIP',
                                                    defaults={'kind': 'MONTHLY', 'exempt_minimum': Decimal('3260')})
        if not monthly.brackets.exists():
            for lo, hi, rate in MONTHLY_BRACKETS:
                TaxBracket.objects.create(scale=monthly, lower_bound=lo, upper_bound=hi, rate=rate)

        if options['no_demo']:
            self.stdout.write(self.style.SUCCESS('Catálogos creados. Empresa demo: DEMO001'))
            return

        self.stdout.write('Creando datos de demostración...')
        warehouse, _ = Warehouse.objects.get_or_create(company=company, name='Almacén principal',
                                                       defaults={'code': 'ALM1'})
        customer, _ = Contact.objects.get_or_create(company=company, name='Cliente Ejemplo S.A.', defaults={
            'contact_type': 'CUSTOMER', 'tax_id': 'NIT-123456', 'email': 'cliente@example.cu',
            'phone': '+53 5555 0001', 'currency': cup, 'credit_days': 30,
            'receivable_account': accounts.get('135.01'),
        })
        supplier, _ = Contact.objects.get_or_create(company=company, name='Proveedor Ejemplo', defaults={
            'contact_type': 'SUPPLIER', 'tax_id': 'NIT-654321', 'email': 'proveedor@example.cu',
            'currency': cup, 'credit_days': 15, 'payable_account': accounts.get('405.01'),
        })
        if not company.products.exists():
            p1 = Product.objects.create(company=company, code='P001', name='Café molido 500g',
                                        product_type='GOOD', unit='U', sale_price=Decimal('1200'),
                                        purchase_price=Decimal('800'), cost=Decimal('800'),
                                        inventory_account=accounts.get('189.01'),
                                        income_account=accounts.get('900.01'),
                                        cost_account=accounts.get('814'),
                                        default_tax=tax_objs.get('IVS'), controls_inventory=True)
            p2 = Product.objects.create(company=company, code='S001', name='Servicio de consultoría',
                                        product_type='SERVICE', unit='H', sale_price=Decimal('2500'),
                                        income_account=accounts.get('900.02'),
                                        purchase_account=accounts.get('860'),
                                        default_tax=tax_objs.get('ISERV'), controls_inventory=False)
            Stock.objects.create(product=p1, quantity=Decimal('0'), average_cost=Decimal('800'))
        else:
            p1 = company.products.filter(code='P001').first()
            p2 = company.products.filter(code='S001').first()

        if not company.invoices.exists() and p1:
            # Compra inicial
            create_invoice(company, 'PURCHASE', supplier, date.today() - timedelta(days=20),
                           date.today() - timedelta(days=5), cup, Decimal('1'), [
                               {'product': p1, 'description': 'Compra inicial de café', 'quantity': Decimal('100'),
                                'unit_price': Decimal('800'), 'discount_pct': Decimal('0'), 'tax': tax_objs.get('IVS')},
                           ], warehouse=warehouse, notes='Compra de demostración', user=admin)
            pur = company.invoices.filter(invoice_type='PURCHASE').first()
            register_payment(company, pur, 'PAYMENT', date.today() - timedelta(days=10), pur.total,
                             cup, Decimal('1'), method='TRANSFER', user=admin)
            # Venta
            create_invoice(company, 'SALE', customer, date.today() - timedelta(days=5),
                           date.today() + timedelta(days=25), cup, Decimal('1'), [
                               {'product': p1, 'description': 'Venta de café', 'quantity': Decimal('10'),
                                'unit_price': Decimal('1200'), 'discount_pct': Decimal('0'), 'tax': tax_objs.get('IVS')},
                               {'product': p2, 'description': 'Consultoría', 'quantity': Decimal('2'),
                                'unit_price': Decimal('2500'), 'discount_pct': Decimal('0'), 'tax': tax_objs.get('ISERV')},
                           ], warehouse=warehouse, notes='Venta de demostración', user=admin)
            sale = company.invoices.filter(invoice_type='SALE').first()
            register_payment(company, sale, 'RECEIPT', date.today() - timedelta(days=2),
                             (sale.total / 2).quantize(Decimal('0.01')), cup, Decimal('1'),
                             method='TRANSFER', user=admin)

        if not company.employees.exists():
            for n, salary in [('Ana Pérez', Decimal('9500')), ('Luis Gómez', Decimal('12500')),
                              ('María Ruiz', Decimal('18000'))]:
                Employee.objects.create(company=company, code=n[:3].upper() + str(Employee.objects.count() + 1),
                                        name=n, position='Operario', department='Producción',
                                        base_salary=salary, hire_date=date.today() - timedelta(days=365))
        if not company.payrolls.exists():
            today = date.today()
            payroll = calculate_payroll(company, today.month, today.year, today, user=admin)
            post_payroll(payroll, admin)

        self.stdout.write(self.style.SUCCESS('Datos de demostración creados.'))
        self.stdout.write('Usuario: admin / admin123 (cámbielo en producción)')
        self.stdout.write('Empresa: DEMO001 - MIPYME Demo S.R.L.')
