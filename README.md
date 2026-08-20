# 🚨 Rescate Venezuela

Sistema de gestión gratuito para coordinar equipos de rescate e insumos en Venezuela, con capacidad **offline-first** y funcionamiento vía **Telegram**.

## 🌟 Características

### 📋 Gestión Completa (14 Módulos)
| # | Categoría | Descripción |
|---|-----------|-------------|
| 01 | **Personas Desaparecidas** | Registro y búsqueda de desaparecidos |
| 02 | **Reporte de Daños** | Daños estructurales con severidad |
| 03 | **Voluntarios** | Registro y asignación de voluntarios |
| 04 | **Inspección de Habitabilidad** | Evaluación de viviendas |
| 05 | **Centros de Acopio** | Gestión de centros de recolección |
| 06 | **Insumos por Zona** | Necesidades de suministros |
| 07 | **Donaciones** | Seguimiento de donaciones |
| 08 | **Centros de Alimentación** | Comedores y distribución de comida |
| 09 | **Refugios** | Alojamiento temporal |
| 10 | **Pacientes en Hospitales** | Pacientes y necesidades de evacuación |
| 11 | **Mascotas** | Animales perdidos/rescatados |
| 12 | **Logística** | Transporte y rutas |
| 13 | **Apoyo Médico** | Atención médica y psicológica |
| 14 | **Sync Engine** | Sincronización offline/online |

### 🗺️ Mapa de Calor
- Visualización de zonas más afectadas
- Datos agregados de todas las fuentes
- Actualización en tiempo real
- Gradiente de intensidad (verde → rojo)

### 🤖 IA Asistente (Ollama)
- Análisis de zonas afectadas
- Matching de personas desaparecidas
- Optimización de distribución de insumos
- Funciona 100% local (sin internet)

### 📱 Funciona en Mensajería (Telegram)
- Bot interactivo con comandos
- Reportar daños, desaparecidos, insumos
- Consultar centros de acopio y refugios
- Búsqueda de personas
- Asesoramiento por IA

### 🔌 Offline-First
- Service Worker con caché inteligente
- Reportes guardados localmente
- Sincronización automática al reconectar
- Funciona sin internet

## 🚀 Inicio Rápido

### Opción 1: Docker (Recomendado)
```bash
# Clonar repositorio
git clone https://github.com/tu-usuario/rescate-venezuela.git
cd rescate-venezuela

# Iniciar todos los servicios
docker-compose up -d

# Acceder a la app
# http://localhost
```

### Opción 2: Desarrollo Local

#### Backend
```bash
cd backend

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus valores

# Iniciar servidor
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
# Simplemente abre frontend/index.html en tu navegador
# O sirve con cualquier servidor estático:
cd frontend
python -m http.server 3000
```

### Opción 3: Vercel (Producción)
```bash
# Instalar Vercel CLI
npm i -g vercel

# Deploy
vercel --prod
```

## 🤖 Configurar Telegram Bot

1. Habla con [@BotFather](https://t.me/BotFather) en Telegram
2. Crea un nuevo bot: `/newbot`
3. Copia el token
4. Agrega el token a tu `.env`:
```env
TELEGRAM_BOT_TOKEN=tu_token_aqui
```

## 🧠 Configurar IA Local (Ollama)

```bash
# Instalar Ollama
# https://ollama.ai/download

# Descargar modelo
ollama pull llama3.2

# Verificar que corre
ollama serve
```

## 📡 Scrapers de Datos

El sistema incluye scrapers para integrar datos de iniciativas existentes:

```bash
cd backend
python -m app.scrapers.run_all
```

Fuentes integradas:
- venezuelareporta.org
- terremotovenezuela.com
- centros-acopio-vzla.com
- refugiosvenezuela.com
- Y más...

## 🏗️ Arquitectura

```
rescate-venezuela/
├── backend/                    # FastAPI Backend
│   ├── app/
│   │   ├── ai/                # Motor de IA (Ollama)
│   │   ├── models/            # Modelos SQLAlchemy
│   │   ├── routes/            # API Routes (14 módulos)
│   │   ├── scrapers/          # Scrapers de datos
│   │   ├── services/          # Servicios de negocio
│   │   ├── telegram/          # Bot de Telegram
│   │   └── utils/             # Utilidades (auth, etc.)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # PWA Frontend
│   ├── index.html             # App principal
│   ├── sw.js                  # Service Worker
│   ├── manifest.json          # PWA Manifest
│   └── offline.html           # Página offline
├── scrapers/                   # Scripts de scraping
├── docker-compose.yml         # Orquestación
├── nginx.conf                 # Proxy reverso
└── vercel.json                # Deploy config
```

## 🔧 API Endpoints

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET/POST | `/api/missing-persons/` | Personas desaparecidas |
| GET/POST | `/api/damage-reports/` | Reportes de daños |
| GET/POST | `/api/volunteers/` | Voluntarios |
| GET/POST | `/api/collection-centers/` | Centros de acopio |
| GET/POST | `/api/supplies/` | Insumos |
| GET/POST | `/api/shelters/` | Refugios |
| GET/POST | `/api/patients/` | Pacientes |
| GET/POST | `/api/pets/` | Mascotas |
| GET/POST | `/api/logistics/` | Logística |
| GET/POST | `/api/medical-support/` | Apoyo médico |
| GET | `/api/heatmap/` | Mapa de calor |
| POST | `/api/sync/push` | Sincronizar datos offline |
| POST | `/api/sync/pull` | Obtener actualizaciones |

## 📱 Comandos de Telegram

```
/start           - Iniciar bot
/ayuda           - Ver ayuda
/buscar [nombre] - Buscar desaparecidos
/reportar_daño   - Reportar daño estructural
/reportar_desaparecido - Reportar desaparecido
/reportar_insumo - Reportar necesidad de insumos
/ofrecer_voluntario - Ofrecerse como voluntario
/centros         - Listar centros de acopio
/refugios        - Listar refugios disponibles
/mapa            - Ver mapa de calor
/asesorar [zona] - Asesoramiento por IA
```

## 🌍 Deploy

### Vercel (Frontend)
```bash
vercel --prod
```

### Railway / Render (Backend)
```bash
# Conectar repositorio
# Configurar variables de entorno
# Deploy automático
```

## 📄 Licencia

**Gratuito** - Creado para ayudar en la emergencia de Venezuela.

## 🙏 Agradecimientos

A todas las iniciativas que están ayudando:
- venezuelareporta.org
- terremotovenezuela.com
- rescate-ve.vercel.app
- Y todas las demás listadas en la documentación

---

**Hecho con ❤️ para Venezuela**