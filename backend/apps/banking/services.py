from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import BankAccount, BankTransaction, Reconciliation
from apps.accounting.services import create_entry, get_account


@transaction.atomic
def create_transaction(company, bank_account, date, description, transaction_type,
                       amount, reference='', contra_account=None, user=None, create_entry_flag=True):
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError('El importe debe ser mayor que cero.')
    debit = amount if transaction_type in ('DEPOSIT', 'TRANSFER_IN', 'INTEREST') else Decimal('0')
    credit = amount if transaction_type in ('WITHDRAWAL', 'TRANSFER_OUT', 'FEE') else Decimal('0')
    entry = None
    if create_entry_flag and bank_account.account:
        if not contra_account:
            if transaction_type == 'FEE':
                contra_account = get_account(company, '835.02') or get_account(company, '835') or get_account(company, None, 'EXPENSE')
            elif transaction_type == 'INTEREST':
                contra_account = get_account(company, '920') or get_account(company, None, 'INCOME')
            else:
                contra_account = get_account(company, '950') or get_account(company, None, 'INCOME')
        lines = []
        if debit:
            lines.append({'account': bank_account.account, 'debit': debit, 'credit': Decimal('0'),
                          'description': description, 'document': reference})
            lines.append({'account': contra_account, 'credit': debit, 'debit': Decimal('0'),
                          'description': description, 'document': reference})
        else:
            lines.append({'account': contra_account, 'debit': credit, 'credit': Decimal('0'),
                          'description': description, 'document': reference})
            lines.append({'account': bank_account.account, 'credit': credit, 'debit': Decimal('0'),
                          'description': description, 'document': reference})
        entry = create_entry(company, date, description, lines, source='BANK',
                             reference=reference, source_id='', created_by=user)
    return BankTransaction.objects.create(
        company=company, bank_account=bank_account, date=date, description=description,
        reference=reference, transaction_type=transaction_type, debit=debit, credit=credit,
        journal_entry=entry,
    )


def calculate_reconciliation(company, bank_account, start, end, bank_balance):
    from django.db.models import Sum
    agg = bank_account.account.journal_lines.filter(
        entry__status='POSTED', entry__date__gte=start, entry__date__lte=end
    ).aggregate(d=Sum('debit_cup'), c=Sum('credit_cup')) if bank_account.account else {'d': Decimal('0'), 'c': Decimal('0')}
    book = Decimal(bank_account.opening_balance) + (agg['d'] or Decimal('0')) - (agg['c'] or Decimal('0'))
    return bank_balance - book, book
