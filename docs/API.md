# API de Sisconta

Base URL: `/api/v1/` (alias compatible: `/api/`).

Autenticación: token de Django REST Framework.

```http
Authorization: Token <token>
```

La mayoría de listados están paginados (`count`, `next`, `previous`,
`results`). La empresa activa se selecciona con el parámetro `company`:

```http
GET /api/v1/billing/invoices/?company=1
```

## Autenticación

| Método | Ruta | Descripción |
| --- | --- | --- |
| POST | `/auth/login/` | Obtiene token. Body: `username`, `password`. |
| POST | `/auth/logout/` | Elimina el token actual. |
| GET | `/auth/me/` | Usuario autenticado. |
| POST | `/auth/change-password/` | Body: `old_password`, `new_password`. |

```bash
curl -X POST http://localhost:8080/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'
```

Respuesta:

```json
{
  "token": "abc123...",
  "user": {"id": 1, "username": "admin", "email": "admin@sisconta.local"}
}
```

## Core

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/dashboard/` | KPIs, series, facturas recientes, tasas y alertas. |
| GET/POST | `/companies/` | Empresas. |
| GET/POST | `/currencies/` | Monedas. |
| GET/POST | `/exchange-rates/` | Tasas de cambio. |

## Contabilidad

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/accounting/accounts/` | Catálogo de cuentas. |
| GET/POST | `/accounting/fiscal-years/` | Ejercicios fiscales. |
| GET/POST | `/accounting/entries/` | Asientos. No admite PATCH/DELETE. |
| POST | `/accounting/entries/{id}/post/` | Contabiliza un borrador. |
| POST | `/accounting/entries/{id}/void/` | Anula con reverso. Body: `reason`. |
| GET | `/accounting/reports/trial-balance/?start=&end=` | Balance de comprobación. |
| GET | `/accounting/reports/ledger/{account_id}/?start=&end=` | Libro mayor. |
| GET | `/accounting/reports/income-statement/?start=&end=` | Estado de resultados. |
| GET | `/accounting/reports/balance-sheet/?end=` | Balance general. |

Ejemplo de asiento manual:

```json
{
  "date": "2026-01-15",
  "description": "Aporte de capital",
  "reference": "ACT-001",
  "lines": [
    {"account": 5, "debit": "1000.00", "credit": "0"},
    {"account": 90, "debit": "0", "credit": "1000.00"}
  ]
}
```

## Terceros

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/contacts/` | Clientes y proveedores. |
| GET/PUT/PATCH/DELETE | `/contacts/{id}/` | Detalle y edición. |

Filtro: `/contacts/?type=CUSTOMER`.

## Facturación

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/billing/invoices/` | Facturas. |
| GET | `/billing/invoices/{id}/` | Detalle con líneas y saldo. |
| GET/POST | `/billing/payments/` | Cobros y pagos. |
| GET | `/billing/aging/?type=SALE&as_of=YYYY-MM-DD` | Antigüedad de saldos. |

Crear factura de venta:

```json
{
  "invoice_type": "SALE",
  "contact": 1,
  "date": "2026-01-15",
  "due_date": "2026-02-15",
  "currency": 1,
  "exchange_rate": "1",
  "warehouse": 1,
  "notes": "Factura de prueba",
  "lines": [
    {
      "product": 1,
      "description": "Café 500g",
      "quantity": "10",
      "unit_price": "1200",
      "discount_pct": "0",
      "tax": 1
    }
  ]
}
```

Registrar cobro:

```json
{
  "invoice": 1,
  "payment_type": "RECEIPT",
  "date": "2026-01-20",
  "amount": "13200.00",
  "currency": 1,
  "exchange_rate": "1",
  "method": "TRANSFER",
  "bank_account": 1,
  "reference": "TRF-001"
}
```

