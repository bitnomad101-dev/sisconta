from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.core.testing import BaseSiscontaTest
from apps.payroll.models import Employee
from apps.payroll.services import calculate_payroll, pay_payroll, post_payroll
from apps.taxes.services import calculate_iip, calculate_special_ss


class PayrollServiceTests(BaseSiscontaTest):
    def setUp(self):
        super().setUp()
        self.employee1 = Employee.objects.create(
            company=self.company, code='E001', name='Ana Pérez', base_salary=Decimal('9500'),
            hire_date=date(2025, 1, 1),
        )
        self.employee2 = Employee.objects.create(
            company=self.company, code='E002', name='Luis Gómez', base_salary=Decimal('12500'),
            hire_date=date(2025, 1, 1),
        )

    def test_calculate_payroll_deductions_and_totals(self):
        payroll = calculate_payroll(
            self.company, 5, 2026, date(2026, 5, 31),
            employees=[self.employee1, self.employee2],
        )
        self.assertEqual(payroll.gross_total, Decimal('22000.00'))
        line1 = payroll.lines.get(employee=self.employee1)
        line2 = payroll.lines.get(employee=self.employee2)
        expected_iip1 = calculate_iip(self.company, Decimal('9500'), 2026)
        expected_iip2 = calculate_iip(self.company, Decimal('12500'), 2026)
        self.assertEqual(line1.iip, expected_iip1)
        self.assertEqual(line2.iip, expected_iip2)
        self.assertEqual(line1.special_ss, calculate_special_ss(Decimal('9500')))
        self.assertEqual(line2.special_ss, calculate_special_ss(Decimal('12500')))
        self.assertEqual(line1.net, line1.gross - line1.iip - line1.special_ss)
        self.assertEqual(line2.net, line2.gross - line2.iip - line2.special_ss)
        self.assertEqual(payroll.net_total, line1.net + line2.net)
        self.assertEqual(
            payroll.deductions_total,
            line1.iip + line1.special_ss + line2.iip + line2.special_ss,
        )
        self.assertEqual(payroll.employer_ss_total, Decimal('3080.00'))
        self.assertEqual(payroll.ift_total, Decimal('1100.00'))

    def test_post_payroll_creates_balanced_entry(self):
        payroll = calculate_payroll(
            self.company, 5, 2026, date(2026, 5, 31),
            employees=[self.employee1, self.employee2],
        )
        post_payroll(payroll)
        payroll.refresh_from_db()
        self.assertEqual(payroll.status, 'APPROVED')
        self.assertIsNotNone(payroll.journal_entry)
        self.assertEntryBalanced(payroll.journal_entry)
        self.assertEqual(
            self.line_amount(payroll.journal_entry, '822.01', 'debit_cup'),
            payroll.gross_total,
        )
        self.assertEqual(
            self.line_amount(payroll.journal_entry, '822.02', 'debit_cup'),
            payroll.employer_ss_total,
        )
        self.assertEqual(
            self.line_amount(payroll.journal_entry, '855', 'debit_cup'),
            payroll.ift_total,
        )
        self.assertEqual(
            self.line_amount(payroll.journal_entry, '455.01', 'credit_cup'),
            payroll.net_total,
        )
        with self.assertRaises(ValidationError):
            post_payroll(payroll)

    def test_pay_payroll_creates_payment_entry(self):
        payroll = calculate_payroll(
            self.company, 5, 2026, date(2026, 5, 31),
            employees=[self.employee1, self.employee2],
        )
        pay_payroll(payroll, date(2026, 6, 5))
        payroll.refresh_from_db()
        self.assertEqual(payroll.status, 'PAID')
        self.assertIsNotNone(payroll.journal_entry)
        self.assertIsNotNone(payroll.payment_entry)
        self.assertEntryBalanced(payroll.payment_entry)
        self.assertEqual(
            self.line_amount(payroll.payment_entry, '455.01', 'debit_cup'),
            payroll.net_total,
        )
        self.assertEqual(
            self.line_amount(payroll.payment_entry, '109.01', 'credit_cup'),
            payroll.net_total,
        )

    def test_pay_payroll_without_date_uses_today(self):
        payroll = calculate_payroll(
            self.company, 6, 2026, date(2026, 6, 30),
            employees=[self.employee1],
        )
        pay_payroll(payroll, None)
        payroll.refresh_from_db()
        self.assertEqual(payroll.status, 'PAID')
        self.assertIsNotNone(payroll.payment_entry)
