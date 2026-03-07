# Documentacion Completa - Proyecto API/Forms/GraphQL

## 1) Endpoints GraphQL

### Local (tu PC)
- Endpoint GraphQL: `http://127.0.0.1:5502/graphql`
- Health: `http://127.0.0.1:5502/health`

### Publico (Render)
- Endpoint GraphQL: `https://api-0ivq.onrender.com/graphql`
- Health: `https://api-0ivq.onrender.com/health`

## 2) Endpoints y URLs del formulario

### Localhost
- Formulario aprobaciones v1: `http://127.0.0.1:5500/formulario-aprobacion-pagos.html`
- Formulario usuarios: `http://127.0.0.1:5500/formulario-usuarios.html`
- API local (Excel + Google): `http://127.0.0.1:5501/api/aprobaciones`

### Render - Sitio estatico v1
- Base: `https://formularios-api.onrender.com`
- Formulario v1: `https://formularios-api.onrender.com/formulario-aprobacion-pagos.html`

### Render - Sitio estatico v2 (API1)
- Base: `https://api-1-pr2j.onrender.com`
- Formulario v2: `https://api-1-pr2j.onrender.com/formulario-aprobacion-pagos-v2.html`

## 3) Fuentes de datos

### Google Sheets (lectura CSV)
- URL CSV publica configurada:
`https://docs.google.com/spreadsheets/d/e/2PACX-1vTvOr6IWBalaNHxiDntG8sAxzMnNvGUc-v89U50IG11wMe0OMwsW_79gZlHZ2WVzxEOcNKUcCiWcpCd/pub?output=csv`

### Google Sheets (escritura Apps Script)
- Web App URL:
`https://script.google.com/macros/s/AKfycbw0XF5yLFWAtYGczrqoN0mxI4gZ-uidBFKlxSkhbwVa8x69qUxDZr3Jzv35zCHMqQBt/exec`

## 4) Versiones funcionales

### Version 1 (raiz)
- Archivo principal: `formulario-aprobacion-pagos.html`
- Envio de datos hacia API local `5501`.
- La API local guarda en Excel y en Google Sheets.
- Si falla Google en modo obligatorio, hace rollback de la fila local para evitar desincronizacion.
- Incluye regla: el aprobador de Nivel 2 no puede ser el mismo de Nivel 1.

### Version 2 (carpeta API1)
- Archivo principal: `API1/formulario-aprobacion-pagos-v2.html`
- Mantiene look & feel y flujo del formulario.
- Envia directo a Google Sheets (Apps Script), sin Excel local.
- Usa `fetch` con `mode: 'no-cors'` para funcionar desde sitio estatico.

## 5) Backend local de Excel

### Archivo
- `api_excel_local.py`

### Funciones clave implementadas
- Lectura robusta de `integraciones.json` (incluyendo BOM).
- Escritura local en `aprobaciones_local.xlsx`.
- Auto-reparacion si el Excel esta corrupto (`BadZipFile`): respalda y recrea.
- Doble escritura local + Google con rollback local si Google falla.
- Errores manejados: `EXCEL_LOCKED`, `GOOGLE_URL_NOT_CONFIGURED`, `GOOGLE_URL_READONLY`, `GOOGLE_UNREACHABLE`, etc.

## 6) Backend GraphQL

### Archivo
- `api_graphql_sheets.py`

### Queries disponibles
- `health`
- `total(proveedor, estadoFinal, factura)`
- `aprobaciones(limit, offset, proveedor, estadoFinal, factura)`

### Ejemplo rapido
```graphql
query {
  total
  aprobaciones(limit: 10) {
    numeroFactura
    proveedor
    monto
    estadoFinal
    fechaSolicitud
  }
}
```

## 7) Seguridad de GraphQL por Token

### Variables de entorno soportadas
- `GRAPHQL_AUTH_TOKEN`
- `GRAPHQL_AUTH_HEADER` (default `Authorization`)
- `GRAPHQL_AUTH_SCHEME` (default `Bearer`)

### Header recomendado en Altair
- Key: `Authorization`
- Value: `Bearer TU_TOKEN`

### Comportamiento
- Sin token configurado: endpoint abierto.
- Con token configurado: responde `401 UNAUTHORIZED` si no envias header valido.

## 8) Scripts de arranque/parada local

### Arranque
- `iniciar-localhost.vbs`
- `iniciar-localhost-background.ps1`

### Parada
- `detener-localhost.vbs`
- `detener-localhost-background.ps1`

### Puertos levantados
- `5500` (sitio local)
- `5501` (API Excel local)
- `5502` (GraphQL local)

## 9) Despliegues Render

### Servicio Web (GraphQL)
- URL: `https://api-0ivq.onrender.com`
- Start command: `python api_graphql_sheets.py`
- Build command: `pip install -r requirements-graphql.txt`

### Sitio estatico v1
- URL: `https://formularios-api.onrender.com`

### Sitio estatico v2 (API1)
- URL: `https://api-1-pr2j.onrender.com`
- Publish Directory usado: `API1`

## 10) Git, ramas y PR

### Repositorio
- `https://github.com/jhovanny1979/API`

### Rama principal
- `main`

### Rama v2 creada
- `codex/api1-v2-sheets`

### Commit de v2
- `7106ef4` - "API1 v2: formulario solo Google Sheets"

### PR de v2
- `https://github.com/jhovanny1979/API/pull/new/codex/api1-v2-sheets`

## 11) Pruebas recomendadas

### Flujo v2 (solo Sheets)
1. Abrir `https://api-1-pr2j.onrender.com/formulario-aprobacion-pagos-v2.html`.
2. Enviar un registro.
3. Verificar fila nueva en Google Sheets.
4. Consultar en Altair usando `https://api-0ivq.onrender.com/graphql`.
5. Ejecutar query `total` y luego `aprobaciones`.

### Flujo local v1 (Excel + Sheets)
1. Ejecutar `iniciar-localhost.vbs`.
2. Abrir `http://127.0.0.1:5500/formulario-aprobacion-pagos.html`.
3. Enviar un registro.
4. Verificar `aprobaciones_local.xlsx` y Google Sheets.

## 12) Troubleshooting rapido

### 404 Not Found en GraphQL
- Verifica que la ruta sea `/graphql` (no `grapql`).

### Failed to fetch en formulario
- API local no disponible o bloqueada.
- Verificar `http://127.0.0.1:5501/api/aprobaciones`.

### 401 UNAUTHORIZED en GraphQL
- Header/token incorrecto o faltante.

### GOOGLE_URL_NOT_CONFIGURED
- Falta `google_sheets_write_url` en `integraciones.json` o env.

### GOOGLE_URL_READONLY
- Se uso URL CSV (`output=csv`) para escritura.
- Para escritura usar URL Web App `/exec`.

---

## Archivos de referencia en el repo
- `api_excel_local.py`
- `api_graphql_sheets.py`
- `formulario-aprobacion-pagos.html`
- `API1/formulario-aprobacion-pagos-v2.html`
- `integraciones.json`
- `google-sheets-aprobaciones.gs`
- `ALTAIR-GRAPHQL.md`
- `DEPLOY-GRAPHQL-RENDER.md`
