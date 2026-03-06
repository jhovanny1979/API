import json
import os
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode
from urllib.request import Request, urlopen
from zipfile import BadZipFile


ROOT = Path(__file__).resolve().parent
VENDOR_LIB = ROOT / 'vendor_lib'
if VENDOR_LIB.exists():
    sys.path.insert(0, str(VENDOR_LIB))

from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException

HOST = '127.0.0.1'
PORT = 5501
SHEET_NAME = 'Aprobaciones'
XLSX_FILE = ROOT / 'aprobaciones_local.xlsx'
CONFIG_FILE = ROOT / 'integraciones.json'

HEADERS = [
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
    'Estado Final',
]

WRITE_LOCK = Lock()

def safe_print_(*args, **kwargs) -> None:
    try:
        print(*args, **kwargs)
    except Exception:
        pass


class GoogleWriteError(Exception):
    pass


def parse_payload_(raw: bytes, content_type: str) -> dict:
    text = raw.decode('utf-8', errors='ignore')

    if 'application/json' in content_type:
        return json.loads(text or '{}')

    if 'application/x-www-form-urlencoded' in content_type:
        form = parse_qs(text)
        if 'payload' in form and form['payload']:
            return json.loads(form['payload'][0])
        return {k: (v[0] if v else '') for k, v in form.items()}

    if text.strip().startswith('{'):
        return json.loads(text)

    return {}


def load_config_() -> dict:
    cfg = {
        'google_sheets_write_url': '',
        'google_sheets_read_csv_url': '',
        'require_google_write': True,
    }

    if CONFIG_FILE.exists():
        try:
            raw_cfg = CONFIG_FILE.read_text(encoding='utf-8-sig').lstrip('\ufeff')
            file_cfg = json.loads(raw_cfg)
            if isinstance(file_cfg, dict):
                cfg.update(file_cfg)
        except Exception:
            pass

    env_url = os.getenv('GOOGLE_SHEETS_WRITE_URL', '').strip()
    if env_url:
        cfg['google_sheets_write_url'] = env_url

    return cfg


def ensure_headers_(ws) -> None:
    first_row = [ws.cell(row=1, column=i + 1).value for i in range(len(HEADERS))]
    if first_row != HEADERS:
        for i, header in enumerate(HEADERS, start=1):
            ws.cell(row=1, column=i, value=header)


def open_workbook_safe_():
    if not XLSX_FILE.exists():
        return Workbook()

    try:
        return load_workbook(XLSX_FILE)
    except PermissionError:
        raise
    except (BadZipFile, InvalidFileException):
        # Si el archivo no es un xlsx valido, se respalda y se recrea.
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        broken = ROOT / f'aprobaciones_local_corrupto_{stamp}.xlsx'
        try:
            XLSX_FILE.replace(broken)
        except Exception:
            pass
        return Workbook()


def ensure_workbook_() -> None:
    with WRITE_LOCK:
        wb = open_workbook_safe_()

        if SHEET_NAME in wb.sheetnames:
            ws = wb[SHEET_NAME]
        else:
            ws = wb.active
            ws.title = SHEET_NAME

        ensure_headers_(ws)
        wb.save(XLSX_FILE)
        wb.close()

def build_row_(payload: dict) -> list:
    row = [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
    for header in HEADERS[1:]:
        row.append(payload.get(header, ''))
    return row


def append_local_row_(payload: dict) -> int:
    with WRITE_LOCK:
        wb = open_workbook_safe_()
        ws = wb[SHEET_NAME] if SHEET_NAME in wb.sheetnames else wb.active

        ensure_headers_(ws)
        ws.append(build_row_(payload))
        row_index = ws.max_row

        wb.save(XLSX_FILE)
        wb.close()
        return row_index

def rollback_local_row_(row_index: int) -> None:
    if row_index <= 1:
        return

    with WRITE_LOCK:
        wb = open_workbook_safe_()
        ws = wb[SHEET_NAME] if SHEET_NAME in wb.sheetnames else wb.active

        if ws.max_row >= row_index:
            ws.delete_rows(row_index, 1)

        wb.save(XLSX_FILE)
        wb.close()

def push_google_(payload: dict, cfg: dict) -> bool:
    write_url = (cfg.get('google_sheets_write_url') or '').strip()
    require_google = bool(cfg.get('require_google_write', True))

    if not write_url:
        if require_google:
            raise GoogleWriteError('GOOGLE_URL_NOT_CONFIGURED')
        return False

    if 'output=csv' in write_url.lower():
        raise GoogleWriteError('GOOGLE_URL_READONLY')

    body = urlencode({'payload': json.dumps(payload, ensure_ascii=False)}).encode('utf-8')
    req = Request(
        write_url,
        data=body,
        headers={
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
        },
        method='POST',
    )

    try:
        with urlopen(req, timeout=15) as resp:
            status = getattr(resp, 'status', 200)
            resp_text = resp.read().decode('utf-8', errors='ignore').strip()

            if status < 200 or status >= 300:
                raise GoogleWriteError(f'GOOGLE_HTTP_{status}')

            if resp_text:
                try:
                    data = json.loads(resp_text)
                    if isinstance(data, dict) and data.get('ok') is False:
                        err = data.get('error') or 'GOOGLE_RESPONSE_NOT_OK'
                        raise GoogleWriteError(str(err))
                except json.JSONDecodeError:
                    # Si no responde JSON, igual se considera aceptado.
                    pass

            return True
    except HTTPError as exc:
        raise GoogleWriteError(f'GOOGLE_HTTP_{exc.code}') from exc
    except URLError as exc:
        raise GoogleWriteError('GOOGLE_UNREACHABLE') from exc


class Handler(BaseHTTPRequestHandler):
    def _cors(self) -> None:
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS, GET')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _json(self, status: int, data: dict) -> None:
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
        if self.path != '/api/aprobaciones':
            self.send_response(404)
            self._cors()
            self.end_headers()
            return

        ensure_workbook_()
        cfg = load_config_()
        self._json(200, {
            'ok': True,
            'xlsx': str(XLSX_FILE),
            'google_configured': bool((cfg.get('google_sheets_write_url') or '').strip()),
            'google_read_csv_url': cfg.get('google_sheets_read_csv_url', ''),
        })

    def do_POST(self):
        if self.path != '/api/aprobaciones':
            self.send_response(404)
            self._cors()
            self.end_headers()
            return

        length = int(self.headers.get('Content-Length', '0'))
        raw = self.rfile.read(length)

        local_row_index = None
        try:
            payload = parse_payload_(raw, self.headers.get('Content-Type', ''))
            cfg = load_config_()

            local_row_index = append_local_row_(payload)
            google_saved = push_google_(payload, cfg)

            self._json(200, {
                'ok': True,
                'local_saved': True,
                'google_saved': google_saved,
            })
        except PermissionError:
            self._json(423, {'ok': False, 'error': 'EXCEL_LOCKED'})
        except GoogleWriteError as exc:
            # Rollback local para no dejar desincronizado si Google falla.
            if local_row_index is not None:
                try:
                    rollback_local_row_(local_row_index)
                except Exception:
                    pass
            self._json(502, {'ok': False, 'error': str(exc)})
        except Exception as exc:
            self._json(500, {'ok': False, 'error': str(exc)})

    def log_message(self, fmt, *args):
        return


if __name__ == '__main__':
    ensure_workbook_()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    safe_print_(f'API local iniciada en http://{HOST}:{PORT}/api/aprobaciones')
    safe_print_(f'Archivo Excel: {XLSX_FILE}')
    safe_print_(f'Config: {CONFIG_FILE}')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()







