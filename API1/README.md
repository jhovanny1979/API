# API1 - Version 2 (Solo Google Sheets)

Esta carpeta contiene una version de prueba del formulario que mantiene el look and feel y guarda directamente en Google Sheets (Apps Script Web App), sin Excel local.

## Archivo principal
- `formulario-aprobacion-pagos-v2.html`

## Comportamiento
- Conserva el flujo de 4 pasos.
- Conserva validaciones y resumen.
- Evita repetir aprobador en Nivel 2 (si ya fue usado en Nivel 1).
- Envia los datos directo a:
  - `https://script.google.com/macros/s/AKfycbw0XF5yLFWAtYGczrqoN0mxI4gZ-uidBFKlxSkhbwVa8x69qUxDZr3Jzv35zCHMqQBt/exec`

## Nota tecnica
Se usa `fetch` con `mode: 'no-cors'` para poder enviar desde sitio estatico sin depender de backend local.
