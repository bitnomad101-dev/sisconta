# Sisconta

Sistema de contabilidad y gestión para MIPYMES cubanas. Funciona en red local
(on-premise), sin dependencia de servicios en la nube, y puede operar sin
conexión a Internet.

- **Backend:** Django 5.2 + Django REST Framework 3.16
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS
- **Base de datos:** PostgreSQL 16 en producción / SQLite para desarrollo
- **Despliegue:** Docker Compose + Nginx + Gunicorn

## Módulos incluidos

| Módulo | Funcionalidad |
| --- | --- |
| Contabilidad general | Catálogo de cuentas, asientos con partida doble, libro diario, anulación por reverso, balances y estado de resultados |
| Facturación y CxC/CxP | Facturas de venta y compra, impuestos por línea, cobros/pagos, antigüedad de saldos, costo de ventas |
| Inventarios | Almacenes, productos, existencias, movimientos y costo promedio ponderado |
| Impuestos | IVS/ISERV, utilidades, CTDL, IIP, seguridad social, IFT, escalas progresivas y declaraciones (presentar/pagar) |
| Nómina | Empleados, cálculo mensual, deducciones, aportes patronales, asiento contable y pago |
| Activos fijos | Depreciación mensual, baja con ganancia/pérdida y asientos automáticos |
| Conciliación bancaria | Cuentas bancarias, depósitos, retiros, comisiones, intereses y conciliaciones |
| Multi-moneda | Moneda funcional CUP, tasas por fecha, facturas y pagos en moneda extranjera con diferencias de cambio |
| Bitcoin / criptoactivos | Billeteras, compra, venta, revaluación y cobro de facturas en cripto (NEC 18) |
| Multi-empresa | Aislamiento por `CompanyMembership`; un usuario puede pertenecer a varias empresas |
| Dashboard y reportes | KPIs, series, alertas, balance de comprobación, balance general y estado de resultados |

## Inicio rápido con Docker

Requisitos: Docker Engine y Docker Compose v2.

```bash
cp docker/.env.example .env
# Edite .env: cambie DJANGO_SECRET_KEY, POSTGRES_PASSWORD y DJANGO_ALLOWED_HOSTS

docker compose -f docker/docker-compose.yml up -d --build

# Crear catálogo contable + datos de demostración (opcional)
docker compose -f docker/docker-compose.yml exec backend python manage.py seed_demo

# O solo catálogos, sin datos de demostración
docker compose -f docker/docker-compose.yml exec backend python manage.py seed_demo --no-demo
docker compose -f docker/docker-compose.yml exec backend python manage.py createsuperuser
```

La aplicación queda disponible en:

- Frontend: <http://localhost:8080>
- API: <http://localhost:8080/api/v1/>
- Administración Django: <http://localhost:8080/admin/>

Credenciales de demostración (solo si ejecutó `seed_demo` sin `--no-demo`):

- Usuario: `admin`
- Contraseña: `admin123`
- Empresa: `DEMO001`

> Cambie la contraseña y la clave secreta antes de usar el sistema en producción.

## Desarrollo local

### Backend con SQLite

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite escucha en <http://localhost:5173> y redirige `/api` y `/admin` al backend
en el puerto 8000.

### Pruebas

```bash
cd backend
python manage.py test apps -v 2
```

La suite cubre contabilidad, facturación, inventario, impuestos, nómina,
activos fijos, cripto, banca, dashboard y endpoints principales de la API.

## Estructura del proyecto

