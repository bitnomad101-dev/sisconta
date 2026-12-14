"""Base reutilizable para las pruebas del sistema.

Cada clase de prueba arranca con el catálogo contable y fiscal creado por
``seed_demo --no-demo`` (una sola vez por clase) y en cada método crea sus
propios terceros, productos y almacenes para que las pruebas sean
independientes entre sí.
"""
from datetime import date
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.db.models import Sum

from apps.core.models import Company, Currency, ExchangeRate
from apps.accounting.models import Account
from apps.contacts.models import Contact
from apps.inventory.models import Product, Stock, Warehouse
from apps.taxes.models import Tax


class BaseSiscontaTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', '--no-demo', verbosity=0)
        cls.company = Company.objects.get(code='DEMO001')
        cls.cup = Currency.objects.get(code='CUP')
        cls.usd = Currency.objects.get(code='USD')
        cls.btc = Currency.objects.get(code='BTC')
        cls.accounts = {a.code: a for a in Account.objects.filter(company=cls.company)}
        cls.taxes = {t.code: t for t in Tax.objects.filter(company=cls.company)}
        for rate_date, rate in ((date(2026, 1, 1), '24'), (date(2026, 2, 1), '30')):
            ExchangeRate.objects.get_or_create(
                currency=cls.usd, date=rate_date, source='MANUAL',
                defaults={'rate': Decimal(rate), 'note': 'Prueba'},
            )

    def setUp(self):
        self.warehouse = Warehouse.objects.create(
            company=self.company, name='Almacén de prueba', code='ALM-T')
        self.customer = Contact.objects.create(
            company=self.company, contact_type='CUSTOMER', name='Cliente de prueba',
            currency=self.cup, receivable_account=self.accounts['135.01'],
        )
        self.supplier = Contact.objects.create(
            company=self.company, contact_type='SUPPLIER', name='Proveedor de prueba',
            currency=self.cup, payable_account=self.accounts['405.01'],
        )
        self.product = Product.objects.create(
            company=self.company, code='P001', name='Producto de prueba',
            product_type='GOOD', unit='U', sale_price=Decimal('200'),
            purchase_price=Decimal('100'), cost=Decimal('100'),
            inventory_account=self.accounts['189.01'],
            income_account=self.accounts['900.01'],
            cost_account=self.accounts['814'],
            default_tax=self.taxes['IVS'], controls_inventory=True,
        )
        self.service = Product.objects.create(
            company=self.company, code='S001', name='Servicio de prueba',
            product_type='SERVICE', unit='H', sale_price=Decimal('500'),
            income_account=self.accounts['900.02'],
            purchase_account=self.accounts['860'],
            default_tax=self.taxes['ISERV'], controls_inventory=False,
        )
        Stock.objects.create(product=self.product, quantity=Decimal('0'), average_cost=Decimal('0'))

    # Utilidades ---------------------------------------------------------
    def assertEntryBalanced(self, entry):
        totals = entry.lines.aggregate(
            debit=Sum('debit_cup'), credit=Sum('credit_cup'))
        self.assertEqual(entry.status, 'POSTED')
        self.assertEqual(totals['debit'], totals['credit'])

    def entry_totals(self, entry):
        return entry.lines.aggregate(
            debit=Sum('debit_cup'), credit=Sum('credit_cup'))

    def line_amount(self, entry, account_code, field='debit_cup'):
        line = entry.lines.filter(account__code=account_code).aggregate(
            total=Sum(field))['total']
        return line or Decimal('0')
