# Criterios contables de Sisconta

Este documento describe cómo el sistema transforma las operaciones en asientos
contables. Los códigos corresponden al catálogo base
(`backend/apps/core/data/accounts.py`) y pueden sustituirse por cuenta si el
producto, tercero o configuración lo indica.

## Principios

- Partida doble: todo asiento debe tener débitos = créditos en CUP.
- Moneda funcional: CUP. Cada línea conserva moneda original, tasa y valores en
  CUP.
- Los asientos se contabilizan automáticamente al crear la operación.
- No se editan ni eliminan asientos contabilizados. Se anulan con un reverso.
- Los reportes solo consideran asientos en estado `POSTED`.
- El sistema no calcula automáticamente obligaciones legales definitivas: los
  parámetros tributarios son configurables y deben validarse con el contador.

## Catálogo de cuentas

El catálogo inicial incluye grupos y subcuentas postables. Las cuentas de grupo
no aceptan movimientos; `get_account()` devuelve la primera subcuenta postable
cuando se solicita un grupo (por ejemplo, `135` → `135.01`).

| Código | Uso |
| --- | --- |
| 101.01 | Caja moneda nacional |
| 109.01 / 109.02 | Banco moneda nacional / extranjera |
| 135.01 | Clientes |
| 189.01 | Mercancías para la venta |
| 247 | Otras instalaciones y equipos |
| 255.01 | Activos virtuales (NEC 18) |
| 375.01 | Depreciación acumulada |
| 405.01 | Proveedores |
| 440.0001 | Impuesto sobre las ventas |
| 440.0002 | Impuesto sobre los servicios |
| 440.0003 | Impuesto sobre utilidades |
| 440.0004 | CTDL |
| 440.0005 | IIP |
| 440.0006 | Contribución especial a la seguridad social |
| 440.0007 | IFT |
| 440.0008 | Seguridad social |
| 455.01 | Salarios por pagar |
| 500.01 | Provisión para seguridad social |
| 814 | Costo de ventas de mercancías |
| 822.01 / 822.02 | Salarios / seguridad social de administración |
| 822.03 | Alquileres |
| 822.08 | Depreciación y amortización |
| 835.02 | Comisiones bancarias |
| 839 | Pérdidas en tasas de cambio |
| 855 | Gastos por impuestos y contribuciones |
| 860 | Otros gastos |
| 900.01 / 900.02 | Ventas de mercancías / servicios |
| 920.01 | Intereses |
| 924 | Ingresos por variación de tasas de cambio |
| 950.02 | Otros ingresos diversos |

## Factura de venta

Ejemplo: 2 unidades a 200 CUP con IVS 10%.

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 135.01 Clientes | 440.00 | |
| 900.01 Ventas | | 400.00 |
| 440.0001 IVS | | 40.00 |

Si la factura tiene almacén y el producto controla inventario, se crea además
un asiento de costo:

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 814 Costo de ventas | costo | |
| 189.01 Mercancías | | costo |

El costo sale del costo promedio ponderado de la existencia.

### Precio con impuesto incluido

Si `price_includes_tax=True`, el precio de la línea se descompone:

```text
base = total_linea / (1 + tasa)
impuesto = total_linea - base
```

## Factura de compra

El impuesto de compras se considera **no acreditable**. Por tanto, se incorpora
al costo del inventario o al gasto de la compra.

Ejemplo: 5 unidades a 120 CUP con IVS 10% (total 660).

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 189.01 Mercancías | 660.00 | |
| 405.01 Proveedores | | 660.00 |

El costo unitario en inventario pasa a ser 132.00 (incluye el impuesto no
acreditable). Para servicios o compras no inventariables se usa la cuenta
`purchase_account` del producto o, por defecto, `860 Otros gastos`.

En compras en moneda extranjera, el costo del inventario se capitaliza en CUP
usando la tasa de la factura: `(subtotal + impuesto) × tasa / cantidad`. Así, el
asiento de inventario y el costo promedio ponderado quedan expresados en moneda
funcional y coinciden con el pasivo registrado.

## Cobros y pagos

### Cobro de factura de venta

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 109.01 Banco / 101.01 Caja | importe cobrado | |
| 135.01 Clientes | | valor en CUP de la factura |