## Inventario

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/inventory/warehouses/` | Almacenes. |
| GET/POST | `/inventory/products/` | Productos y servicios. |
| GET | `/inventory/stock/` | Existencias. |
| GET/POST | `/inventory/movements/` | Movimientos de inventario. |

Producto:

```json
{
  "code": "P001",
  "name": "Café molido 500g",
  "product_type": "GOOD",
  "unit": "U",
  "sale_price": "1200.00",
  "purchase_price": "800.00",
  "inventory_account": 30,
  "purchase_account": null,
  "income_account": 120,
  "cost_account": 145,
  "default_tax": 1,
  "controls_inventory": true,
  "min_stock": "10.00"
}
```

Movimiento manual:

```json
{
  "product": 1,
  "warehouse": 1,
  "movement_type": "IN",
  "date": "2026-01-10",
  "quantity": "10",
  "unit_cost": "800.00",
  "reference": "AJ-001"
}
```

## Impuestos

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/taxes/taxes/` | Impuestos configurables. |
| GET | `/taxes/scales/` | Escalas progresivas con tramos. |
| GET/POST | `/taxes/declarations/` | Declaraciones. |
| POST | `/taxes/declarations/{id}/file/` | Presenta la declaración. |
| POST | `/taxes/declarations/{id}/pay/` | Paga la declaración. Body: `date`, `bank_account` opcional. |
| GET | `/taxes/summary/?start=&end=` | Resumen de impuestos por ventas. |
| GET | `/taxes/payroll-preview/?income=` | Vista previa de IIP y contribución especial. |

## Nómina

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/payroll/employees/` | Empleados. |
| GET/POST | `/payroll/payrolls/` | Nóminas. POST calcula la nómina. |
| POST | `/payroll/payrolls/{id}/approve/` | Genera el asiento y aprueba. |
| POST | `/payroll/payrolls/{id}/pay/` | Registra el pago. Body: `date`, `bank_account` opcional. |

Crear nómina:

```json
{"month": 1, "year": 2026, "date": "2026-01-31"}
```

## Activos fijos

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/assets/fixed-assets/` | Activos fijos. |
| GET | `/assets/depreciations/` | Depreciaciones registradas. |
| POST | `/assets/fixed-assets/{id}/depreciate/` | Body: `year`, `month`, `date`. |
| POST | `/assets/fixed-assets/{id}/dispose/` | Body: `date`, `proceeds`, `reason`. |

## Banca

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/banking/accounts/` | Cuentas bancarias. |
| GET/POST | `/banking/transactions/` | Movimientos. |
| POST | `/banking/transactions/{id}/reconcile/` | Marca conciliado. |
| GET/POST | `/banking/reconciliations/` | Conciliaciones. |

Movimiento bancario:

```json
{
  "bank_account": 1,
  "date": "2026-01-05",
  "description": "Depósito",
  "transaction_type": "DEPOSIT",
  "amount": "1000.00",
  "reference": "DEP-001",
  "contra_account": 110
}
```

## Criptoactivos

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/crypto/wallets/` | Billeteras. |
| GET/POST | `/crypto/transactions/` | Compra, venta o cobro. |
| POST | `/crypto/wallets/{id}/revalue/` | Body: `date`, `market_price`. |

Compra:

```json
{
  "wallet": 1,
  "transaction_type": "BUY",
  "date": "2026-01-10",
  "quantity": "0.01",
  "unit_price": "50000",
  "fee": "100",
  "reference": "BTC-001"
}
```

Cobro de factura en cripto:

```json
{
  "wallet": 1,
  "transaction_type": "RECEIVE",
  "invoice": 3,
  "date": "2026-01-20",
  "quantity": "0.01",
  "unit_price": "55000",
  "reference": "BTC-FAC-3"
}
```

## Errores

- `400`: validación (asiento desbalanceado, stock insuficiente, importe inválido).
- `401/403`: token ausente o sin permisos sobre la empresa.
- `404`: registro inexistente o de otra empresa.
- `405`: operación no permitida (por ejemplo, editar una factura emitida).

Los errores de validación devuelven un objeto con el campo o `detail` como
mensaje.
