# CLAUDE.md — Diagnóstico Catálogos v2

Contexto específico de este proyecto. El CLAUDE.md global (`C:\Users\Andres Rodgers\.claude\CLAUDE.md`) sigue vigente para reglas de idioma, git, UX/UI y base de conocimiento.

---

## Qué es este proyecto

**Diagnóstico Catálogos v2** es una app web local (FastAPI + React) para diagnosticar la calidad de catálogos de materiales y servicios subidos como Excel.

Reemplaza la app de escritorio v1 (Python/Tkinter, `D:\4. STK Groups\2. StockGI\Diagnostico\Diagnostico APP\`) que estaba hardcodeada a 9 columnas fijas con UNSPSC obligatorio. La v2 es completamente flexible: el usuario sube cualquier Excel, el sistema mapea las columnas automáticamente, y el usuario decide cuáles analizar y con qué módulos.

**Destino final:** integrarse como módulo `services/cataloging` + `web/admon/features/cataloging` dentro de SLI3. Por ahora vive standalone en `D:\12. StockGI\Diagnostico\diagnostico-v2\`.

**Archivos de prueba reales:** `D:\12. StockGI\Diagnostico\doc\` (3 Excel con estructuras distintas: MATERIALES-ALMACEN, SERVICIOS-VENTAS, SERVICIOS-COMPRAS).

---

## Stack

| Capa | Tecnología | Versión |
|---|---|---|
| Backend | Python FastAPI + uvicorn | fastapi 0.115.5 |
| Frontend | React 19 + Vite + TypeScript | vite 8.x |
| Charts | Recharts | 3.x |
| Estado global | Zustand | 5.x |
| Fuzzy matching | rapidfuzz | 3.10.1 |
| Detección idioma | langdetect | 1.0.9 |
| PDF export | WeasyPrint + Jinja2 | WeasyPrint 62.3 + **pydyf 0.11.0** |
| Excel | pandas + openpyxl | 2.2.3 + 3.1.5 |
| Estilos | Tailwind CSS | 3.x |

**CRÍTICO — pydyf:** Fijar `pydyf==0.11.0`. La versión 0.12.x rompe WeasyPrint 62.3 con `AttributeError: 'super' object has no attribute 'transform'`.

---

## Despliegue

### Producción
- **URL:** `https://diagnostico.stockgi.com`
- **Servidor:** `stockgi-prod-vm` (Tailscale, SSH: `stockgiadmin@100.116.114.36`)
- **Mecanismo:** Docker Compose con imagen multi-stage (Node compila React → Python sirve todo)
- **Túnel:** Cloudflare Tunnel dedicado (`diagnostico-v2`) → `http://localhost:8020`
- **Runbook completo:** `docs/runbook-produccion.md`

### Local (desarrollo)
Puerto 5173 está reservado para otro proyecto (Rivio/Padel). El frontend de diagnóstico usa el 3000.

| Servicio | Puerto |
|---|---|
| Backend FastAPI | 8000 |
| Frontend Vite | **3000** |
| Docker local (app) | **8020** → 8000 |

---

## Comandos

```bash
# Desarrollo local sin Docker
# Backend (desde diagnostico-v2/backend/)
.\venv\Scripts\uvicorn main:app --port 8000 --reload

# Frontend (desde diagnostico-v2/frontend/)
npm run dev   # → http://localhost:3000
```

```powershell
# Docker local (recomendado para validar antes de subir a prod)
cd "D:\12. StockGI\Diagnostico\diagnostico-v2"
docker compose up --build -d   # → http://localhost:8020
```

```powershell
# Deploy a producción
cd "D:\12. StockGI\Diagnostico\diagnostico-v2"
tar --exclude=backend/venv --exclude=backend/__pycache__ --exclude="backend/**/__pycache__" --exclude=frontend/node_modules --exclude=frontend/dist --exclude=.git -czf - backend/ frontend/ Dockerfile docker-compose.yml | ssh stockgi-prod-vm "cd /home/stockgiadmin/diagnostico-v2 && tar -xzf - && docker compose up --build -d"
```

---

## Estructura de carpetas (solo archivos clave)

```
diagnostico-v2/
├── backend/
│   ├── main.py                          ← FastAPI app, CORS localhost:3000, 4 routers
│   ├── requirements.txt                 ← Dependencias Python (pydyf==0.11.0 fijado)
│   ├── models/
│   │   └── schemas.py                   ← Todos los Pydantic v2 models
│   ├── services/
│   │   ├── session_store.py             ← Sesiones in-memory (UUID), Jobs async
│   │   ├── file_loader.py               ← Carga Excel flexible, detección automática de header
│   │   ├── column_profiler.py           ← Auto-perfilado: detecta tipo + sugiere análisis
│   │   ├── pdf_generator.py             ← WeasyPrint render
│   │   └── analyzers/
│   │       ├── completeness.py
│   │       ├── duplicates_exact.py      ← Sort tokens, ngroup()
│   │       ├── duplicates_fuzzy.py      ← rapidfuzz cdist + union-find, bloques de 2000
│   │       ├── distribution.py
│   │       ├── text_quality.py
│   │       ├── language_detector.py     ← langdetect, seed=0 para reproducibilidad
│   │       ├── uom_analyzer.py          ← 20 unidades canónicas + fuzzy fallback
│   │       ├── classification.py        ← Validación UNSPSC (opcional)
│   │       └── enrichment_score.py
│   ├── routers/
│   │   ├── upload.py                    ← POST /api/upload, POST /api/upload/{id}/sheet
│   │   ├── profiling.py                 ← POST /api/profile (query params, NO body)
│   │   ├── analysis.py                  ← POST /api/analyze, GET /api/status/{job_id}
│   │   └── export.py                    ← GET /api/export/pdf/{session_id}
│   └── templates/
│       └── report.html                  ← Jinja2 + CSS inline para WeasyPrint (landscape A4)
└── frontend/
    ├── vite.config.ts                   ← Puerto 3000, proxy /api → localhost:8000
    ├── tailwind.config.js               ← Tokens de color SLI3
    └── src/
        ├── App.tsx                      ← BrowserRouter, wizard routes
        ├── api/
        │   ├── client.ts                ← axios, profileSession usa params (NO json body)
        │   └── types.ts                 ← Espejo TypeScript de schemas.py
        ├── store/
        │   └── diagnosticoStore.ts      ← Zustand: estado completo del wizard
        ├── pages/
        │   ├── UploadPage.tsx
        │   ├── ProfilingPage.tsx
        │   ├── ConfigurePage.tsx        ← Inicia análisis + polling
        │   └── DashboardPage.tsx        ← Resultados + Export PDF
        └── components/
            ├── ColumnProfileTable.tsx   ← Tabla interactiva de columnas (componente clave)
            ├── MetricCard.tsx
            └── charts/
                ├── CompletenessChart.tsx
                ├── DuplicatesChart.tsx
                ├── DistributionChart.tsx
                └── LanguageChart.tsx
```

---

## API endpoints

| Método | Endpoint | Cómo se llama |
|---|---|---|
| POST | `/api/upload` | multipart/form-data, campo `file` |
| POST | `/api/upload/{session_id}/sheet` | query param `sheet_name` |
| POST | `/api/profile` | **query params** `session_id`, `sheet_name` (NO body JSON) |
| POST | `/api/analyze` | JSON body: `{session_id, column_configs[{col_name, analyses, params}]}` |
| GET | `/api/status/{job_id}` | polling cada 2s desde el frontend |
| GET | `/api/results/{session_id}` | retorna dict con todos los resultados |
| GET | `/api/export/pdf/{session_id}` | retorna PDF binario |
| GET | `/api/health` | `{"status":"ok","version":"2.0.0"}` |

**Crítico — `/api/profile`:** usa query params, NO json body. El cliente axios lo envía con `{ params: { session_id, sheet_name } }`.

---

## Flujo del wizard (5 pasos)

```
[1. Upload] → [2. Profiling] → [3. Configure] → [4. Dashboard] → [5. Export PDF]
```

1. **Upload** — sube Excel, elige hoja, preview 10 filas
2. **Profiling** — tabla por columna: tipo detectado + análisis sugeridos (toggleables)
3. **Configure** — sliders (umbral fuzzy 50-100, top N distribución 5-50), botón "Iniciar análisis"
4. **Dashboard** — polling hasta job=done, KPIs + charts + tablas
5. **Export PDF** — descarga PDF landscape A4 con portada, resumen ejecutivo y secciones

---

## Auto-perfilado de columnas (column_profiler.py)

Para cada columna calcula: `dtype_detected`, `null_rate`, `cardinality_ratio`, `avg_length`, `sample_values` → sugiere análisis:

| Señal | Análisis sugeridos |
|---|---|
| Cardinality > 0.8 + texto + avg_len > 30 | fuzzy_duplicates, language_detection, text_quality |
| Cardinality > 0.8 + texto + avg_len ≤ 30 | exact_duplicates, fuzzy_duplicates, text_quality |
| Código (ratio > 0.6, avg_len ≤ 20, patrón) | exact_duplicates |
| Cardinality < 0.15 (categórica) | distribution, uom_standardization |
| Siempre | completeness |

---

## Catálogo de análisis

El catálogo está alineado al documento `PARÁMETROS PARA TENER EN CUENTA PARA LA REALIZACIÓN DE UN CATALOGO DE MATERIALES.docx`.

### Análisis activos (visibles al usuario)

| Módulo key | Label UI | Archivo | Notas |
|---|---|---|---|
| `completeness` | Completitud | completeness.py | null_rate es 0.0–1.0 (fracción, no %) |
| `text_quality` | Calidad de texto | text_quality.py | min/max/avg len, all_caps, special_chars |
| `taxonomy_consistency` | Taxonomía | taxonomy_consistency.py | patrón descriptivo dominante |
| `exact_duplicates` | Duplicados exactos | duplicates_exact.py | sort tokens + ngroup() |
| `fuzzy_duplicates` | Duplicados similares | duplicates_fuzzy.py | rapidfuzz cdist + union-find, bloques 2000 |
| `token_duplicates` | Duplicados por reordenamiento | duplicates_token.py | mismas palabras distinto orden ("cable 5A" = "5A cable") |
| `distribution` | Distribución de valores | distribution.py | top_n valores + others_count |
| `uom_standardization` | Unidades de medida | uom_analyzer.py | 20 canónicos + fuzzy ratio ≥ 75 |
| `value_standardization` | Variantes equivalentes | value_standardization.py | abreviaturas y variantes no estandarizadas |
| `code_composition` | Composición del código | code_composition.py | detecta si es consecutivo/semi-inteligente/alfanumérico |
| `stock_ranking` | Análisis de stock | stock_ranking.py | ranking top 20, resumen por planta/centro/almacén |

### Análisis ocultos (`hidden=True` en catálogo — en código pero no visibles)

| Módulo key | Razón |
|---|---|
| `information_sufficiency` | No está en el documento de parámetros |
| `language_detection` | No está en el documento de parámetros |
| `classification_validation` | No está en el documento de parámetros |
| `classification_structure` | No está en el documento de parámetros |
| `catalog_segmentation` | No está en el documento de parámetros |

### Análisis automáticos (no seleccionables, corren siempre)

| Módulo | Cuándo corre |
|---|---|
| `enrichment_score` | Auto al finalizar análisis, con todas las columnas analizadas. Alimenta el score del PDF. |

### Stock — parser robusto de formatos
`stock_ranking.py` convierte a numérico tolerando: enteros, decimales punto, miles US (`1,500`), europeo (`1.500,00`), y alfanuméricos con número (`"1500 UN"` → `1500`).

### Análisis diferido — Rotación
La rotación por año (últimos 5 años) está documentada como requerimiento pero diferida. Requiere que el Excel traiga columnas de movimiento por año. La estructura varía por cliente; se implementará con el primer caso real.

---

## PDF export — Gotchas de Jinja2

El template `report.html` usa WeasyPrint con Jinja2. Los resultados son dicts Python (de `model_dump()`). **Problema crítico:** en Jinja2, `.items` y `.values` sobre un dict resuelven al método de dict, no al key.

**Regla obligatoria en el template:**
- Siempre usar `r["items"]` (nunca `r.items`) cuando el key se llama `items`
- Siempre usar `g["values"]` (nunca `g.values`) cuando el key se llama `values`
- Otros keys seguros: `distribution`, `groups`, `variations`, `column`, etc. (no son métodos de dict)

---

## Diseño UI/UX

Hereda los tokens de SLI3 para fusión futura sin cambios:

| Token | Color |
|---|---|
| Primary | `#0D3B5E` |
| Accent | `#4A9CC7` |
| Success | `#2AA040` |
| Warning | `#D97706` |
| Danger | `#DC2626` |

Reglas del CLAUDE.md global que aplican aquí:
- **Badges de tipo de columna:** punto de color + texto (NO fondos `bg-blue-100`). Implementado en `ColumnProfileTable.tsx` con `DTYPE_BADGE`.
- **Badges de variantes UOM:** punto naranja + texto (NO `bg-amber-100`). En `DashboardPage.tsx`.
- No hay íconos en contenedores con fondo en esta app.

---

## Decisiones de arquitectura

### Sesiones in-memory
Sin base de datos por ahora. Las sesiones viven en un dict Python en `session_store.py`. Se pierden al reiniciar el backend. Diseñado para un solo usuario a la vez (uso local del equipo StockGI). En SLI3 futuro: tabla BD con RLS por inscripción.

### Carga flexible de Excel
`file_loader.py` detecta automáticamente en qué fila está el header (escanea primeras 10 filas, score = filled + 2×text). Resuelve que los Excel de clientes tienen headers en filas 6/7, no en la 1. Los `raw_bytes` de la sesión permiten recargar cualquier hoja sin re-upload.

### Análisis asíncrono con polling
FastAPI `BackgroundTasks` corre el análisis en background. Frontend hace polling a `/api/status/{job_id}` cada 2s. El análisis de 5470 filas con 51 módulos tarda ~75 segundos.

### Fuzzy duplicates escalable
`rapidfuzz.process.cdist()` en bloques de 2000 valores únicos para evitar problemas de memoria O(n²). Union-find para agrupar. En dataset de 5470 filas puede tardar 30-50s por columna.

---

## Integración futura a SLI3 (no implementar ahora)

| Componente | Hoy (standalone) | Futuro (SLI3) |
|---|---|---|
| Backend | `localhost:8000` standalone | `services/cataloging/` puerto 9082 |
| Frontend | app standalone puerto 3000 | `web/admon/src/features/cataloging/` |
| Auth | ninguna | JWT SLI3 + TenantContext |
| `api/client.ts` | `baseURL: ''` con proxy Vite | reemplazar por `appApi` de SLI3 |
| Zustand store | estado local | agregar `inscriptionId` + `tenantId` |
| Sesiones | in-memory dict | tabla BD con RLS por inscripción |

---

## Regla de mantenimiento

Actualizar este archivo cuando:
- Cambien los puertos
- Se agregue un módulo de análisis nuevo
- Se cambie el motor de PDF
- Se inicie la integración a SLI3
- Cambie la versión de WeasyPrint o pydyf