```text
sisconta/
├── backend/
│   ├── apps/
│   │   ├── accounting/    # Asientos, cuentas, reportes
│   │   ├── accounts/      # Login, usuarios y perfil
│   │   ├── assets/        # Activos fijos y depreciación
│   │   ├── banking/       # Bancos y conciliación
│   │   ├── billing/       # Facturas, cobros y pagos
│   │   ├── contacts/      # Clientes y proveedores
│   │   ├── core/          # Empresas, monedas, datos base y dashboard
│   │   ├── crypto/        # Billeteras y operaciones cripto
│   │   ├── inventory/     # Productos, almacenes y existencias
│   │   ├── payroll/       # Empleados y nóminas
│   │   └── taxes/         # Impuestos, escalas y declaraciones
│   ├── config/            # Settings y URLs
│   └── requirements.txt
├── docker/
│   ├── docker-compose.yml # Orquestación (db + backend + frontend)
│   ├── .env.example       # Variables de entorno para despliegue
│   ├── backend.Dockerfile # Imagen del backend
│   ├── frontend.Dockerfile# Imagen del frontend
│   └── nginx.conf         # Proxy web/API para el frontend
├── frontend/
│   └── src/
│       ├── api/           # Cliente HTTP
│       ├── components/    # Componentes UI
│       ├── hooks/         # Autenticación y consultas
│       ├── layouts/       # Layout principal
│       ├── pages/         # Pantallas por módulo
│       └── types/         # Tipos TypeScript
└── docs/
```

## API

La API está versionada bajo `/api/v1/` y también responde en `/api/` por
compatibilidad. La autenticación usa tokens de DRF.

```bash
# Obtener token
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'

# Consultar dashboard
curl http://localhost:8000/api/v1/dashboard/ \
  -H 'Authorization: Token <TOKEN>'
```

Los endpoints principales se documentan en [`docs/API.md`](docs/API.md).

## Multi-empresa y permisos

- Cada registro contable, factura, producto, empleado, activo, cuenta bancaria
  y billetera pertenece a una empresa.
- El usuario elige empresa mediante el parámetro `company` o el encabezado de
  selección del frontend.
- Un superusuario puede consultar cualquier empresa; un usuario normal solo las
  empresas donde tiene `CompanyMembership`.
- Los asientos contabilizados y las facturas no se editan destructivamente: se
  anulan mediante reverso o se registran pagos/cobros.

## Contabilidad

- Partida doble con importes en moneda original y en moneda funcional (CUP).
- Los asientos se validan y contabilizan automáticamente (`POSTED`).
- La anulación crea un asiento de reverso que conserva exactamente los importes
  en CUP, incluso si la operación original fue en moneda extranjera.
- El catálogo base sigue el nomenclador cubano incluido en
  `apps/core/data/accounts.py` y es configurable por empresa.
- El inventario utiliza costo promedio ponderado.
- Las diferencias de cambio se registran en cuentas de ingreso/gasto.

Detalles de asientos y criterios en [`docs/ACCOUNTING.md`](docs/ACCOUNTING.md).

## Configuración tributaria

El sistema incluye parámetros editables para el régimen MIPYME. Los valores
iniciales son referencias configurables; **no constituyen asesoría fiscal**.
Antes de operar, confirme tasas, bases y vencimientos con su contador y con la
ONAT.

Referencias normativas y alcance en [`LEGAL.md`](LEGAL.md).

## Despliegue en producción

Consulte [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Puntos esenciales:

- Cambiar `DJANGO_SECRET_KEY` y la contraseña de PostgreSQL.
- Configurar `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` y CORS con el nombre
  o IP del servidor.
- Usar HTTPS si el sistema se expone fuera de la LAN.
- Programar copias de seguridad de PostgreSQL y de los archivos estáticos.
- Mantener el servidor y las dependencias actualizados.

## Estado de verificación

- Backend: `python manage.py check` sin errores.
- Migraciones aplicadas sobre SQLite.
- 49 pruebas automatizadas aprobadas, incluidas operaciones en moneda extranjera,
  diferencias de cambio, impuesto de compras capitalizado, asientos
  multi-moneda, permisos de empresa y validaciones de API.
- Flujo demo verificado: compra, venta, cobro parcial, nómina, inventario,
  impuestos y reportes.
- Build de producción del frontend verificado con Node.js 22, TypeScript y Vite
  (`npm ci && npm run build`), con división de bundles para React y gráficos.
- El `Dockerfile` del frontend instala dependencias con `npm ci` usando el
  `package-lock.json` incluido. La primera construcción de imágenes requiere
  acceso a Docker Hub, npm y PyPI; la operación posterior no requiere Internet.

## Licencia y uso

Proyecto privado para uso de la organización. Ajuste la licencia según su
modelo de distribución antes de publicarlo.
