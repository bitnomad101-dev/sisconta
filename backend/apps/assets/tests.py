from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.assets.models import FixedAsset
from apps.assets.services import depreciate_asset, dispose_asset
from apps.core.testing import BaseSiscontaTest


class AssetsServiceTests(BaseSiscontaTest):
    def setUp(self):
        super().setUp()
        self.asset = FixedAsset.objects.create(
            company=self.company, code='AF001', name='Equipo de prueba',
            acquisition_date=date(2026, 1, 1),
            acquisition_cost=Decimal('12000'), residual_value=Decimal('0'),
            useful_life_years=10, method='STRAIGHT_LINE',
            asset_account=self.accounts['247'],
            depreciation_account=self.accounts['375.01'],
            expense_account=self.accounts['822.08'],
        )

    def test_monthly_depreciation_and_entry(self):
        self.assertEqual(self.asset.monthly_depreciation, Decimal('100.00'))
        depreciation = depreciate_asset(
            self.asset, 2026, 1, date(2026, 1, 31))
        self.asset.refresh_from_db()
        self.assertEqual(depreciation.amount, Decimal('100.00'))
        self.assertEqual(self.asset.accumulated_depreciation, Decimal('100.00'))
        self.assertEqual(self.asset.book_value, Decimal('11900.00'))
        self.assertEntryBalanced(depreciation.journal_entry)
        self.assertEqual(
            self.line_amount(depreciation.journal_entry, '822.08', 'debit_cup'), Decimal('100.00'))
        self.assertEqual(
            self.line_amount(depreciation.journal_entry, '375.01', 'credit_cup'), Decimal('100.00'))

    def test_duplicate_depreciation_is_rejected(self):
        depreciate_asset(self.asset, 2026, 1, date(2026, 1, 31))
        with self.assertRaises(ValidationError):
            depreciate_asset(self.asset, 2026, 1, date(2026, 1, 31))

    def test_dispose_asset_with_gain(self):
        depreciate_asset(self.asset, 2026, 1, date(2026, 1, 31))
        self.asset.refresh_from_db()
        entry = dispose_asset(
            self.asset, date(2026, 2, 1), proceeds=Decimal('12000'),
            cash_account=self.accounts['109.01'], reason='Venta',
        )
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, 'DISPOSED')
        self.assertEqual(self.asset.disposal_date, date(2026, 2, 1))
        self.assertEntryBalanced(entry)
        self.assertEqual(self.line_amount(entry, '109.01', 'debit_cup'), Decimal('12000.00'))
        self.assertEqual(self.line_amount(entry, '375.01', 'debit_cup'), Decimal('100.00'))
        self.assertEqual(self.line_amount(entry, '247', 'credit_cup'), Decimal('12000.00'))
        self.assertEqual(self.line_amount(entry, '924', 'credit_cup'), Decimal('100.00'))

    def test_dispose_asset_with_loss(self):
        entry = dispose_asset(
            self.asset, date(2026, 2, 1), proceeds=Decimal('10000'),
            cash_account=self.accounts['109.01'], reason='Obsolescencia',
        )
        self.assertEntryBalanced(entry)
        self.assertEqual(self.line_amount(entry, '839', 'debit_cup'), Decimal('2000.00'))
        self.assertEqual(self.line_amount(entry, '247', 'credit_cup'), Decimal('12000.00'))

    def test_cannot_depreciate_disposed_asset(self):
        dispose_asset(self.asset, date(2026, 2, 1))
        with self.assertRaises(ValidationError):
            depreciate_asset(self.asset, 2026, 2, date(2026, 2, 28))
