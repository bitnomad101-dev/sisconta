from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.billing.services import create_invoice
from apps.core.testing import BaseSiscontaTest
from apps.taxes.services import (calculate_iip, calculate_special_ss,
                                 create_declaration, file_declaration,
                                 monthly_sales_summary, pay_declaration)


class TaxesServiceTests(BaseSiscontaTest):
    def test_calculate_iip_uses_monthly_progressive_scale(self):
        self.assertEqual(calculate_iip(self.company, Decimal('3260'), 2026), Decimal('0.00'))
        base = Decimal('6260')
        expected = (
            Decimal('2083.33') * Decimal('0.05')
            + (Decimal('4166.67') - Decimal('2083.33')) * Decimal('0.10')
            + (base - Decimal('4166.67')) * Decimal('0.15')
        ).quantize(Decimal('0.01'))
        self.assertEqual(calculate_iip(self.company, Decimal('9520'), 2026), expected)

    def test_calculate_special_social_security(self):
        self.assertEqual(calculate_special_ss(Decimal('10000')), Decimal('500.00'))
        self.assertEqual(calculate_special_ss(Decimal('15000')), Decimal('750.00'))
        self.assertEqual(calculate_special_ss(Decimal('20000')), Decimal('1250.00'))

    def test_monthly_sales_summary_includes_partial_invoices(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Servicio',
              'quantity': Decimal('1'), 'unit_price': Decimal('500'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        invoice.status = 'PARTIAL'
        invoice.save(update_fields=['status'])
        rows = monthly_sales_summary(
            self.company, date(2026, 1, 1), date(2026, 1, 31))
        row = next(r for r in rows if r['tax__name'] == self.taxes['ISERV'].name)
        self.assertEqual(row['base'], Decimal('500.00'))
        self.assertEqual(row['tax_amount'], Decimal('50.00'))

    def test_file_and_pay_profit_declaration(self):
        declaration = create_declaration(
            self.company, self.taxes['IU'], date(2026, 1, 1), date(2026, 12, 31),
            base_amount=Decimal('10000'), amount=Decimal('3500'),
            due_date=date(2027, 3, 31),
        )
        self.assertEqual(declaration.status, 'DRAFT')
        file_declaration(declaration)
        declaration.refresh_from_db()
        self.assertEqual(declaration.status, 'FILED')
        self.assertIsNotNone(declaration.journal_entry)
        self.assertEntryBalanced(declaration.journal_entry)
        self.assertEqual(
            self.line_amount(declaration.journal_entry, '855', 'debit_cup'), Decimal('3500.00'))
        self.assertEqual(
            self.line_amount(declaration.journal_entry, '440.0003', 'credit_cup'), Decimal('3500.00'))

        pay_declaration(declaration, date(2027, 3, 15))
        declaration.refresh_from_db()
        self.assertEqual(declaration.status, 'PAID')
        self.assertIsNotNone(declaration.payment_entry)
        self.assertEntryBalanced(declaration.payment_entry)
        self.assertEqual(
            self.line_amount(declaration.payment_entry, '440.0003', 'debit_cup'), Decimal('3500.00'))
        self.assertEqual(
            self.line_amount(declaration.payment_entry, '109.01', 'credit_cup'), Decimal('3500.00'))

    def test_sales_tax_declaration_does_not_double_expense(self):
        declaration = create_declaration(
            self.company, self.taxes['IVS'], date(2026, 1, 1), date(2026, 1, 31),
            base_amount=Decimal('400'), amount=Decimal('40'),
        )
        file_declaration(declaration)
        declaration.refresh_from_db()
        self.assertEqual(declaration.status, 'FILED')
        self.assertIsNone(declaration.journal_entry)

        pay_declaration(declaration, date(2026, 2, 10))
        declaration.refresh_from_db()
        self.assertEqual(declaration.status, 'PAID')
        self.assertEntryBalanced(declaration.payment_entry)
        self.assertEqual(
            self.line_amount(declaration.payment_entry, '440.0001', 'debit_cup'), Decimal('40.00'))
        self.assertEqual(
            self.line_amount(declaration.payment_entry, '109.01', 'credit_cup'), Decimal('40.00'))

    def test_cannot_pay_twice(self):
        declaration = create_declaration(
            self.company, self.taxes['IVS'], date(2026, 1, 1), date(2026, 1, 31),
            base_amount=Decimal('400'), amount=Decimal('40'),
        )
        pay_declaration(declaration, date(2026, 2, 10))
        with self.assertRaises(ValidationError):
            pay_declaration(declaration, date(2026, 2, 11))
