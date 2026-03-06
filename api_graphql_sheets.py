import csv
import hmac
import io
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
VENDOR_LIB = ROOT / 'vendor_lib'
if VENDOR_LIB.exists():
    sys.path.insert(0, str(VENDOR_LIB))

from graphql import build_schema, graphql_sync

HOST = os.getenv('GRAPHQL_HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', os.getenv('GRAPHQL_PORT', '5502')))
CONFIG_FILE = ROOT / 'integraciones.json'
AUTH_HEADER_NAME = os.getenv('GRAPHQL_AUTH_HEADER', 'Authorization').strip() or 'Authorization'
AUTH_TOKEN = os.getenv('GRAPHQL_AUTH_TOKEN', '').strip()
AUTH_SCHEME = os.getenv('GRAPHQL_AUTH_SCHEME', 'Bearer').strip() or 'Bearer'


def load_config_() -> dict:
    cfg = {
        'google_sheets_read_csv_url': '',
    }

    if CONFIG_FILE.exists():
        try:
            raw_cfg = CONFIG_FILE.read_text(encoding='utf-8-sig').lstrip('\ufeff')
            file_cfg = json.loads(raw_cfg)
            if isinstance(file_cfg, dict):
                cfg.update(file_cfg)
        except Exception:
            pass

    env_url = os.getenv('GOOGLE_SHEETS_READ_CSV_URL', '').strip()
    if env_url:
        cfg['google_sheets_read_csv_url'] = env_url

    return cfg


def pick_(row: dict, *keys: str) -> str:
    for key in keys:
        if key in row and row[key] is not None:
            return str(row[key]).strip()
    return ''


def normalize_row_(row: dict) -> dict:
    return {
        'timestamp': pick_(row, 'Timestamp', 'timestamp'),
        'fechaSolicitud': pick_(row, 'Fecha Solicitud', 'fecha_solicitud'),
        'solicitante': pick_(row, 'Solicitante', 'solicitante'),
        'proveedor': pick_(row, 'Proveedor', 'proveedor'),
        'numeroFactura': pick_(row, 'N° Factura', 'Nro Factura', 'No Factura', 'numero_factura'),
        'fechaVencimiento': pick_(row, 'Fecha Vencimiento', 'fecha_vencimiento'),
        'moneda': pick_(row, 'Moneda', 'moneda'),
        'monto': pick_(row, 'Monto', 'monto'),
        'conceptoPago': pick_(row, 'Concepto del Pago', 'Concepto', 'concepto_pago'),
        'aprobadorN1': pick_(row, 'Aprobador N1', 'aprobador_n1'),
        'decisionN1': pick_(row, 'Decision N1', 'Decisión N1', 'decision_n1'),
        'comentariosN1': pick_(row, 'Comentarios N1', 'comentarios_n1'),
        'fechaAprobacionN1': pick_(row, 'Fecha Aprobacion N1', 'Fecha Aprobación N1', 'fecha_aprobacion_n1'),
        'aprobadorN2': pick_(row, 'Aprobador N2', 'aprobador_n2'),
        'decisionN2': pick_(row, 'Decision N2', 'Decisión N2', 'decision_n2'),
        'comentariosN2': pick_(row, 'Comentarios N2', 'comentarios_n2'),
        'fechaAprobacionN2': pick_(row, 'Fecha Aprobacion N2', 'Fecha Aprobación N2', 'fecha_aprobacion_n2'),
        'estadoFinal': pick_(row, 'Estado Final', 'estado_final'),
    }


