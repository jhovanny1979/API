# Google Sheets (doble escritura)

Tu URL actual:
- `https://docs.google.com/spreadsheets/d/e/.../pub?output=csv`
- Esa URL es solo lectura y NO sirve para insertar filas.

## Pasos
1. Abre tu Google Sheet original.
2. Ve a `Extensiones > Apps Script`.
3. Pega el contenido de `google-sheets-aprobaciones.gs` en `Code.gs`.
4. Publica como Web App:
   - `Implementar > Nueva implementación > Aplicación web`
   - Ejecutar como: `Tú`
   - Quién tiene acceso: `Cualquiera`
5. Copia la URL final que termina en `/exec`.
6. Ejecuta `configurar-google-write-url.bat` y pega esa URL.

## Resultado esperado
- Cada envío del formulario guarda en:
  - `aprobaciones_local.xlsx` (local)
  - Google Sheets (online)

Si Google falla, la API deshace la fila local para no desincronizar datos.
