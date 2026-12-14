from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import CryptoWallet, CryptoTransaction
from apps.accounting.services import create_entry, get_account


def q2(v):
    return Decimal(v).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def q8(v):
    return Decimal(v).quantize(Decimal('0.00000001'), rounding=ROUND_HALF_UP)


def _asset_account(company, wallet):
    return wallet.account or get_account(company, '255') or get_account(company, '257') or get_account(company, None, 'ASSET')


def _cash_account(company, method='TRANSFER'):
    return get_account(company, '109' if method != 'CASH' else '101') or get_account(company, None, 'ASSET')


def _gain(company):
    return get_account(company, '924') or get_account(company, None, 'INCOME')


def _loss(company):
    return get_account(company, '839') or get_account(company, None, 'EXPENSE')


@transaction.atomic
def buy_crypto(company, wallet, date, quantity, unit_price, fee=Decimal('0'), reference='', user=None,
               method='TRANSFER'):
    quantity = Decimal(quantity)
    unit_price = Decimal(unit_price)
    if quantity <= 0:
        raise ValidationError('La cantidad debe ser mayor que cero.')
    total = q2(quantity * unit_price)
    fee = q2(fee)
    asset = _asset_account(company, wallet)
    cash = _cash_account(company, method)
    lines = [
        {'account': asset, 'debit': q2(total + fee), 'credit': Decimal('0'),
         'description': f'Compra {wallet.currency.code}', 'document': reference},
        {'account': cash, 'credit': q2(total + fee), 'debit': Decimal('0'),
         'description': f'Compra {wallet.currency.code}', 'document': reference},
    ]
    entry = create_entry(company, date, f'Compra {wallet.currency.code}', lines,
                         source='CRYPTO', source_id=wallet.id, created_by=user)
    old_qty = wallet.quantity
    old_cost = wallet.average_cost
    new_qty = old_qty + quantity
    new_cost = ((old_qty * old_cost) + (total + fee)) / new_qty if new_qty else Decimal('0')
    wallet.quantity = new_qty
    wallet.average_cost = q8(new_cost)
    wallet.save(update_fields=['quantity', 'average_cost'])
    return CryptoTransaction.objects.create(
        company=company, wallet=wallet, date=date, transaction_type='BUY',
        quantity=quantity, unit_price=unit_price, total_cup=total, fee=fee,
        reference=reference, journal_entry=entry,
    )


@transaction.atomic
def sell_crypto(company, wallet, date, quantity, unit_price, fee=Decimal('0'), reference='', user=None,
                method='TRANSFER'):
    quantity = Decimal(quantity)
    unit_price = Decimal(unit_price)
    if quantity <= 0:
        raise ValidationError('La cantidad debe ser mayor que cero.')
    if wallet.quantity < quantity:
        raise ValidationError(f'Cantidad insuficiente: disponible {wallet.quantity}.')
    proceeds = q2(quantity * unit_price)
    fee = q2(fee)
    cost = q2(quantity * wallet.average_cost)
    asset = _asset_account(company, wallet)
    cash = _cash_account(company, method)
    lines = [
        {'account': cash, 'debit': q2(proceeds - fee), 'credit': Decimal('0'),
         'description': f'Venta {wallet.currency.code}', 'document': reference},
        {'account': asset, 'credit': cost, 'debit': Decimal('0'),
         'description': f'Salida {wallet.currency.code}', 'document': reference},
    ]
    diff = q2(proceeds - fee - cost)
    if diff > 0:
        lines.append({'account': _gain(company), 'credit': diff, 'debit': Decimal('0'),
                      'description': f'Ganancia venta {wallet.currency.code}'})
    elif diff < 0:
        lines.append({'account': _loss(company), 'debit': -diff, 'credit': Decimal('0'),
                      'description': f'Pérdida venta {wallet.currency.code}'})
    entry = create_entry(company, date, f'Venta {wallet.currency.code}', lines,
                         source='CRYPTO', source_id=wallet.id, created_by=user)
    wallet.quantity = wallet.quantity - quantity
    if wallet.quantity == 0:
        wallet.average_cost = Decimal('0')
    wallet.save(update_fields=['quantity', 'average_cost'])
    return CryptoTransaction.objects.create(
        company=company, wallet=wallet, date=date, transaction_type='SELL',
        quantity=quantity, unit_price=unit_price, total_cup=proceeds, fee=fee,
        reference=reference, journal_entry=entry,
    )


