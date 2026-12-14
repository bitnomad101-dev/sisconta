# Arquitectura de Sisconta

## Visión general

Sisconta es una aplicación monolítica con backend Django y frontend React. El
backend expone una API REST y concentra todas las reglas contables; el frontend
es una SPA que consume esa API. El despliegue previsto es un servidor local
(on-premise) dentro de la red de la empresa.

```text
Navegador
   │  HTTP (LAN)
   ▼
Nginx (frontend)
   ├── /            → archivos estáticos React
   ├── /api/        → Gunicorn → Django/DRF
   ├── /admin/      → Gunicorn → Django Admin
   └── /static/     → archivos estáticos de Django
                         │
                         ▼
                    PostgreSQL
```

## Backend

### Capas

1. **Modelos** (`apps/*/models.py`): estructura de datos y propiedades simples.
2. **Servicios** (`apps/*/services.py`): reglas de negocio, transacciones y
   creación de asientos. Es la única capa que debe modificar estados contables.
3. **Serializers** (`apps/*/serializers.py`): validación y representación para
   la API.
4. **Vistas/ViewSets** (`apps/*/views.py`): permisos, filtrado por empresa,
   acciones HTTP y composición de respuestas.
5. **Tareas de datos** (`apps/core/management/commands/seed_demo.py`): catálogos,
   empresa demo y datos iniciales.

La lógica contable **no** está en las vistas ni en el frontend. Cualquier
operación que genere un asiento pasa por `apps.accounting.services` o por el
servicio del módulo correspondiente.

### Apps

| App | Responsabilidad |
| --- | --- |
| `core` | Empresa, membresías, monedas, tasas de cambio, dashboard, datos base |
| `accounts` | Autenticación por token, perfil y cambio de contraseña |
| `accounting` | Cuentas, ejercicios, asientos, líneas, reportes y anulación |
| `contacts` | Clientes, proveedores y cuentas por defecto |
| `billing` | Facturas, líneas, cobros/pagos y antigüedad |
| `inventory` | Almacenes, productos, existencias y movimientos |
| `taxes` | Impuestos, escalas progresivas y declaraciones |
| `banking` | Cuentas bancarias, movimientos y conciliaciones |
| `payroll` | Empleados, nóminas, deducciones y aportes |
| `assets` | Activos fijos, depreciación y bajas |
| `crypto` | Billeteras, compra/venta/revaluación y cobros cripto |

### Multi-empresa

`Company` representa a la entidad legal. Casi todos los modelos de negocio
tienen una FK `company`. `CompanyMembership` relaciona usuarios con empresas y
su rol.

La función `apps.accounting.views.get_company(request)` resuelve la empresa
activa:

1. Lee `company` de query params o del cuerpo.
2. Si el usuario es superusuario, permite cualquier empresa.
3. Si no, exige una membresía.
4. Si no se especifica, usa la primera membresía o, para superusuarios, la
   primera empresa.

Todos los `get_queryset` filtran por esa empresa. Las rutas de detalle también
quedan restringidas porque el queryset no incluye registros de otras empresas.

### Transacciones

Los servicios de escritura usan `@transaction.atomic`. Si falla una validación
(por ejemplo, stock insuficiente o asiento desbalanceado), se revierte toda la
operación, incluidos movimientos de inventario y asientos.

### Contabilidad de partida doble

`create_entry` recibe líneas con `account`, `debit`, `credit`, `currency` y
`exchange_rate` opcionales. Calcula los importes en CUP (`debit_cup`,
`credit_cup`) y rechaza el asiento si la diferencia supera 0.01.

Los asientos se crean `POSTED` por defecto. `void_entry` genera un reverso con
los importes originales y conserva los valores en CUP, lo que evita descuadres
cuando la tasa de cambio cambió.

### Facturación

`create_invoice` calcula subtotal, descuento, impuestos y total. Luego:

- **Venta:** debita cuentas por cobrar (135) y acredita ingresos (900) e
  impuestos (440).
- **Compra:** acredita cuentas por pagar (405) y debita inventario/gasto (189,
  805, etc.).
- **Inventario:** registra entrada o salida y, en ventas, un asiento separado
  de costo de ventas (814 contra 189).

### Multi-moneda

Cada línea conserva moneda, tasa e importes originales. Los reportes y saldos
se calculan en CUP. Las facturas y pagos pueden tener tasas distintas; la
diferencia se registra como ganancia (924) o pérdida (839) por diferencia de
cambio.

### Impuestos

`Tax` define tipo, tasa, base, cuenta contable y si el precio incluye impuesto.
`TaxScale`/`TaxBracket` implementan escalas progresivas por tramos. Las
declaraciones pueden presentarse y pagarse:

- Ventas/servicios: el pasivo ya se acumuló al facturar; presentar no genera
  gasto adicional.
- Utilidades, CTDL y similares: presentar reconoce gasto (855) contra pasivo.
- Pagar debita el pasivo y acredita banco/caja.

### Nómina

`calculate_payroll` calcula devengado, IIP, contribución especial, neto, aporte
patronal (14%) e IFT (5%). `post_payroll` crea el asiento de gastos y pasivos;
`pay_payroll` debita salarios por pagar y acredita banco/caja.

### Activos fijos

`depreciate_asset` calcula la cuota mensual (línea recta por defecto), registra
gasto y depreciación acumulada, y evita duplicados por activo/año/mes.
`dispose_asset` da de baja el costo, la depreciación acumulada y registra
ganancia o pérdida.

### Criptoactivos

Las billeteras llevan cantidad y costo promedio en CUP. Compras y ventas
generan asientos contra la cuenta 255.01; la revaluación ajusta el valor de la
billetera contra ingreso/gasto. El cobro de facturas en cripto registra el
activo, cancela la cuenta por cobrar y aplica diferencias de cambio.

## Frontend

- React Router con rutas protegidas por el contexto de autenticación.
- `src/api/client.ts` centraliza token, errores y paginación.
- Tailwind CSS para estilos.
- Componentes reutilizables en `src/components/ui.tsx`.
- Cada módulo tiene su página en `src/pages/`.

El token se guarda en `localStorage` (`sisconta_token`). Si la API responde
401, el cliente elimina el token y redirige a `/login`.

## Reportes

Los reportes se calculan en el backend a partir de `JournalLine` y asientos
`POSTED`:

- Balance de comprobación.
- Estado de resultados.
- Balance general con verificación de cuadre.
- Antigüedad de cuentas por cobrar/pagar.
- Resumen de impuestos por ventas.

## Despliegue

Nginx sirve el frontend y actúa como proxy de `/api/`, `/admin/` y `/static/`.
Gunicorn ejecuta Django. PostgreSQL guarda los datos. Los volúmenes de Docker
persisten la base de datos y los archivos estáticos.

Ver [`DEPLOYMENT.md`](DEPLOYMENT.md).
