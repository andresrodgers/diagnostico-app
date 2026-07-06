from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse

from models.schemas import UploadResponse
from services import session_store
from services.file_loader import get_sheets, load_sheet, get_preview

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """Sube un archivo Excel, crea sesión, retorna hojas detectadas y preview."""
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(400, "Solo se aceptan archivos Excel (.xlsx, .xls)")

    content = await file.read()

    try:
        sheets = get_sheets(content)
    except Exception as e:
        raise HTTPException(400, f"No se pudo leer el archivo Excel: {e}")

    if not sheets:
        raise HTTPException(400, "El archivo no contiene hojas de datos.")

    first_sheet = sheets[0]
    df = load_sheet(content, first_sheet)

    session_id = session_store.create_session(
        df=df,
        raw_bytes=content,
        filename=file.filename,
        sheet_name=first_sheet,
        all_sheets=sheets,
    )

    return UploadResponse(
        session_id=session_id,
        sheets=sheets,
        row_count=len(df),
        col_count=len(df.columns),
        preview_rows=get_preview(df, 10),
    )


@router.post("/upload/{session_id}/sheet")
async def select_sheet(session_id: str, sheet_name: str):
    """Recarga el DataFrame con una hoja diferente del mismo archivo."""
    session = session_store.get_session(session_id)
    if not session:
        raise HTTPException(404, "Sesión no encontrada")

    if sheet_name not in session.all_sheets:
        raise HTTPException(400, f"Hoja '{sheet_name}' no existe en el archivo")

    df = load_sheet(session.raw_bytes, sheet_name)
    session_store.update_session_df(session_id, df, sheet_name)

    return {
        "session_id": session_id,
        "sheet_name": sheet_name,
        "row_count": len(df),
        "col_count": len(df.columns),
        "preview_rows": get_preview(df, 10),
    }
