from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Invoice, InvoiceLine, Payment
from apps.accounting.services import create_entry, get_account, get_exchange_rate
from apps.inventory.services import register_movement


def q2(value):
    return Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def next_invoice_number(company, invoice_type):
    prefix = 'VTA' if invoice_type == 'SALE' else 'CMP'
    last = Invoice.objects.filter(company=company, invoice_type=invoice_type, number__startswith=prefix).order_by('-id').first()
    seq = 1
    if last:
        try:
            seq = int(last.number.split('-')[-1]) + 1
        except ValueError:
            seq = last.id + 1
    return f'{prefix}-{seq:06d}'


def invoice_totals(lines_data, price_includes_tax=False):
    subtotal = Decimal('0')
    tax_total = Decimal('0')
    discount_total = Decimal('0')
    total = Decimal('0')
    computed = []
    for item in lines_data:
        qty = Decimal(item.get('quantity') or 0)
        price = Decimal(item.get('unit_price') or 0)
        discount = Decimal(item.get('discount_pct') or 0)
        gross = qty * price
        disc_amount = gross * discount / Decimal('100')
        base = gross - disc_amount
        tax = item.get('tax')
        rate = Decimal(tax.rate) if tax else Decimal('0')
        if price_includes_tax and rate:
            net = base / (Decimal('1') + rate / Decimal('100'))
            tax_amount = base - net
            base = net
        else:
            tax_amount = base * rate / Decimal('100')
        base = q2(base)
        tax_amount = q2(tax_amount)
        line_total = q2(base + tax_amount)
        computed.append({**item, 'subtotal': base, 'tax_amount': tax_amount, 'total': line_total,
                         'discount_amount': q2(disc_amount)})
        subtotal += base
        tax_total += tax_amount
        discount_total += disc_amount
        total += line_total
    return {
        'lines': computed,
        'subtotal': q2(subtotal),
        'tax_total': q2(tax_total),
        'discount_total': q2(discount_total),
        'total': q2(total),
    }


