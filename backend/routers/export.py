from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from services import session_store
from services.pdf_generator import generate_pdf

router = APIRouter()


@router.get("/export/pdf/{session_id}")
def export_pdf(
    session_id: str,
    client_name: str = Query(default=""),
    project_name: str = Query(default=""),
    source_system: str = Query(default=""),
    catalog_scope: str = Query(default=""),
    cut_off_date: str = Query(default=""),
):
    session = session_store.get_session(session_id)
    if not session:
        raise HTTPException(404, "Sesión no encontrada")

    if not session.results:
        raise HTTPException(400, "El análisis no ha sido completado aún")

    doc_override = {k: v for k, v in {
        "client_name": client_name,
        "project_name": project_name,
        "source_system": source_system,
        "catalog_scope": catalog_scope,
        "cut_off_date": cut_off_date,
    }.items() if v}

    try:
        pdf_bytes = generate_pdf(session, doc_override)
    except Exception as e:
        raise HTTPException(500, f"Error generando PDF: {e}")

    filename = session.filename.replace(".xlsx", "").replace(".xls", "")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="diagnostico_{filename}.pdf"'
        },
    )
