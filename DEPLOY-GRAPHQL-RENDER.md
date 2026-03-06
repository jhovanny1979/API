# Publicar GraphQL en internet (Render)

Objetivo: consumir los datos de Google Sheets desde Altair **sin localhost**.

## 1) Subir estos archivos a GitHub
- api_graphql_sheets.py
- requirements-graphql.txt
- Procfile.graphql

## 2) Crear servicio en Render
1. Entra a https://render.com
2. New + > Web Service
3. Conecta tu repo de GitHub
4. Configura:
- Runtime: Python
- Build Command: `pip install -r requirements-graphql.txt`
- Start Command: `python api_graphql_sheets.py`

## 3) Variable de entorno obligatoria
En Render > Environment añade:
- `GOOGLE_SHEETS_READ_CSV_URL` = tu URL CSV publicada de Google Sheets

Valor actual sugerido:
`https://docs.google.com/spreadsheets/d/e/2PACX-1vTvOr6IWBalaNHxiDntG8sAxzMnNvGUc-v89U50IG11wMe0OMwsW_79gZlHZ2WVzxEOcNKUcCiWcpCd/pub?output=csv`

## 4) Probar endpoint público
Cuando Render despliegue, tendrás una URL tipo:
`https://tu-servicio.onrender.com/graphql`

Prueba en Altair:
```graphql
query {
  health
}
```

```graphql
query {
  total
}
```

```graphql
query {
  aprobaciones(limit: 20) {
    numeroFactura
    proveedor
    monto
    estadoFinal
    fechaSolicitud
  }
}
```

## Nota
Esto no cambia tu formulario local ni tu API local. Solo agrega un endpoint público de lectura para Altair.

## 5) Seguridad con token (Header)
Añade estas variables en Render > Environment:
- `GRAPHQL_AUTH_TOKEN` = tu token secreto (ej: `MiTokenSuperSecreto2026`)
- `GRAPHQL_AUTH_HEADER` = nombre del header (opcional, default: `Authorization`)
- `GRAPHQL_AUTH_SCHEME` = esquema para Authorization (opcional, default: `Bearer`)

### Ejemplo recomendado en Altair
Header key: `Authorization`
Header value: `Bearer MiTokenSuperSecreto2026`

### Alternativa con header personalizado
Si defines `GRAPHQL_AUTH_HEADER=X-API-Key`, en Altair envías:
Header key: `X-API-Key`
Header value: `MiTokenSuperSecreto2026`

Si el token no se envía o es incorrecto, el API responde `401 UNAUTHORIZED`.