@transaction.atomic
def receive_crypto_payment(company, wallet, date, invoice, quantity, unit_price, reference='', user=None):
    """Cobro de una factura de venta en criptoactivo (NEC 18)."""
    from apps.billing.models import Payment
    from apps.core.models import Currency
    quantity = Decimal(quantity)
    unit_price = Decimal(unit_price)
    value = q2(quantity * unit_price)
    invoice_rate = Decimal(invoice.exchange_rate or 1)
    balance_cup = q2(invoice.balance * invoice_rate)
    applied_cup = min(value, balance_cup)
    applied_invoice = q2(applied_cup / invoice_rate) if invoice_rate else applied_cup
    asset = _asset_account(company, wallet)
    cxc = invoice.contact.receivable_account or get_account(company, '135') or get_account(company, None, 'ASSET')
    lines = [
        {'account': asset, 'debit': value, 'credit': Decimal('0'),
         'description': f'Cobro cripto factura {invoice.number}', 'document': reference},
        {'account': cxc, 'credit': applied_cup, 'debit': Decimal('0'), 'contact': invoice.contact,
         'description': f'Cobro cripto factura {invoice.number}', 'document': reference},
    ]
    diff = q2(value - applied_cup)
    if diff > 0:
        lines.append({'account': _gain(company), 'credit': diff, 'debit': Decimal('0'),
                      'description': 'Diferencia de cambio cripto'})
    elif diff < 0:
        lines.append({'account': _loss(company), 'debit': -diff, 'credit': Decimal('0'),
                      'description': 'Diferencia de cambio cripto'})
    entry = create_entry(company, date, f'Cobro cripto factura {invoice.number}', lines,
                         source='CRYPTO', reference=invoice.number, source_id=invoice.id, created_by=user)
    old_qty = wallet.quantity
    old_cost = wallet.average_cost
    new_qty = old_qty + quantity
    wallet.quantity = new_qty
    wallet.average_cost = q8(((old_qty * old_cost) + value) / new_qty)
    wallet.save(update_fields=['quantity', 'average_cost'])
    crypto_tx = CryptoTransaction.objects.create(
        company=company, wallet=wallet, date=date, transaction_type='RECEIVE',
        quantity=quantity, unit_price=unit_price, total_cup=value, reference=reference, journal_entry=entry,
    )
    payment = Payment.objects.create(
        company=company, invoice=invoice, payment_type='RECEIPT', date=date,
        amount=applied_invoice, currency=invoice.currency, exchange_rate=invoice_rate,
        method='CRYPTO', reference=reference, journal_entry=entry,
        crypto_transaction=crypto_tx,
    )
    invoice.amount_paid = q2(invoice.amount_paid + applied_invoice)
    invoice.status = 'PAID' if invoice.amount_paid >= invoice.total - Decimal('0.01') else 'PARTIAL'
    invoice.save(update_fields=['amount_paid', 'status'])
    return payment


@transaction.atomic
def revalue_wallet(company, wallet, date, market_price, user=None):
    market_price = Decimal(market_price)
    if wallet.quantity <= 0:
        raise ValidationError('La billetera no tiene saldo.')
    old_value = q2(wallet.quantity * wallet.average_cost)
    new_value = q2(wallet.quantity * market_price)
    diff = q2(new_value - old_value)
    if diff == 0:
        raise ValidationError('No hay diferencia que registrar.')
    asset = _asset_account(company, wallet)
    lines = []
    if diff > 0:
        lines = [
            {'account': asset, 'debit': diff, 'credit': Decimal('0'), 'description': 'Revaluación cripto'},
            {'account': _gain(company), 'credit': diff, 'debit': Decimal('0'), 'description': 'Ganancia por revaluación cripto'},
        ]
    else:
        lines = [
            {'account': _loss(company), 'debit': -diff, 'credit': Decimal('0'), 'description': 'Pérdida por revaluación cripto'},
            {'account': asset, 'credit': -diff, 'debit': Decimal('0'), 'description': 'Revaluación cripto'},
        ]
    entry = create_entry(company, date, f'Revaluación {wallet.currency.code}', lines,
                         source='CRYPTO', source_id=wallet.id, created_by=user)
    wallet.average_cost = q8(market_price)
    wallet.save(update_fields=['average_cost'])
    return CryptoTransaction.objects.create(
        company=company, wallet=wallet, date=date, transaction_type='REVALUATION',
        quantity=wallet.quantity, unit_price=market_price, total_cup=new_value,
        journal_entry=entry,
    )
