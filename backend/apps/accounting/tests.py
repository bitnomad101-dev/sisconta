from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.accounting.models import JournalEntry
from apps.accounting.services import create_entry, get_account, void_entry
from apps.core.testing import BaseSiscontaTest


class AccountingServiceTests(BaseSiscontaTest):
    def test_simple_entry_is_balanced_and_posted(self):
        entry = create_entry(
            self.company, date(2026, 1, 15), 'Aporte de capital',
            [
                {'account': self.accounts['101.01'], 'debit': Decimal('1000'), 'credit': Decimal('0')},
                {'account': self.accounts['500.01'], 'debit': Decimal('0'), 'credit': Decimal('1000')},
            ],
        )
        self.assertEntryBalanced(entry)
        self.assertEqual(self.line_amount(entry, '101.01', 'debit_cup'), Decimal('1000.00'))
        self.assertEqual(self.line_amount(entry, '500.01', 'credit_cup'), Decimal('1000.00'))

    def test_unbalanced_entry_is_rejected(self):
        with self.assertRaises(ValidationError):
            create_entry(
                self.company, date(2026, 1, 15), 'Asiento inválido',
                [
                    {'account': self.accounts['101.01'], 'debit': Decimal('100'), 'credit': Decimal('0')},
                    {'account': self.accounts['500.01'], 'debit': Decimal('0'), 'credit': Decimal('90')},
                ],
            )
        self.assertFalse(JournalEntry.objects.filter(description='Asiento inválido').exists())

    def test_void_foreign_currency_entry_reverses_exact_cup_values(self):
        entry = create_entry(
            self.company, date(2026, 1, 15), 'Ingreso en USD',
            [
                {'account': self.accounts['109.02'], 'debit': Decimal('100'), 'credit': Decimal('0'),
                 'currency': self.usd, 'exchange_rate': Decimal('24')},
                {'account': self.accounts['900.01'], 'debit': Decimal('0'), 'credit': Decimal('2400'),
                 'currency': self.cup},
            ],
        )
        self.assertEntryBalanced(entry)
        reversal = void_entry(entry, 'Prueba de reverso')

        entry.refresh_from_db()
        self.assertEqual(entry.status, 'VOID')
        self.assertEntryBalanced(reversal)
        # El reverso debe usar exactamente los importes en CUP originales.
        self.assertEqual(self.line_amount(reversal, '109.02', 'credit_cup'), Decimal('2400.00'))
        self.assertEqual(self.line_amount(reversal, '900.01', 'debit_cup'), Decimal('2400.00'))
        # La línea original no se altera.
        self.assertEqual(self.line_amount(entry, '109.02', 'debit_cup'), Decimal('2400.00'))

    def test_get_account_prefers_postable_child(self):
        self.assertEqual(get_account(self.company, '135').code, '135.01')
        self.assertEqual(get_account(self.company, '135.01').code, '135.01')
        self.assertEqual(get_account(self.company, 'NO-EXISTE', 'ASSET').code, '101.01')
