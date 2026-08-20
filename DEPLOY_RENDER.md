# Deploy a Render (Backend + IA NVIDIA)

## 1) Antes de subir a GitHub

1. Verifica que no exista ningun archivo `.env` trackeado.
2. Este repo ya incluye `.gitignore` para bloquear secretos.
3. La clave de NVIDIA debe ir SOLO en variables de entorno de Render.

## 2) Subir a GitHub

1. Crea tu repositorio en GitHub.
2. Sube este proyecto tal como esta.
3. Confirma que estos archivos esten presentes:
   - `render.yaml`
   - `backend/.env.example`
   - `backend/app/routes/ai.py`

## 3) Crear servicio en Render

1. En Render: New + Blueprint.
2. Selecciona tu repo de GitHub.
3. Render detectara `render.yaml` y creara el servicio web.

## 4) Variables de entorno obligatorias en Render

Configura en el servicio Web de Render:

- `NVIDIA_API_KEY` = tu clave real (no subir al repo)
- `JWT_SECRET` = cadena segura (si no la genero Render automaticamente)
- `AI_PROVIDER` = `nvidia`
- `NVIDIA_BASE_URL` = `https://integrate.api.nvidia.com/v1`
- `NVIDIA_MODEL` = `meta/llama-3.1-70b-instruct`
- `DATABASE_URL` = `sqlite:///./data/rescate_venezuela.db` (inicial)

Opcionales:

- `TELEGRAM_BOT_TOKEN`
- `CORS_ORIGINS` (por ejemplo: `https://tu-frontend.onrender.com,https://tu-dominio.com`)

## 5) Probar que la IA esta activa

Despues del deploy, prueba:

- `GET /health`
- `GET /api/ai/status`
- `POST /api/ai/analyze-zone` con body JSON:

```json
{
  "zone_name": "Caracas"
}
```

Si `available=true` en `/api/ai/status`, la IA quedo conectada.

## 6) Base de datos recomendada (siguiente paso)

Para produccion real, cambia de SQLite a Postgres administrado:

1. Crea PostgreSQL en Render.
2. Copia Internal Database URL.
3. Sustituye `DATABASE_URL` en el servicio web.
4. Redeploy.

## 7) Seguridad

- Nunca pegues claves en codigo ni en commits.
- Si una clave se expuso en chat, se recomienda rotarla desde el panel del proveedor.
