from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Product, Stock, InventoryMovement


@transaction.atomic
def register_movement(company, product, warehouse, movement_type, quantity, date,
                      unit_cost=None, reference='', journal_entry=None):
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError('La cantidad debe ser mayor que cero.')
    stock, _ = Stock.objects.select_for_update().get_or_create(
        product=product, defaults={'quantity': Decimal('0'), 'average_cost': product.cost or Decimal('0')}
    )
    if movement_type in ('OUT', 'ADJUST_OUT', 'TRANSFER'):
        if stock.quantity < quantity:
            raise ValidationError(f'Stock insuficiente de {product.name}: disponible {stock.quantity}, solicitado {quantity}.')
        unit_cost = stock.average_cost
        stock.quantity -= quantity
        # El costo promedio no cambia en salidas
    else:
        unit_cost = Decimal(unit_cost if unit_cost is not None else (product.purchase_price or product.cost or 0))
        total_old = stock.quantity * stock.average_cost
        total_new = total_old + quantity * unit_cost
        new_qty = stock.quantity + quantity
        stock.quantity = new_qty
        if new_qty > 0:
            stock.average_cost = (total_new / new_qty).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
    total_cost = (quantity * unit_cost).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    stock.save(update_fields=['quantity', 'average_cost', 'updated_at'])
    product.cost = stock.average_cost
    product.save(update_fields=['cost'])
    return InventoryMovement.objects.create(
        company=company, product=product, warehouse=warehouse, movement_type=movement_type,
        date=date, quantity=quantity, unit_cost=unit_cost, total_cost=total_cost,
        reference=reference, journal_entry=journal_entry,
    )