def fetch_rows_() -> list:
    cfg = load_config_()
    csv_url = (cfg.get('google_sheets_read_csv_url') or '').strip()
    if not csv_url:
        raise RuntimeError('GOOGLE_READ_CSV_URL_NOT_CONFIGURED')

    req = Request(csv_url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(req, timeout=20) as resp:
        raw = resp.read()

    text = raw.decode('utf-8-sig', errors='replace')
    reader = csv.DictReader(io.StringIO(text))

    rows = []
    for row in reader:
        if not any((v or '').strip() for v in row.values()):
            continue
        rows.append(normalize_row_(row))

    return rows


def apply_filters_(rows: list, proveedor: str | None, estado_final: str | None, factura: str | None) -> list:
    out = rows

    if proveedor:
        p = proveedor.strip().lower()
        out = [r for r in out if p in (r.get('proveedor') or '').lower()]

    if estado_final:
        e = estado_final.strip().lower()
        out = [r for r in out if e in (r.get('estadoFinal') or '').lower()]

    if factura:
        f = factura.strip().lower()
        out = [r for r in out if f in (r.get('numeroFactura') or '').lower()]

    return out


SCHEMA = build_schema(
    """
    type Aprobacion {
      timestamp: String
      fechaSolicitud: String
      solicitante: String
      proveedor: String
      numeroFactura: String
      fechaVencimiento: String
      moneda: String
      monto: String
      conceptoPago: String
      aprobadorN1: String
      decisionN1: String
      comentariosN1: String
      fechaAprobacionN1: String
      aprobadorN2: String
      decisionN2: String
      comentariosN2: String
      fechaAprobacionN2: String
      estadoFinal: String
    }

    type Query {
      health: String!
      aprobaciones(
        limit: Int = 100
        offset: Int = 0
        proveedor: String
        estadoFinal: String
        factura: String
      ): [Aprobacion!]!
      total(
        proveedor: String
        estadoFinal: String
        factura: String
      ): Int!
    }
    """
)


def resolve_health(_, _info):
    return 'ok'


def resolve_aprobaciones(_, _info, limit=100, offset=0, proveedor=None, estadoFinal=None, factura=None):
    rows = fetch_rows_()
    rows = apply_filters_(rows, proveedor, estadoFinal, factura)

    safe_offset = max(0, int(offset or 0))
    safe_limit = min(1000, max(1, int(limit or 100)))
    return rows[safe_offset:safe_offset + safe_limit]


def resolve_total(_, _info, proveedor=None, estadoFinal=None, factura=None):
    rows = fetch_rows_()
    rows = apply_filters_(rows, proveedor, estadoFinal, factura)
    return len(rows)


SCHEMA.get_type('Query').fields['health'].resolve = resolve_health
SCHEMA.get_type('Query').fields['aprobaciones'].resolve = resolve_aprobaciones
SCHEMA.get_type('Query').fields['total'].resolve = resolve_total


def graphql_payload_(query: str, variables: dict | None) -> tuple[int, dict]:
    result = graphql_sync(SCHEMA, query, variable_values=variables or {})

    payload = {'data': result.data}
    if result.errors:
        payload['errors'] = [{'message': err.message} for err in result.errors]

    return 200, payload


def extract_token_(handler: BaseHTTPRequestHandler) -> str:
    header_value = (handler.headers.get(AUTH_HEADER_NAME) or '').strip()
    if not header_value:
        return ''

    if AUTH_HEADER_NAME.lower() == 'authorization':
        expected_prefix = (AUTH_SCHEME + ' ').lower()
        if header_value.lower().startswith(expected_prefix):
            return header_value[len(expected_prefix):].strip()

    return header_value


def is_authorized_(handler: BaseHTTPRequestHandler) -> bool:
    if not AUTH_TOKEN:
        return True

    provided = extract_token_(handler)
    return bool(provided) and hmac.compare_digest(provided, AUTH_TOKEN)


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        allow_headers = ['Content-Type', 'Authorization', 'X-API-Key']
        if AUTH_HEADER_NAME not in allow_headers:
            allow_headers.append(AUTH_HEADER_NAME)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', ', '.join(allow_headers))

    def _json(self, status: int, data: dict):
        self.send_response(status)
        self._cors()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/health':
            self._json(200, {'ok': True, 'service': 'graphql-sheets'})
            return

        if parsed.path != '/graphql':
            self.send_response(404)
            self._cors()
            self.end_headers()
            return

        if not is_authorized_(self):
            self._json(401, {'data': None, 'errors': [{'message': 'UNAUTHORIZED'}]})
            return

        qs = parse_qs(parsed.query)
        query = (qs.get('query') or [''])[0]
        variables_text = (qs.get('variables') or [''])[0]
        variables = None

        if variables_text:
            try:
                variables = json.loads(variables_text)
            except Exception:
                variables = None

        if not query.strip():
            self._json(200, {'data': {'health': 'ok'}})
            return

        try:
            status, payload = graphql_payload_(query, variables)
            self._json(status, payload)
        except Exception as exc:
            self._json(500, {'data': None, 'errors': [{'message': str(exc)}]})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != '/graphql':
            self.send_response(404)
            self._cors()
            self.end_headers()
            return

        if not is_authorized_(self):
            self._json(401, {'data': None, 'errors': [{'message': 'UNAUTHORIZED'}]})
            return

        length = int(self.headers.get('Content-Length', '0'))
        raw = self.rfile.read(length)

        query = ''
        variables = None

        content_type = (self.headers.get('Content-Type') or '').lower()
        try:
            if 'application/json' in content_type:
                body = json.loads(raw.decode('utf-8', errors='ignore') or '{}')
                query = (body.get('query') or '').strip()
                variables = body.get('variables') if isinstance(body.get('variables'), dict) else None
            elif 'application/x-www-form-urlencoded' in content_type:
                form = parse_qs(raw.decode('utf-8', errors='ignore'))
                query = ((form.get('query') or [''])[0] or '').strip()
                vars_raw = (form.get('variables') or [''])[0]
                if vars_raw:
                    variables = json.loads(vars_raw)
            else:
                query = raw.decode('utf-8', errors='ignore').strip()
        except Exception:
            self._json(400, {'data': None, 'errors': [{'message': 'INVALID_REQUEST_BODY'}]})
            return

        if not query:
            self._json(400, {'data': None, 'errors': [{'message': 'GRAPHQL_QUERY_REQUIRED'}]})
            return

        try:
            status, payload = graphql_payload_(query, variables)
            self._json(status, payload)
        except Exception as exc:
            self._json(500, {'data': None, 'errors': [{'message': str(exc)}]})

    def log_message(self, fmt, *args):
        return


if __name__ == '__main__':
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        print(f'GraphQL API iniciada en http://{HOST}:{PORT}/graphql')
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()







