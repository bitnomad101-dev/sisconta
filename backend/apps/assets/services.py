from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import FixedAsset, DepreciationEntry
from apps.accounting.services import create_entry, get_account


@transaction.atomic
def depreciate_asset(asset, year, month, date, user=None):
    if asset.status != 'ACTIVE':
        raise ValidationError('El activo no está activo.')
    if DepreciationEntry.objects.filter(asset=asset, year=year, month=month).exists():
        raise ValidationError('Este activo ya fue depreciado en ese período.')
    amount = asset.monthly_depreciation
    remaining = asset.acquisition_cost - asset.residual_value - asset.accumulated_depreciation
    if amount > remaining:
        amount = remaining
    if amount <= 0:
        raise ValidationError('No queda importe por depreciar.')
    company = asset.company
    expense = asset.expense_account or get_account(company, '822.08') or get_account(company, '822') or get_account(company, None, 'EXPENSE')
    accum = asset.depreciation_account or get_account(company, '375.01') or get_account(company, '375') or get_account(company, None, 'ASSET')
    lines = [
        {'account': expense, 'debit': amount, 'credit': Decimal('0'),
         'description': f'Depreciación {asset.name} {month:02d}/{year}'},
        {'account': accum, 'credit': amount, 'debit': Decimal('0'),
         'description': f'Depreciación acumulada {asset.name}'},
    ]
    entry = create_entry(company, date, f'Depreciación {asset.code} {month:02d}/{year}', lines,
                         source='DEPRECIATION', source_id=asset.id, created_by=user)
    asset.accumulated_depreciation += amount
    if asset.accumulated_depreciation >= asset.acquisition_cost - asset.residual_value:
        asset.status = 'FULLY_DEPRECIATED'
    asset.save(update_fields=['accumulated_depreciation', 'status'])
    return DepreciationEntry.objects.create(
        company=company, asset=asset, date=date, month=month, year=year,
        amount=amount, accumulated_after=asset.accumulated_depreciation, journal_entry=entry,
    )


@transaction.atomic
def dispose_asset(asset, date, proceeds=Decimal('0'), cash_account=None, user=None, reason=''):
    if asset.status == 'DISPOSED':
        raise ValidationError('El activo ya fue dado de baja.')
    company = asset.company
    proceeds = Decimal(proceeds or 0)
    book = asset.book_value
    cash = cash_account or get_account(company, '109.01') or get_account(company, '101.01') or get_account(company, None, 'ASSET')
    accum = asset.depreciation_account or get_account(company, '375.01') or get_account(company, '375') or get_account(company, None, 'ASSET')
    asset_acc = asset.asset_account or get_account(company, '247') or get_account(company, '240') or get_account(company, None, 'ASSET')
    gain_acc = get_account(company, '924') or get_account(company, None, 'INCOME')
    loss_acc = get_account(company, '839') or get_account(company, None, 'EXPENSE')
    lines = []
    if proceeds:
        lines.append({'account': cash, 'debit': proceeds, 'credit': Decimal('0'),
                      'description': f'Baja de activo {asset.code}'})
    if asset.accumulated_depreciation:
        lines.append({'account': accum, 'debit': asset.accumulated_depreciation, 'credit': Decimal('0'),
                      'description': f'Depreciación acumulada {asset.code}'})
    lines.append({'account': asset_acc, 'credit': asset.acquisition_cost, 'debit': Decimal('0'),
                  'description': f'Baja de activo {asset.code}'})
    diff = proceeds - book
    if diff > 0:
        lines.append({'account': gain_acc, 'credit': diff, 'debit': Decimal('0'),
                      'description': f'Ganancia en baja de activo {asset.code}'})
    elif diff < 0:
        lines.append({'account': loss_acc, 'debit': -diff, 'credit': Decimal('0'),
                      'description': f'Pérdida en baja de activo {asset.code}'})
    entry = create_entry(company, date, f'Baja de activo {asset.code} {reason}', lines,
                         source='MANUAL', source_id=asset.id, created_by=user)
    asset.status = 'DISPOSED'
    asset.disposal_date = date
    asset.save(update_fields=['status', 'disposal_date'])
    return entry