@transaction.atomic
def create_invoice(company, invoice_type, contact, date, due_date, currency, exchange_rate,
                   lines_data, warehouse=None, notes='', user=None, price_includes_tax=False,
                   reference=''):
    if not lines_data:
        raise ValidationError('La factura debe tener al menos una línea.')
    if contact.company_id != company.id:
        raise ValidationError('El tercero no pertenece a la empresa.')
    rate = Decimal(exchange_rate or 1)
    if rate <= 0:
        raise ValidationError('La tasa de cambio debe ser mayor que cero.')
    for index, item in enumerate(lines_data, start=1):
        if Decimal(item.get('quantity') or 0) <= 0:
            raise ValidationError(f'La cantidad de la línea {index} debe ser mayor que cero.')
        if Decimal(item.get('unit_price') or 0) < 0:
            raise ValidationError(f'El precio de la línea {index} no puede ser negativo.')
        discount = Decimal(item.get('discount_pct') or 0)
        if discount < 0 or discount > 100:
            raise ValidationError(f'El descuento de la línea {index} debe estar entre 0 y 100.')
    totals = invoice_totals(lines_data, price_includes_tax)
    invoice = Invoice.objects.create(
        company=company, invoice_type=invoice_type,
        number=next_invoice_number(company, invoice_type),
        contact=contact, date=date, due_date=due_date, currency=currency,
        exchange_rate=rate, warehouse=warehouse,
        status='ISSUED', subtotal=totals['subtotal'], discount_total=totals['discount_total'],
        tax_total=totals['tax_total'], total=totals['total'], notes=notes or reference,
    )
    for line_data in totals['lines']:
        InvoiceLine.objects.create(
            invoice=invoice, product=line_data.get('product'),
            description=line_data.get('description') or (line_data['product'].name if line_data.get('product') else ''),
            quantity=line_data.get('quantity') or 0, unit_price=line_data.get('unit_price') or 0,
            discount_pct=line_data.get('discount_pct') or 0, tax=line_data.get('tax'),
            subtotal=line_data['subtotal'], tax_amount=line_data['tax_amount'],
            total=line_data['total'],
        )

    # Cuentas por defecto
    if invoice_type == 'SALE':
        debit_account = contact.receivable_account or get_account(company, '135') or get_account(company, None, 'ASSET')
        revenue_default = get_account(company, '900') or get_account(company, None, 'INCOME')
        tax_default = get_account(company, '440.0001') or get_account(company, '440') or get_account(company, None, 'LIABILITY')
    else:
        debit_account = contact.payable_account or get_account(company, '405') or get_account(company, None, 'LIABILITY')
        purchase_default = (get_account(company, '860') or get_account(company, '822.09')
                            or get_account(company, None, 'EXPENSE'))

    entry_lines = []
    currency_meta = {'currency': currency, 'exchange_rate': rate}
    if invoice_type == 'SALE':
        entry_lines.append({
            'account': debit_account, 'debit': totals['total'], 'credit': Decimal('0'),
            'contact': contact, 'description': f'Factura {invoice.number}',
            'document': invoice.number, **currency_meta,
        })
        # Agrupar ingresos por cuenta
        revenue_by_account = {}
        tax_by_account = {}
        for line in invoice.lines.all():
            acc = (line.product.income_account if line.product and line.product.income_account else revenue_default)
            revenue_by_account[acc] = revenue_by_account.get(acc, Decimal('0')) + line.subtotal
            if line.tax:
                tacc = line.tax.account or tax_default
                tax_by_account[tacc] = tax_by_account.get(tacc, Decimal('0')) + line.tax_amount
        for acc, amount in revenue_by_account.items():
            entry_lines.append({'account': acc, 'credit': amount, 'debit': Decimal('0'),
                                'description': f'Ingreso factura {invoice.number}',
                                'document': invoice.number, **currency_meta})
        for acc, amount in tax_by_account.items():
            if amount:
                entry_lines.append({'account': acc, 'credit': amount, 'debit': Decimal('0'),
                                    'description': f'Impuesto factura {invoice.number}',
                                    'document': invoice.number, **currency_meta})
    else:
        entry_lines.append({
            'account': debit_account, 'credit': totals['total'], 'debit': Decimal('0'),
            'contact': contact, 'description': f'Compra {invoice.number}', 'document': invoice.number,
            **currency_meta,
        })
        for line in invoice.lines.all():
            product = line.product
            if product and product.controls_inventory and product.inventory_account:
                acc = product.inventory_account
            elif product and product.purchase_account:
                acc = product.purchase_account
            elif product and product.cost_account:
                acc = product.cost_account
            else:
                acc = purchase_default
            # El impuesto de compras no es acreditable: se incorpora al costo o gasto.
            entry_lines.append({
                'account': acc, 'debit': line.subtotal + line.tax_amount, 'credit': Decimal('0'),
                'description': line.description, 'document': invoice.number, **currency_meta,
            })

    entry = create_entry(
        company, date, f'{invoice.get_invoice_type_display()} {invoice.number} - {contact.name}',
        entry_lines, source='SALE' if invoice_type == 'SALE' else 'PURCHASE',
        reference=invoice.number, source_id=invoice.id, created_by=user, auto_post=True,
    )
    invoice.journal_entry = entry
    invoice.save(update_fields=['journal_entry'])

    # Inventario y costo de ventas
    if warehouse:
        cost_lines = []
        for line in invoice.lines.all():
            if not (line.product and line.product.controls_inventory):
                continue
            if invoice_type == 'SALE':
                mv = register_movement(company, line.product, warehouse, 'OUT', line.quantity, date,
                                       reference=invoice.number)
                line.cost_amount = mv.total_cost
                line.save(update_fields=['cost_amount'])
                if mv.total_cost:
                    cost_acc = line.product.cost_account or get_account(company, '814') or get_account(company, None, 'COST')
                    inv_acc = line.product.inventory_account or get_account(company, '189') or get_account(company, None, 'ASSET')
                    cost_lines.append({'account': cost_acc, 'debit': mv.total_cost, 'credit': Decimal('0'),
                                       'description': f'Costo venta {invoice.number}', 'document': invoice.number})
                    cost_lines.append({'account': inv_acc, 'credit': mv.total_cost, 'debit': Decimal('0'),
                                       'description': f'Salida inventario {invoice.number}', 'document': invoice.number})
            elif invoice_type == 'PURCHASE':
                unit_cost = ((line.subtotal + line.tax_amount) * rate / line.quantity) \
                    if line.quantity else line.unit_price * rate
                mv = register_movement(company, line.product, warehouse, 'IN', line.quantity, date,
                                       unit_cost=unit_cost, reference=invoice.number)
                line.cost_amount = mv.total_cost
                line.save(update_fields=['cost_amount'])
        if cost_lines:
            cost_entry = create_entry(
                company, date, f'Costo de ventas {invoice.number}', cost_lines,
                source='INVENTORY', reference=invoice.number, source_id=invoice.id,
                created_by=user, auto_post=True,
            )
    return invoice


