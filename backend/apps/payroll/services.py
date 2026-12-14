from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Employee, Payroll, PayrollLine
from apps.accounting.services import create_entry, get_account
from apps.taxes.services import calculate_iip, calculate_special_ss


def q2(v):
    return Decimal(v).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def next_payroll_number(company):
    prefix = 'NOM'
    last = Payroll.objects.filter(company=company, number__startswith=prefix).order_by('-id').first()
    seq = 1
    if last:
        try:
            seq = int(last.number.split('-')[-1]) + 1
        except ValueError:
            seq = last.id + 1
    return f'{prefix}-{seq:06d}'


@transaction.atomic
def calculate_payroll(company, month, year, date, employees=None, user=None):
    employees = employees or Employee.objects.filter(company=company, active=True)
    payroll = Payroll.objects.create(
        company=company, number=next_payroll_number(company), month=month, year=year, date=date,
    )
    gross_total = deductions_total = net_total = ss_total = ift_total = Decimal('0')
    for emp in employees:
        base = Decimal(emp.base_salary or 0)
        days = Decimal('30')
        other = Decimal('0')
        overtime = Decimal('0')
        absence = Decimal('0')
        gross = q2(base * days / Decimal('30') + other + overtime - absence)
        if gross < 0:
            gross = Decimal('0')
        iip = calculate_iip(company, gross, year)
        special = calculate_special_ss(gross)
        other_ded = Decimal('0')
        deductions = q2(iip + special + other_ded)
        net = q2(gross - deductions)
        employer_ss = q2(gross * Decimal('0.14'))
        ift = q2(gross * Decimal('0.05'))
        PayrollLine.objects.create(
            payroll=payroll, employee=emp, base_salary=base, days_worked=days,
            other_income=other, overtime=overtime, absence_discount=absence,
            gross=gross, iip=iip, special_ss=special, other_deductions=other_ded,
            net=net, employer_ss=employer_ss, ift=ift,
        )
        gross_total += gross
        deductions_total += deductions
        net_total += net
        ss_total += employer_ss
        ift_total += ift
    payroll.gross_total = q2(gross_total)
    payroll.deductions_total = q2(deductions_total)
    payroll.net_total = q2(net_total)
    payroll.employer_ss_total = q2(ss_total)
    payroll.ift_total = q2(ift_total)
    payroll.save()
    return payroll


@transaction.atomic
def post_payroll(payroll, user=None):
    if payroll.journal_entry_id:
        raise ValidationError('La nómina ya tiene asiento contable.')
    company = payroll.company
    salary_exp = get_account(company, '822.01') or get_account(company, '813') or get_account(company, None, 'EXPENSE')
    ss_exp = get_account(company, '822.02') or get_account(company, '850') or salary_exp
    ift_exp = get_account(company, '855') or salary_exp
    salaries_payable = get_account(company, '455.01') or get_account(company, '455') or get_account(company, None, 'LIABILITY')
    iip_payable = get_account(company, '440.0005') or get_account(company, '440') or get_account(company, None, 'LIABILITY')
    special_payable = get_account(company, '440.0006') or get_account(company, '440') or iip_payable
    ss_payable = get_account(company, '440.0008') or get_account(company, '440') or iip_payable
    ss_provision = get_account(company, '500.01') or get_account(company, '500') or ss_payable
    ift_payable = get_account(company, '440.0007') or get_account(company, '440') or iip_payable
    other_payable = get_account(company, '460.02') or get_account(company, '460') or get_account(company, None, 'LIABILITY')

    lines = []
    lines.append({'account': salary_exp, 'debit': payroll.gross_total, 'credit': Decimal('0'),
                  'description': f'Nómina {payroll.number}'})
    if payroll.employer_ss_total:
        lines.append({'account': ss_exp, 'debit': payroll.employer_ss_total, 'credit': Decimal('0'),
                      'description': f'Seguridad social {payroll.number}'})
    if payroll.ift_total:
        lines.append({'account': ift_exp, 'debit': payroll.ift_total, 'credit': Decimal('0'),
                      'description': f'Fuerza de trabajo {payroll.number}'})
    lines.append({'account': salaries_payable, 'credit': payroll.net_total, 'debit': Decimal('0'),
                  'description': f'Neto nómina {payroll.number}'})
    iip_total = sum((l.iip for l in payroll.lines.all()), Decimal('0'))
    special_total = sum((l.special_ss for l in payroll.lines.all()), Decimal('0'))
    other_total = sum((l.other_deductions for l in payroll.lines.all()), Decimal('0'))
    if iip_total:
        lines.append({'account': iip_payable, 'credit': iip_total, 'debit': Decimal('0'),
                      'description': f'IIP nómina {payroll.number}'})
    if special_total:
        lines.append({'account': special_payable, 'credit': special_total, 'debit': Decimal('0'),
                      'description': f'Contribución especial SS {payroll.number}'})
    if other_total:
        lines.append({'account': other_payable, 'credit': other_total, 'debit': Decimal('0'),
                      'description': f'Otras deducciones {payroll.number}'})
    # 14% se divide en 12.5% al presupuesto y 1.5% a provisión
    ss_budget = q2(payroll.employer_ss_total * Decimal('12.5') / Decimal('14'))
    ss_prov = q2(payroll.employer_ss_total - ss_budget)
    if ss_budget:
        lines.append({'account': ss_payable, 'credit': ss_budget, 'debit': Decimal('0'),
                      'description': f'SS por pagar {payroll.number}'})
    if ss_prov:
        lines.append({'account': ss_provision, 'credit': ss_prov, 'debit': Decimal('0'),
                      'description': f'Provisión SS {payroll.number}'})
    if payroll.ift_total:
        lines.append({'account': ift_payable, 'credit': payroll.ift_total, 'debit': Decimal('0'),
                      'description': f'IFT por pagar {payroll.number}'})
    entry = create_entry(company, payroll.date, f'Nómina {payroll.number}',
                         lines, source='PAYROLL', source_id=payroll.id, created_by=user)
    payroll.journal_entry = entry
    payroll.status = 'APPROVED'
    payroll.save(update_fields=['journal_entry', 'status'])
    return payroll


@transaction.atomic
def pay_payroll(payroll, date, user=None, bank_account=None):
    company = payroll.company
    date = date or timezone.localdate()
    if payroll.status not in ('APPROVED', 'DRAFT'):
        raise ValidationError('La nómina debe estar aprobada para pagarse.')
    if not payroll.journal_entry_id:
        post_payroll(payroll, user)
    cash = bank_account.account if bank_account and bank_account.account else (
        get_account(company, '109') or get_account(company, '101') or get_account(company, None, 'ASSET'))
    payable = get_account(company, '455.01') or get_account(company, '455') or get_account(company, None, 'LIABILITY')
    lines = [
        {'account': payable, 'debit': payroll.net_total, 'credit': Decimal('0'),
         'description': f'Pago nómina {payroll.number}'},
        {'account': cash, 'credit': payroll.net_total, 'debit': Decimal('0'),
         'description': f'Pago nómina {payroll.number}'},
    ]
    entry = create_entry(company, date, f'Pago nómina {payroll.number}', lines,
                         source='PAYROLL', source_id=payroll.id, created_by=user)
    payroll.payment_entry = entry
    payroll.status = 'PAID'
    payroll.save(update_fields=['payment_entry', 'status'])
    return payroll
