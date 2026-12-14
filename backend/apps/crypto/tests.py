from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.billing.services import create_invoice
from apps.core.testing import BaseSiscontaTest
from apps.crypto.models import CryptoWallet
from apps.crypto.services import (buy_crypto, receive_crypto_payment,
                                  revalue_wallet, sell_crypto)


class CryptoServiceTests(BaseSiscontaTest):
    def setUp(self):
        super().setUp()
        self.wallet = CryptoWallet.objects.create(
            company=self.company, name='Billetera BTC', currency=self.btc,
            account=self.accounts['255.01'],
        )

    def test_buy_crypto_updates_wallet_and_entry(self):
        tx = buy_crypto(
            self.company, self.wallet, date(2026, 1, 10),
            quantity=Decimal('1'), unit_price=Decimal('50000'), fee=Decimal('100'),
            reference='BUY-1',
        )
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.quantity, Decimal('1'))
        self.assertEqual(self.wallet.average_cost, Decimal('50100'))
        self.assertEqual(tx.total_cup, Decimal('50000.00'))
        self.assertEqual(tx.fee, Decimal('100.00'))
        self.assertEntryBalanced(tx.journal_entry)
        self.assertEqual(
            self.line_amount(tx.journal_entry, '255.01', 'debit_cup'), Decimal('50100.00'))
        self.assertEqual(
            self.line_amount(tx.journal_entry, '109.01', 'credit_cup'), Decimal('50100.00'))

    def test_revalue_wallet_registers_gain(self):
        buy_crypto(self.company, self.wallet, date(2026, 1, 10),
                   quantity=Decimal('1'), unit_price=Decimal('50000'))
        tx = revalue_wallet(
            self.company, self.wallet, date(2026, 1, 31), Decimal('60000'))
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.average_cost, Decimal('60000'))
        self.assertEntryBalanced(tx.journal_entry)
        self.assertEqual(
            self.line_amount(tx.journal_entry, '255.01', 'debit_cup'), Decimal('10000.00'))
        self.assertEqual(
            self.line_amount(tx.journal_entry, '924', 'credit_cup'), Decimal('10000.00'))

    def test_sell_crypto_registers_gain_and_updates_quantity(self):
        buy_crypto(self.company, self.wallet, date(2026, 1, 10),
                   quantity=Decimal('1'), unit_price=Decimal('50000'), fee=Decimal('100'))
        tx = sell_crypto(
            self.company, self.wallet, date(2026, 2, 10),
            quantity=Decimal('0.5'), unit_price=Decimal('70000'),
        )
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.quantity, Decimal('0.5'))
        self.assertEqual(self.wallet.average_cost, Decimal('50100'))
        self.assertEqual(tx.total_cup, Decimal('35000.00'))
        self.assertEntryBalanced(tx.journal_entry)
        self.assertEqual(
            self.line_amount(tx.journal_entry, '109.01', 'debit_cup'), Decimal('35000.00'))
        self.assertEqual(
            self.line_amount(tx.journal_entry, '255.01', 'credit_cup'), Decimal('25050.00'))
        self.assertEqual(
            self.line_amount(tx.journal_entry, '924', 'credit_cup'), Decimal('9950.00'))

    def test_sell_more_than_available_is_rejected(self):
        buy_crypto(self.company, self.wallet, date(2026, 1, 10),
                   quantity=Decimal('0.5'), unit_price=Decimal('50000'))
        with self.assertRaises(ValidationError):
            sell_crypto(self.company, self.wallet, date(2026, 2, 10),
                        quantity=Decimal('1'), unit_price=Decimal('60000'))

    def test_receive_crypto_payment_settles_invoice(self):
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.cup, Decimal('1'),
            [{'product': self.service, 'description': 'Consultoría',
              'quantity': Decimal('1'), 'unit_price': Decimal('500'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        payment = receive_crypto_payment(
            self.company, self.wallet, date(2026, 1, 20), invoice,
            quantity=Decimal('0.01'), unit_price=Decimal('55000'),
            reference='CRYPTO-1',
        )
        invoice.refresh_from_db()
        self.wallet.refresh_from_db()
        self.assertEqual(payment.method, 'CRYPTO')
        self.assertEqual(payment.amount, Decimal('550.00'))
        self.assertIsNotNone(payment.crypto_transaction)
        self.assertEqual(payment.crypto_transaction.transaction_type, 'RECEIVE')
        self.assertEqual(invoice.status, 'PAID')
        self.assertEqual(invoice.balance, Decimal('0.00'))
        self.assertEqual(self.wallet.quantity, Decimal('0.01'))
        self.assertEqual(self.wallet.average_cost, Decimal('55000'))
        self.assertEntryBalanced(payment.journal_entry)
        self.assertEqual(
            self.line_amount(payment.journal_entry, '255.01', 'debit_cup'), Decimal('550.00'))
        self.assertEqual(
            self.line_amount(payment.journal_entry, '135.01', 'credit_cup'), Decimal('550.00'))
