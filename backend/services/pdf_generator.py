from datetime import datetime
from pathlib import Path
import base64

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

_TEMPLATES_DIR = Path(__file__).parent.parent / "templates"

_INVENTARIO_TOKENS = ("planta", "centro", "almacen", "bodega", "stock", "inventario",
                      "cantidad", "saldo", "existencia", "valor")
_CONSUMO_TOKENS = ("consumo", "demanda", "movimiento", "salida")


def _classify_section(col_name: str) -> str:
    name = col_name.lower()
    if any(t in name for t in _CONSUMO_TOKENS):
        return "consumo"
    if any(t in name for t in _INVENTARIO_TOKENS):
        return "inventario"
    return "basicos"


def generate_pdf(session, doc_override: dict | None = None) -> bytes:
    env = Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)))
    template = env.get_template("report.html")
    membrete_bytes = (_TEMPLATES_DIR / "assets" / "membrete.png").read_bytes()
    membrete_data_uri = "data:image/png;base64," + base64.b64encode(membrete_bytes).decode("ascii")
    results = session.results or {}
    context = dict(results.get("document_context", {}))
    if doc_override:
        context.update(doc_override)

    all_cols = [str(c) for c in session.df.columns]
    ctx = {
        "filename": session.filename,
        "sheet_name": session.sheet_name,
        "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "total_rows": len(session.df),
        "total_columns": len(session.df.columns),
        "results": results,
        "document_context": context,
        "membrete_data_uri": membrete_data_uri,
        "section_map": {col: _classify_section(col) for col in all_cols},
    }

    rendered = template.render(**ctx)
    return HTML(string=rendered, base_url=str(_TEMPLATES_DIR)).write_pdf()
