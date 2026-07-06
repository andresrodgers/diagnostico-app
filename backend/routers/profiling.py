from fastapi import APIRouter, HTTPException

from models.schemas import ProfilingResponse
from services import session_store
from services.analysis_catalog import get_analysis_catalog
from services.column_profiler import profile_dataframe
from services.file_loader import load_sheet

router = APIRouter()


@router.get("/analysis-catalog")
def analysis_catalog():
    return [item for item in get_analysis_catalog() if not item.hidden]


@router.post("/profile", response_model=ProfilingResponse)
def profile_session(session_id: str, sheet_name: str = ""):
    session = session_store.get_session(session_id)
    if not session:
        raise HTTPException(404, "Sesion no encontrada")

    if sheet_name and sheet_name != session.sheet_name:
        if sheet_name not in session.all_sheets:
            raise HTTPException(400, f"Hoja '{sheet_name}' no existe")
        df = load_sheet(session.raw_bytes, sheet_name)
        session_store.update_session_df(session_id, df, sheet_name)
    else:
        df = session.df
        sheet_name = session.sheet_name

    columns = profile_dataframe(df)

    return ProfilingResponse(
        session_id=session_id,
        sheet_name=sheet_name,
        total_rows=len(df),
        columns=columns,
    )
