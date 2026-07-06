# Runbook de producción — Diagnóstico Catálogos v2

**Servidor:** `stockgi-prod-vm` (Tailscale 100.116.114.36)
**Usuario SSH:** `stockgiadmin`
**Llave:** `~/.ssh/stockgi_rsa`
**Ruta en servidor:** `/home/stockgiadmin/diagnostico-v2/`
**URL pública:** `https://diagnostico.stockgi.com`

---

## Arquitectura de producción

```
Internet → Cloudflare → cloudflared (container, network_mode:host)
                              ↓ http://localhost:8020
                         diagnostico-v2-app (container, puerto 8020→8000)
                              ↓
                         FastAPI (sirve React + API en un solo proceso)
```

El frontend React está compilado dentro de la imagen Docker y se sirve como estático desde FastAPI (`/backend/static/`). No hay servidor Nginx separado para esta app.

---

## Deploy (actualización de código)

```powershell
# Desde D:\12. StockGI\Diagnostico\diagnostico-v2\ en local (PowerShell)
cd "D:\12. StockGI\Diagnostico\diagnostico-v2"

# Transferir archivos y reconstruir en servidor
tar --exclude=backend/venv --exclude=backend/__pycache__ --exclude="backend/**/__pycache__" --exclude=frontend/node_modules --exclude=frontend/dist --exclude=.git -czf - backend/ frontend/ Dockerfile docker-compose.yml | ssh stockgi-prod-vm "cd /home/stockgiadmin/diagnostico-v2 && tar -xzf - && docker compose up --build -d"
```

El rebuild tarda ~3 minutos (Node compila React + pip instala dependencias Python con GTK).

---

## Verificar estado

```bash
# Estado de containers
ssh stockgi-prod-vm "docker ps --filter 'name=diagnostico-v2' --format 'table {{.Names}}\t{{.Status}}'"

# Health check
ssh stockgi-prod-vm "curl -s http://localhost:8020/api/health"

# Logs del backend
ssh stockgi-prod-vm "docker logs diagnostico-v2-app --tail 50"

# Logs de cloudflared (tunnel)
ssh stockgi-prod-vm "docker logs diagnostico-v2-cloudflared --tail 20"
```

---

## Reiniciar solo cloudflared (sin rebuild)

```bash
ssh stockgi-prod-vm "docker restart diagnostico-v2-cloudflared"
```

Útil si el túnel pierde conexión sin que el app haya cambiado.

---

## Detener todo

```bash
ssh stockgi-prod-vm "cd /home/stockgiadmin/diagnostico-v2 && docker compose down"
```

---

## Levantar desde cero en el servidor (primera vez o recuperación)

```bash
ssh stockgi-prod-vm
cd /home/stockgiadmin/diagnostico-v2
docker compose up --build -d
```

---

## Diagnóstico del tunnel Cloudflare

El `cloudflared` debe mostrar 4 conexiones registradas (`connIndex=0..3`) en los logs. Si muestra `hard_fail=true` pero al menos una región pasa (mia/bog), el túnel funciona igual.

Si el dominio da 502:
1. Verificar que `diagnostico-v2-app` esté `(healthy)` — puede tardar 15s en arrancar
2. Verificar que cloudflared apunte a `http://localhost:8020` (ver config en logs)
3. Reiniciar cloudflared si el app acaba de reiniciarse
4. Confirmar en Cloudflare dashboard que el túnel tiene exactamente UNA configuración para `diagnostico.stockgi.com` (tunnel dedicado, no compartido con soporte)

---

## Variables de entorno (docker-compose.yml)

| Variable | Valor en prod |
|---|---|
| `ENVIRONMENT` | `production` |
| `ALLOWED_ORIGIN` | `https://diagnostico.stockgi.com` |

En `production`, CORS solo acepta peticiones de `ALLOWED_ORIGIN`. En `development` (local) acepta `*`.

---

## Token del tunnel Cloudflare

El token está hardcodeado en `docker-compose.yml` → campo `command` del servicio `cloudflared`. Es el token del tunnel `diagnostico-v2` creado en el dashboard de Cloudflare. **No compartir con otros proyectos** — cada proyecto usa su propio tunnel dedicado.
