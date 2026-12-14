from datetime import date
from decimal import Decimal

from apps.accounting.models import JournalEntry
from apps.billing.models import Invoice
from apps.billing.services import create_invoice, register_payment
from apps.core.testing import BaseSiscontaTest
from apps.inventory.models import Stock
from apps.inventory.services import register_movement


class BillingServiceTests(BaseSiscontaTest):
    def test_sale_invoice_posts_revenue_tax_and_cogs(self):
        register_movement(self.company, self.product, self.warehouse, 'IN',
                          Decimal('10'), date(2026, 1, 10), unit_cost=Decimal('100'))
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.product, 'description': 'Venta', 'quantity': Decimal('2'),
              'unit_price': Decimal('200'), 'discount_pct': Decimal('0'),
              'tax': self.taxes['IVS']}],
            warehouse=self.warehouse,
        )
        self.assertEqual(invoice.subtotal, Decimal('400.00'))
        self.assertEqual(invoice.tax_total, Decimal('40.00'))
        self.assertEqual(invoice.total, Decimal('440.00'))
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(self.line_amount(invoice.journal_entry, '135.01', 'debit_cup'), Decimal('440.00'))
        self.assertEqual(self.line_amount(invoice.journal_entry, '900.01', 'credit_cup'), Decimal('400.00'))
        self.assertEqual(self.line_amount(invoice.journal_entry, '440.0001', 'credit_cup'), Decimal('40.00'))

        cost_entry = JournalEntry.objects.get(
            company=self.company, source='INVENTORY', reference=invoice.number)
        self.assertEntryBalanced(cost_entry)
        self.assertEqual(self.line_amount(cost_entry, '814', 'debit_cup'), Decimal('200.00'))
        self.assertEqual(self.line_amount(cost_entry, '189.01', 'credit_cup'), Decimal('200.00'))

        stock = Stock.objects.get(product=self.product)
        self.assertEqual(stock.quantity, Decimal('8.0000'))
        self.assertEqual(stock.average_cost, Decimal('100.0000'))

    def test_full_receipt_marks_invoice_paid(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Consultoría', 'quantity': Decimal('1'),
              'unit_price': Decimal('500'), 'discount_pct': Decimal('0'),
              'tax': self.taxes['ISERV']}],
        )
        payment = register_payment(
            self.company, invoice, 'RECEIPT', date(2026, 1, 20), invoice.total,
            self.cup, Decimal('1'), method='TRANSFER',
        )
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PAID')
        self.assertEqual(invoice.amount_paid, invoice.total)
        self.assertEqual(invoice.balance, Decimal('0.00'))
        self.assertEntryBalanced(payment.journal_entry)
        self.assertEqual(
            self.line_amount(payment.journal_entry, '135.01', 'credit_cup'), invoice.total)

    def test_partial_receipt_marks_invoice_partial(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Consultoría', 'quantity': Decimal('1'),
              'unit_price': Decimal('500'), 'discount_pct': Decimal('0'),
              'tax': self.taxes['ISERV']}],
        )
        register_payment(
            self.company, invoice, 'RECEIPT', date(2026, 1, 20), Decimal('275'),
            self.cup, Decimal('1'), method='TRANSFER',
        )
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PARTIAL')
        self.assertEqual(invoice.amount_paid, Decimal('275.00'))
        self.assertEqual(invoice.balance, Decimal('275.00'))

    def test_purchase_invoice_updates_inventory_and_payable(self):
        invoice = create_invoice(
            self.company, 'PURCHASE', self.supplier, date(2026, 1, 10), date(2026, 1, 25),
            self.cup, Decimal('1'),
            [{'product': self.product, 'description': 'Compra', 'quantity': Decimal('5'),
              'unit_price': Decimal('120'), 'discount_pct': Decimal('0'),
              'tax': self.taxes['IVS']}],
            warehouse=self.warehouse,
        )
        self.assertEqual(invoice.subtotal, Decimal('600.00'))
        self.assertEqual(invoice.tax_total, Decimal('60.00'))
        self.assertEqual(invoice.total, Decimal('660.00'))
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(self.line_amount(invoice.journal_entry, '405.01', 'credit_cup'), Decimal('660.00'))
        self.assertEqual(self.line_amount(invoice.journal_entry, '189.01', 'debit_cup'), Decimal('660.00'))
        # El IVS de compras no es acreditable: no debe reducir el pasivo fiscal.
        self.assertEqual(self.line_amount(invoice.journal_entry, '440.0001', 'debit_cup'), Decimal('0.00'))

        stock = Stock.objects.get(product=self.product)
        self.assertEqual(stock.quantity, Decimal('5.0000'))
        self.assertEqual(stock.average_cost, Decimal('132.0000'))

        pay = register_payment(
            self.company, invoice, 'PAYMENT', date(2026, 1, 26), invoice.total,
            self.cup, Decimal('1'), method='TRANSFER',
        )
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PAID')
        self.assertEntryBalanced(pay.journal_entry)
        self.assertEqual(self.line_amount(pay.journal_entry, '405.01', 'debit_cup'), Decimal('660.00'))

    def test_purchase_service_expenses_non_creditable_tax(self):
        invoice = create_invoice(
            self.company, 'PURCHASE', self.supplier, date(2026, 1, 10), date(2026, 1, 25),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Consultoría recibida',
              'quantity': Decimal('1'), 'unit_price': Decimal('500'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        self.assertEqual(invoice.total, Decimal('550.00'))
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(self.line_amount(invoice.journal_entry, '405.01', 'credit_cup'), Decimal('550.00'))
        self.assertEqual(self.line_amount(invoice.journal_entry, '860', 'debit_cup'), Decimal('550.00'))
        self.assertFalse(invoice.lines.filter(cost_amount__gt=0).exists())

    def test_price_includes_tax(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Servicio con IVA incluido',
              'quantity': Decimal('1'), 'unit_price': Decimal('110'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
            price_includes_tax=True,
        )
        self.assertEqual(invoice.subtotal, Decimal('100.00'))
        self.assertEqual(invoice.tax_total, Decimal('10.00'))
        self.assertEqual(invoice.total, Decimal('110.00'))
        self.assertEntryBalanced(invoice.journal_entry)

    def test_foreign_currency_sale_and_fx_gain(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.usd, Decimal('24'),
            [{'product': self.service, 'description': 'Servicio USD',
              'quantity': Decimal('1'), 'unit_price': Decimal('100'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        self.assertEqual(invoice.total, Decimal('110.00'))
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '135.01', 'debit_cup'), Decimal('2640.00'))
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '900.02', 'credit_cup'), Decimal('2400.00'))
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '440.0002', 'credit_cup'), Decimal('240.00'))

        payment = register_payment(
            self.company, invoice, 'RECEIPT', date(2026, 2, 1), invoice.total,
            self.usd, Decimal('30'), method='TRANSFER',
        )
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PAID')
        self.assertEntryBalanced(payment.journal_entry)
        self.assertEqual(
            self.line_amount(payment.journal_entry, '109.02', 'debit_cup'), Decimal('3300.00'))
        self.assertEqual(
            self.line_amount(payment.journal_entry, '135.01', 'credit_cup'), Decimal('2640.00'))
        self.assertEqual(
            self.line_amount(payment.journal_entry, '924', 'credit_cup'), Decimal('660.00'))

    def test_foreign_currency_purchase_and_fx_loss(self):
        invoice = create_invoice(
            self.company, 'PURCHASE', self.supplier, date(2026, 1, 10), date(2026, 1, 25),
            self.usd, Decimal('24'),
            [{'product': self.service, 'description': 'Servicio USD',
              'quantity': Decimal('1'), 'unit_price': Decimal('100'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '405.01', 'credit_cup'), Decimal('2640.00'))
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '860', 'debit_cup'), Decimal('2640.00'))

        payment = register_payment(
            self.company, invoice, 'PAYMENT', date(2026, 2, 1), invoice.total,
            self.usd, Decimal('30'), method='TRANSFER',
        )
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PAID')
        self.assertEntryBalanced(payment.journal_entry)
        self.assertEqual(
            self.line_amount(payment.journal_entry, '405.01', 'debit_cup'), Decimal('2640.00'))
        self.assertEqual(
            self.line_amount(payment.journal_entry, '109.02', 'credit_cup'), Decimal('3300.00'))
        self.assertEqual(
            self.line_amount(payment.journal_entry, '839', 'debit_cup'), Decimal('660.00'))

    def test_foreign_currency_purchase_of_goods_capitalizes_in_cup(self):
        invoice = create_invoice(
            self.company, 'PURCHASE', self.supplier, date(2026, 1, 10), date(2026, 1, 25),
            self.usd, Decimal('24'),
            [{'product': self.product, 'description': 'Mercancía USD',
              'quantity': Decimal('2'), 'unit_price': Decimal('100'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['IVS']}],
            warehouse=self.warehouse,
        )
        self.assertEqual(invoice.total, Decimal('220.00'))
        self.assertEntryBalanced(invoice.journal_entry)
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '189.01', 'debit_cup'), Decimal('5280.00'))
        self.assertEqual(
            self.line_amount(invoice.journal_entry, '405.01', 'credit_cup'), Decimal('5280.00'))
        stock = Stock.objects.get(product=self.product)
        self.assertEqual(stock.quantity, Decimal('2.0000'))
        self.assertEqual(stock.average_cost, Decimal('2640.0000'))

    def test_invoice_number_sequence(self):
        first = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Uno', 'quantity': Decimal('1'),
              'unit_price': Decimal('100'), 'discount_pct': Decimal('0')}],
        )
        second = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 16), date(2026, 2, 16),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Dos', 'quantity': Decimal('1'),
              'unit_price': Decimal('100'), 'discount_pct': Decimal('0')}],
        )
        self.assertEqual(first.number, 'VTA-000001')
        self.assertEqual(second.number, 'VTA-000002')
        self.assertEqual(Invoice.objects.filter(company=self.company, invoice_type='SALE').count(), 2)
