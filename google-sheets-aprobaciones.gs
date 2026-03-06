const SHEET_NAME = 'aprobaciones_Sheets';
const HEADERS = [
  'Timestamp',
  'Fecha Solicitud',
  'Solicitante',
  'Proveedor',
  'N° Factura',
  'Fecha Vencimiento',
  'Moneda',
  'Monto',
  'Concepto del Pago',
  'Aprobador N1',
  'Decisión N1',
  'Comentarios N1',
  'Fecha Aprobación N1',
  'Aprobador N2',
  'Decisión N2',
  'Comentarios N2',
  'Fecha Aprobación N2',
  'Estado Final'
];

function doGet() {
  return ContentService
    .createTextOutput('Webhook de aprobaciones activo')
    .setMimeType(ContentService.MimeType.TEXT);
}

function doPost(e) {
  try {
    const payload = parsePayload_(e);
    const sheet = getOrCreateSheet_();

    const row = [new Date()];
    for (let i = 1; i < HEADERS.length; i += 1) {
      row.push(payload[HEADERS[i]] || '');
    }

    sheet.appendRow(row);

    return ContentService
      .createTextOutput(JSON.stringify({ ok: true }))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (error) {
    return ContentService
      .createTextOutput(JSON.stringify({ ok: false, error: String(error) }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

function parsePayload_(e) {
  if (e && e.parameter && e.parameter.payload) {
    return JSON.parse(e.parameter.payload);
  }

  if (e && e.postData && e.postData.contents) {
    return JSON.parse(e.postData.contents);
  }

  return {};
}

function getOrCreateSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);

  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
  }

  if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
  }

  return sheet;
}