@transaction.atomic
def register_payment(company, invoice, payment_type, date, amount, currency, exchange_rate,
                     method='TRANSFER', bank_account=None, reference='', notes='', user=None):
    amount = q2(amount)
    if amount <= 0:
        raise ValidationError('El importe debe ser mayor que cero.')
    if Decimal(exchange_rate or 0) <= 0:
        raise ValidationError('La tasa de cambio debe ser mayor que cero.')
    if amount > invoice.balance + Decimal('0.01'):
        raise ValidationError(f'El importe excede el saldo pendiente ({invoice.balance}).')
    if payment_type == 'RECEIPT' and invoice.invoice_type != 'SALE':
        raise ValidationError('Un cobro debe aplicarse a una factura de venta.')
    if payment_type == 'PAYMENT' and invoice.invoice_type != 'PURCHASE':
        raise ValidationError('Un pago debe aplicarse a una factura de compra.')
    if currency is not None and invoice.currency_id != currency.id:
        raise ValidationError('El cobro/pago debe registrarse en la moneda de la factura.')

    if bank_account and bank_account.account:
        cash_account = bank_account.account
    else:
        foreign = (company.functional_currency_id is not None
                   and currency is not None and currency.id != company.functional_currency_id)
        if method in ('TRANSFER', 'CARD', 'CHECK'):
            cash_account = get_account(company, '109.02' if foreign else '109.01') \
                or get_account(company, '109') or get_account(company, None, 'ASSET')
        else:
            cash_account = get_account(company, '101.02' if foreign else '101.01') \
                or get_account(company, '101') or get_account(company, None, 'ASSET')
    cxc = invoice.contact.receivable_account or get_account(company, '135') or get_account(company, None, 'ASSET')
    cxp = invoice.contact.payable_account or get_account(company, '405') or get_account(company, None, 'LIABILITY')
    fx_gain = get_account(company, '924') or get_account(company, None, 'INCOME')
    fx_loss = get_account(company, '839') or get_account(company, None, 'EXPENSE')

    payment_rate = Decimal(exchange_rate or 1)
    invoice_rate = Decimal(invoice.exchange_rate or 1)
    amount_invoice_currency = amount  # asumimos pago en la moneda de la factura
    value_cup_cash = q2(amount * payment_rate)
    value_cup_invoice = q2(amount * invoice_rate)
    diff = value_cup_cash - value_cup_invoice

    entry_lines = []
    if payment_type == 'RECEIPT':
        entry_lines.append({'account': cash_account, 'debit': value_cup_cash, 'credit': Decimal('0'),
                            'description': f'Cobro factura {invoice.number}', 'document': reference})
        entry_lines.append({'account': cxc, 'credit': value_cup_invoice, 'debit': Decimal('0'),
                            'contact': invoice.contact, 'description': f'Cobro factura {invoice.number}',
                            'document': reference})
        if diff > 0:
            entry_lines.append({'account': fx_gain, 'credit': diff, 'debit': Decimal('0'),
                                'description': 'Diferencia de cambio'})
        elif diff < 0:
            entry_lines.append({'account': fx_loss, 'debit': -diff, 'credit': Decimal('0'),
                                'description': 'Diferencia de cambio'})
    else:
        entry_lines.append({'account': cxp, 'debit': value_cup_invoice, 'credit': Decimal('0'),
                            'contact': invoice.contact, 'description': f'Pago factura {invoice.number}',
                            'document': reference})
        entry_lines.append({'account': cash_account, 'credit': value_cup_cash, 'debit': Decimal('0'),
                            'description': f'Pago factura {invoice.number}', 'document': reference})
        if diff > 0:
            entry_lines.append({'account': fx_loss, 'debit': diff, 'credit': Decimal('0'),
                                'description': 'Diferencia de cambio'})
        elif diff < 0:
            entry_lines.append({'account': fx_gain, 'credit': -diff, 'debit': Decimal('0'),
                                'description': 'Diferencia de cambio'})

    entry = create_entry(
        company, date, f'{payment_type} factura {invoice.number}', entry_lines,
        source='PAYMENT', reference=reference or invoice.number, source_id=invoice.id,
        created_by=user, auto_post=True,
    )
    payment = Payment.objects.create(
        company=company, invoice=invoice, payment_type=payment_type, date=date,
        amount=amount, currency=currency, exchange_rate=payment_rate, method=method,
        bank_account=bank_account, reference=reference, notes=notes, journal_entry=entry,
    )
    invoice.amount_paid = q2(invoice.amount_paid + amount)
    invoice.status = 'PAID' if invoice.amount_paid >= invoice.total - Decimal('0.01') else 'PARTIAL'
    invoice.save(update_fields=['amount_paid', 'status'])
    return payment
