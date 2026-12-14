from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Account, FiscalYear, JournalEntry, JournalLine


def get_exchange_rate(company, currency, date):
    """Obtiene la tasa más reciente para una moneda y fecha (CUP por unidad)."""
    from apps.core.models import ExchangeRate
    if currency is None or currency.code == (company.functional_currency.code if company.functional_currency else 'CUP'):
        return Decimal('1')
    rate = ExchangeRate.objects.filter(
        currency=currency, date__lte=date
    ).order_by('-date', '-id').first()
    if not rate:
        raise ValidationError(f'No existe tasa de cambio para {currency.code} en {date}.')
    return rate.rate


def next_entry_number(company):
    prefix = 'AS'
    last = JournalEntry.objects.filter(company=company, number__startswith=prefix).order_by('-id').first()
    if last:
        try:
            seq = int(last.number.replace(prefix, ''))
        except ValueError:
            seq = 0
        return f'{prefix}{seq + 1:06d}'
    return f'{prefix}000001'


def create_entry(company, date, description, lines, source='MANUAL', reference='', source_id='',
                 created_by=None, auto_post=True):
    """Crea un asiento con líneas. lines = [{'account': Account, 'debit': ..., 'credit': ...,
    'currency': Currency|None, 'exchange_rate': Decimal|None, 'contact': ...}]"""
    with transaction.atomic():
        entry = JournalEntry.objects.create(
            company=company, number=next_entry_number(company), date=date,
            description=description, source=source, reference=reference,
            source_id=str(source_id or ''), created_by=created_by,
        )
        total_debit = Decimal('0')
        total_credit = Decimal('0')
        for item in lines:
            currency = item.get('currency') or company.functional_currency
            rate = item.get('exchange_rate')
            if rate is None:
                rate = get_exchange_rate(company, currency, date)
            debit = Decimal(item.get('debit') or 0)
            credit = Decimal(item.get('credit') or 0)
            debit_cup = item.get('debit_cup')
            credit_cup = item.get('credit_cup')
            if debit_cup is None:
                debit_cup = (debit * rate).quantize(Decimal('0.01'))
            if credit_cup is None:
                credit_cup = (credit * rate).quantize(Decimal('0.01'))
            account = item['account']
            JournalLine.objects.create(
                entry=entry, account=account,
                description=item.get('description', ''),
                debit=debit, credit=credit, debit_cup=debit_cup, credit_cup=credit_cup,
                currency=currency, exchange_rate=rate,
                original_amount=debit if debit else credit,
                contact=item.get('contact'), cost_center=item.get('cost_center', ''),
                document=item.get('document', ''),
            )
            total_debit += debit_cup
            total_credit += credit_cup
        if abs(total_debit - total_credit) > Decimal('0.01'):
            raise ValidationError(
                f'Asiento desbalanceado: debe {total_debit} vs haber {total_credit}'
            )
        if auto_post:
            entry.status = 'POSTED'
            entry.posted_at = timezone.now()
            entry.save(update_fields=['status', 'posted_at'])
        return entry


def post_entry(entry, user=None):
    if entry.status == 'POSTED':
        return entry
    if not entry.is_balanced:
        raise ValidationError('No se puede contabilizar un asiento desbalanceado.')
    entry.status = 'POSTED'
    entry.posted_at = timezone.now()
    if user:
        entry.created_by = user
    entry.save(update_fields=['status', 'posted_at', 'created_by'])
    return entry


def void_entry(entry, reason=''):
    if entry.status == 'VOID':
        return entry
    if entry.status == 'DRAFT':
        entry.status = 'VOID'
        entry.save(update_fields=['status'])
        return entry
    # Reverso: se invierten los importes en moneda original y se conservan
    # los valores en moneda funcional para que el reverso sea exacto, incluso
    # en asientos con moneda extranjera.
    lines = []
    for line in entry.lines.all():
        lines.append({
            'account': line.account,
            'debit': line.credit,
            'credit': line.debit,
            'debit_cup': line.credit_cup,
            'credit_cup': line.debit_cup,
            'currency': line.currency,
            'exchange_rate': line.exchange_rate,
            'contact': line.contact,
            'description': f'Reverso {entry.number} {reason}',
        })
    reversal = create_entry(
        entry.company, timezone.localdate(), f'Reverso de {entry.number}. {reason}',
        lines, source=entry.source, reference=entry.reference,
        source_id=entry.source_id, auto_post=True,
    )
    entry.status = 'VOID'
    entry.save(update_fields=['status'])
    return reversal


def get_account(company, code, account_type=None):
    """Busca una cuenta por código y devuelve una cuenta que acepte movimientos.

    Si el código corresponde a una cuenta de agrupación (no postable), se
    devuelve su primera subcuenta postable. Esto permite que los servicios
    usen tanto códigos de grupo (p. ej. ``135``) como subcuentas concretas
    (``135.01``). Si no existe la cuenta y se indica ``account_type``, se
    devuelve la primera cuenta postable de ese tipo.
    """
    account = None
    if code:
        account = Account.objects.filter(company=company, code=code).first()
        if account and not account.postable:
            child = Account.objects.filter(
                company=company, parent=account, postable=True, active=True
            ).order_by('code').first()
            if child:
                return child
    if account:
        return account
    if account_type:
        return Account.objects.filter(
            company=company, account_type=account_type, postable=True, active=True
        ).order_by('code').first()
    return None
