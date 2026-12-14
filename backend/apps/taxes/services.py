from decimal import Decimal
from datetime import date
from django.db import transaction
from django.db.models import Sum, Q, F
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Tax, TaxScale, TaxDeclaration
from apps.accounting.services import create_entry, get_account


def get_scale(company, kind='MONTHLY', year=None):
    qs = TaxScale.objects.filter(active=True, kind=kind)
    if company:
        qs = qs.filter(Q(company=company) | Q(company__isnull=True))
    if year:
        qs = qs.filter(Q(year=year) | Q(year__isnull=True))
    return qs.order_by('-company_id', '-year').first()


def calculate_iip(company, monthly_income, year=None):
    scale = get_scale(company, 'MONTHLY', year)
    if not scale:
        return Decimal('0')
    base = max(Decimal('0'), Decimal(monthly_income) - scale.exempt_minimum)
    return scale.calculate(base)


def calculate_special_ss(monthly_income):
    """Contribución especial a la seguridad social: 5% hasta 15,000 y 10% del exceso."""
    income = Decimal(monthly_income)
    if income <= 15000:
        return (income * Decimal('0.05')).quantize(Decimal('0.01'))
    return (Decimal('15000') * Decimal('0.05') + (income - Decimal('15000')) * Decimal('0.10')).quantize(Decimal('0.01'))


def monthly_sales_summary(company, start, end):
    from apps.billing.models import Invoice, InvoiceLine
    qs = InvoiceLine.objects.filter(
        invoice__company=company, invoice__status__in=['ISSUED', 'PAID', 'PARTIAL'],
        invoice__invoice_type='SALE', invoice__date__gte=start, invoice__date__lte=end,
    )
    rows = qs.values('tax__id', 'tax__name', 'tax__rate', 'tax__account_id').annotate(
        base=Sum(F('subtotal') * F('invoice__exchange_rate')),
        tax_amount=Sum(F('tax_amount') * F('invoice__exchange_rate')),
    )
    return list(rows)


def create_declaration(company, tax, start, end, base_amount, amount, due_date=None, journal_entry=None):
    return TaxDeclaration.objects.create(
        company=company, tax=tax, period_start=start, period_end=end,
        base_amount=base_amount, rate=tax.rate, amount=amount,
        due_date=due_date, journal_entry=journal_entry,
    )


def _cash_account(company, bank_account=None):
    if bank_account and bank_account.account:
        return bank_account.account
    return (get_account(company, '109.01') or get_account(company, '101.01')
            or get_account(company, None, 'ASSET'))


@transaction.atomic
def file_declaration(declaration, user=None, entry_date=None):
    """Presenta una declaración.
    Los impuestos sobre ventas/servicios ya fueron acumulados como pasivo al
    facturar, por lo que solo se marca la declaración como presentada. El resto
    de tributos (utilidades, CTDL, etc.) se reconocen contra gasto.
    """
    if declaration.status == 'PAID':
        raise ValidationError('La declaración ya está pagada.')
    if declaration.journal_entry_id:
        return declaration
    company = declaration.company
    tax = declaration.tax
    if tax.tax_type in ('SALES', 'SERVICES'):
        declaration.status = 'FILED'
        declaration.save(update_fields=['status'])
        return declaration
    expense = get_account(company, '855') or get_account(company, None, 'EXPENSE')
    liability = tax.account or get_account(company, '440.0009') or get_account(company, None, 'LIABILITY')
    entry_date = entry_date or timezone.localdate()
    entry = create_entry(
        company, entry_date, f'Declaración {tax.name} {declaration.period_start} - {declaration.period_end}',
        [
            {'account': expense, 'debit': declaration.amount, 'credit': Decimal('0'),
             'description': f'Gasto {tax.name}'},
            {'account': liability, 'credit': declaration.amount, 'debit': Decimal('0'),
             'description': f'Impuesto por pagar {tax.name}'},
        ],
        source='TAX', reference=f'TAX-{declaration.id}', source_id=declaration.id, created_by=user,
    )
    declaration.journal_entry = entry
    declaration.status = 'FILED'
    declaration.save(update_fields=['journal_entry', 'status'])
    return declaration


@transaction.atomic
def pay_declaration(declaration, date=None, bank_account=None, user=None):
    if declaration.status == 'PAID':
        raise ValidationError('La declaración ya está pagada.')
    if not declaration.journal_entry_id:
        file_declaration(declaration, user, entry_date=date)
    company = declaration.company
    tax = declaration.tax
    liability = tax.account or get_account(company, '440.0009') or get_account(company, None, 'LIABILITY')
    cash = _cash_account(company, bank_account)
    date = date or timezone.localdate()
    entry = create_entry(
        company, date, f'Pago {tax.name} {declaration.period_start} - {declaration.period_end}',
        [
            {'account': liability, 'debit': declaration.amount, 'credit': Decimal('0'),
             'description': f'Pago {tax.name}'},
            {'account': cash, 'credit': declaration.amount, 'debit': Decimal('0'),
             'description': f'Pago {tax.name}'},
        ],
        source='TAX', reference=f'TAX-{declaration.id}', source_id=declaration.id, created_by=user,
    )
    declaration.payment_entry = entry
    declaration.status = 'PAID'
    declaration.save(update_fields=['payment_entry', 'status'])
    return declaration
