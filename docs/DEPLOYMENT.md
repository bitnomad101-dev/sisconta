# Despliegue de Sisconta

## Requisitos

- Servidor Linux (recomendado Ubuntu Server 22.04/24.04) con Docker Engine y
  Docker Compose v2.
- 2 vCPU, 2 GB de RAM y 20 GB de disco como mínimo para una MIPYME pequeña.
- Red local con IP fija o DHCP reservado para el servidor.
- Navegador moderno en las estaciones de trabajo (Chrome, Edge o Firefox).

No se requiere Internet para operar el sistema una vez instalado. La primera
construcción de imágenes sí necesita acceso a Docker Hub, al registro npm y a
PyPI, o imágenes/preconstruidos trasladados desde otro equipo. El Dockerfile del
frontend usa `npm ci` con `package-lock.json` y caché de BuildKit para que la
instalación sea reproducible.

## Variables de entorno

Copie `docker/.env.example` a `.env` (en la raíz del proyecto) y ajuste:

| Variable | Descripción |
| --- | --- |
| `DJANGO_SECRET_KEY` | Clave secreta larga y aleatoria. Obligatorio cambiarla. |
| `DJANGO_DEBUG` | `0` en producción. |
| `DJANGO_ALLOWED_HOSTS` | Dominio/IP del servidor, separados por coma. |
| `POSTGRES_DB` | Nombre de la base de datos. |
| `POSTGRES_USER` | Usuario de PostgreSQL. |
| `POSTGRES_PASSWORD` | Contraseña robusta. |
| `POSTGRES_HOST` | `db` dentro de Docker. |
| `POSTGRES_PORT` | `5432`. |
| `CORS_ALLOWED_ORIGINS` | Orígenes permitidos para desarrollo o frontend separado. |
| `CSRF_TRUSTED_ORIGINS` | Origen del frontend/admin, por ejemplo `http://192.168.1.50:8080`. |
| `VITE_API_URL` | Ruta de API usada al construir el frontend (`/api` por defecto). |

Ejemplo para una LAN:

```env
DJANGO_SECRET_KEY=una-clave-larga-y-aleatoria
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.50,sisconta.local
POSTGRES_DB=sisconta
POSTGRES_USER=sisconta
POSTGRES_PASSWORD=una-contrasena-robusta
POSTGRES_HOST=db
POSTGRES_PORT=5432
CORS_ALLOWED_ORIGINS=http://192.168.1.50:8080
CSRF_TRUSTED_ORIGINS=http://192.168.1.50:8080
VITE_API_URL=/api
```

## Instalación

```bash
cd /opt
sudo mkdir sisconta && sudo chown "$USER":"$USER" sisconta
# Copie el proyecto a /opt/sisconta
cd /opt/sisconta
cp docker/.env.example .env
nano .env

docker compose -f docker/docker-compose.yml up -d --build
```

El servicio `backend` ejecuta automáticamente:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

Luego cree el catálogo inicial:

```bash
# Catálogo contable/fiscal + empresa y datos demo
docker compose -f docker/docker-compose.yml exec backend python manage.py seed_demo

# O solo catálogos (recomendado en producción)
docker compose -f docker/docker-compose.yml exec backend python manage.py seed_demo --no-demo
docker compose -f docker/docker-compose.yml exec backend python manage.py createsuperuser
```

Acceso:

- Frontend: `http://IP-DEL-SERVIDOR:8080`
- API: `http://IP-DEL-SERVIDOR:8080/api/v1/`
- Admin: `http://IP-DEL-SERVIDOR:8080/admin/`

Verificación rápida:

```bash
docker compose -f docker/docker-compose.yml ps
curl -s http://localhost:8080/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'
```

## Primeros pasos en la aplicación

1. Inicie sesión con el superusuario.
2. Cree o revise la empresa y su moneda funcional (CUP por defecto).
3. Verifique el catálogo de cuentas (`/contabilidad/cuentas`).
4. Revise impuestos y escalas (`/impuestos`) antes de facturar.
5. Cree almacenes, productos, clientes y proveedores.
6. Registre una compra inicial para cargar inventario.
7. Configure cuentas bancarias y saldos iniciales.

Si usó `seed_demo`, la empresa `DEMO001` y el usuario `admin/admin123` ya
existen. **Cambie la contraseña inmediatamente** desde la aplicación o con:

```bash
docker compose -f docker/docker-compose.yml exec backend python manage.py changepassword admin
```

## Copias de seguridad

### Base de datos

```bash
docker compose -f docker/docker-compose.yml exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
  > respaldo_sisconta_$(date +%F).sql
```

Restauración:

```bash
cat respaldo_sisconta_YYYY-MM-DD.sql | \
  docker compose -f docker/docker-compose.yml exec -T db psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

### Volúmenes

```bash
docker run --rm -v sisconta_postgres_data:/data -v "$PWD":/backup alpine \
  tar czf /backup/postgres_data_$(date +%F).tar.gz -C /data .
```

Programe copias diarias y guarde al menos una copia fuera del servidor.

## Actualizaciones

```bash
cd /opt/sisconta
# Copie la nueva versión del código
docker compose -f docker/docker-compose.yml build
docker compose -f docker/docker-compose.yml up -d
docker compose -f docker/docker-compose.yml exec backend python manage.py migrate
docker compose -f docker/docker-compose.yml exec backend python manage.py collectstatic --noinput
```

Las migraciones son acumulativas. Haga una copia de seguridad antes de cada
actualización.

## Instalación sin Internet

En un equipo con Internet:

```bash
docker compose build
docker save sisconta-backend sisconta-frontend postgres:16-alpine -o sisconta-images.tar
```

Traslade el archivo y el proyecto al servidor sin Internet:

```bash
docker load -i sisconta-images.tar
cd /opt/sisconta
docker compose -f docker/docker-compose.yml up -d --no-build
```

Asegúrese de que las imágenes tengan los nombres que espera Compose. Puede
verificarlos con `docker compose -f docker/docker-compose.yml images`.

## HTTPS y exposición fuera de la LAN

Para uso exclusivamente en LAN, HTTP puede ser aceptable. Si el sistema se
expone a Internet o a una red no confiable:

- Coloque un proxy inverso con TLS (Nginx, Caddy o Traefik).
- Use un certificado válido.
- Actualice `DJANGO_ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` con el dominio HTTPS.
- Active redirección a HTTPS y cookies seguras.
- Restrinja el acceso por firewall/VPN.

## Seguridad operativa

- Cambie `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`.
- No publique el puerto de PostgreSQL fuera de la red de Docker.
- Mantenga el servidor y las imágenes actualizados.
- Use usuarios nominales, no cuentas compartidas.
- Revise periódicamente los asientos y reportes.
- Restrinja el acceso físico y lógico al servidor.
- Realice y pruebe restauraciones de respaldo.
- No use `DJANGO_DEBUG=1` en producción.

## Diagnóstico

```bash
docker compose -f docker/docker-compose.yml ps
docker compose -f docker/docker-compose.yml logs -f backend
docker compose -f docker/docker-compose.yml logs -f frontend
docker compose -f docker/docker-compose.yml exec backend python manage.py check
docker compose -f docker/docker-compose.yml exec backend python manage.py test apps
```

Si el frontend muestra errores de red, verifique que Nginx pueda resolver
`backend` y que `VITE_API_URL=/api` se haya usado al construir la imagen.

Si aparece `DisallowedHost`, agregue el dominio o IP a `DJANGO_ALLOWED_HOSTS` y
reinicie el backend.

Si aparece un error CSRF en el admin, agregue el origen exacto a
`CSRF_TRUSTED_ORIGINS`.
