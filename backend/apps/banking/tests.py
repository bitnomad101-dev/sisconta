from datetime import date
from decimal import Decimal

from apps.banking.models import BankAccount, Reconciliation
from apps.banking.services import calculate_reconciliation, create_transaction
from apps.core.testing import BaseSiscontaTest


class BankingServiceTests(BaseSiscontaTest):
    def setUp(self):
        super().setUp()
        self.bank_account = BankAccount.objects.create(
            company=self.company, name='Cuenta BANDEC', bank_name='BANDEC',
            number='1234567890', currency=self.cup,
            account=self.accounts['109.01'], opening_balance=Decimal('100'),
        )

    def test_deposit_withdrawal_and_fee_update_balance(self):
        deposit = create_transaction(
            self.company, self.bank_account, date(2026, 1, 5), 'Depósito inicial',
            'DEPOSIT', Decimal('1000'), contra_account=self.accounts['950.02'],
        )
        self.assertEntryBalanced(deposit.journal_entry)
        self.assertEqual(
            self.line_amount(deposit.journal_entry, '109.01', 'debit_cup'), Decimal('1000.00'))
        self.assertEqual(
            self.line_amount(deposit.journal_entry, '950.02', 'credit_cup'), Decimal('1000.00'))

        withdrawal = create_transaction(
            self.company, self.bank_account, date(2026, 1, 10), 'Pago de alquiler',
            'WITHDRAWAL', Decimal('200'), contra_account=self.accounts['822.03'],
        )
        self.assertEntryBalanced(withdrawal.journal_entry)
        self.assertEqual(
            self.line_amount(withdrawal.journal_entry, '822.03', 'debit_cup'), Decimal('200.00'))
        self.assertEqual(
            self.line_amount(withdrawal.journal_entry, '109.01', 'credit_cup'), Decimal('200.00'))

        fee = create_transaction(
            self.company, self.bank_account, date(2026, 1, 20), 'Comisión bancaria',
            'FEE', Decimal('50'),
        )
        self.assertEntryBalanced(fee.journal_entry)
        self.assertEqual(
            self.line_amount(fee.journal_entry, '835.02', 'debit_cup'), Decimal('50.00'))
        self.assertEqual(
            self.line_amount(fee.journal_entry, '109.01', 'credit_cup'), Decimal('50.00'))

        self.assertEqual(self.bank_account.balance, Decimal('850.00'))

    def test_interest_is_income(self):
        tx = create_transaction(
            self.company, self.bank_account, date(2026, 1, 25), 'Intereses',
            'INTEREST', Decimal('30'),
        )
        self.assertEntryBalanced(tx.journal_entry)
        self.assertEqual(
            self.line_amount(tx.journal_entry, '109.01', 'debit_cup'), Decimal('30.00'))
        self.assertEqual(
            self.line_amount(tx.journal_entry, '920.01', 'credit_cup'), Decimal('30.00'))

    def test_calculate_reconciliation(self):
        create_transaction(
            self.company, self.bank_account, date(2026, 1, 5), 'Depósito',
            'DEPOSIT', Decimal('1000'), contra_account=self.accounts['950.02'],
        )
        create_transaction(
            self.company, self.bank_account, date(2026, 1, 10), 'Retiro',
            'WITHDRAWAL', Decimal('200'), contra_account=self.accounts['822.03'],
        )
        difference, book_balance = calculate_reconciliation(
            self.company, self.bank_account, date(2026, 1, 1), date(2026, 1, 31),
            Decimal('900'),
        )
        self.assertEqual(book_balance, Decimal('900.00'))
        self.assertEqual(difference, Decimal('0.00'))

        reconciliation = Reconciliation.objects.create(
            company=self.company, bank_account=self.bank_account,
            period_start=date(2026, 1, 1), period_end=date(2026, 1, 31),
            bank_balance=Decimal('900'), book_balance=book_balance,
            difference=difference, status='CLOSED',
        )
        self.assertEqual(reconciliation.difference, Decimal('0.00'))
        self.assertEqual(reconciliation.status, 'CLOSED')