Si la factura y el cobro son en moneda extranjera y no se usa una cuenta
bancaria específica, el efectivo se registra en `109.02` (banco) o `101.02`
(caja) en lugar de las cuentas en CUP. El cobro debe realizarse en la misma
moneda de la factura; la tasa de cobro puede diferir de la tasa de emisión.

Si la tasa de cobro difiere de la tasa de la factura:

- Diferencia positiva (se cobra más en CUP): crédito a `924`.
- Diferencia negativa: débito a `839`.

### Pago de factura de compra

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 405.01 Proveedores | valor en CUP de la factura | |
| 109.01 Banco / 101.01 Caja | | importe pagado |

La diferencia de cambio se registra de forma inversa a la del cobro.

## Nómina

`calculate_payroll` determina por empleado:

- Devengado: salario base proporcional a 30 días.
- IIP: escala mensual progresiva, según mínimo exento configurado.
- Contribución especial SS: 5% hasta 15,000 CUP y 10% del exceso.
- Neto: devengado − deducciones.
- Seguridad social patronal: 14% del devengado.
- IFT: 5% del devengado.

Asiento de aprobación:

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 822.01 Salarios | devengado total | |
| 822.02 Seguridad social | 14% patronal | |
| 855 Gastos por impuestos | 5% IFT | |
| 455.01 Salarios por pagar | | neto total |
| 440.0005 IIP | | retenciones IIP |
| 440.0006 Contribución especial | | retenciones especiales |
| 440.0008 Seguridad social | | 12.5/14 del aporte |
| 500.01 Provisión SS | | 1.5/14 del aporte |
| 440.0007 IFT | | 5% IFT |

Asiento de pago: débito `455.01` y crédito banco/caja por el neto.

## Activos fijos

Depreciación mensual (línea recta):

```text
cuota = (costo − valor residual) / (vida útil años × 12)
```

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 822.08 Depreciación | cuota | |
| 375.01 Depreciación acumulada | | cuota |

Baja del activo:

| Cuenta | Débito | Crédito |
| --- | ---: | ---: |
| 109.01 Banco / 101.01 Caja | importe de venta | |
| 375.01 Depreciación acumulada | acumulada | |
| 247 Activo | | costo de adquisición |
| 924 Ganancia | | ganancia |
| 839 Pérdida | pérdida | |

## Criptoactivos

- Compra: débito `255.01` por total + comisión; crédito banco/caja.
- Venta: débito banco/caja por ingreso neto; crédito `255.01` por costo promedio;
  ganancia a `924` o pérdida a `839`.
- Revaluación: ajusta `255.01` contra `924`/`839` y actualiza el costo promedio.
- Cobro de factura en cripto: débito `255.01` por el valor recibido, crédito
  `135.01` por el valor aplicado y diferencia de cambio a `924`/`839`.

El tratamiento se alinea con la consideración de los criptoactivos como activos
virtuales (NEC 18). Ver [`../LEGAL.md`](../LEGAL.md).

## Banca

| Operación | Débito | Crédito |
| --- | --- | --- |
| Depósito | 109.01 | cuenta contra (ingreso/anticipo) |
| Retiro | cuenta contra (gasto/activo) | 109.01 |
| Comisión | 835.02 | 109.01 |
| Interés | 109.01 | 920.01 |

La conciliación compara el saldo según banco con el saldo según libros
(`opening_balance` + movimientos de la cuenta contable) y registra la
diferencia.

## Impuestos

- Ventas/servicios: el pasivo se acumula al facturar.
- Utilidades, CTDL y otros: al presentar la declaración se debita `855` y se
  acredita la cuenta de pasivo del impuesto.
- Pago: se debita el pasivo y se acredita banco/caja.
- Las escalas progresivas se configuran en `TaxScale`/`TaxBracket`.
- El resumen de ventas/impuestos, la antigüedad de saldos y los KPIs del
  dashboard convierten las facturas en moneda extranjera a CUP con la tasa de
  cada factura.

## Anulación y trazabilidad

`void_entry` crea un nuevo asiento de reverso con fecha actual, invierte débitos
y créditos, y conserva los importes en CUP originales. El asiento original queda
en estado `VOID` para auditoría. Nunca se borra el historial contable.
