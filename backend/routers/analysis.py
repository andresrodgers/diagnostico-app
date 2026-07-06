from fastapi import APIRouter, BackgroundTasks, HTTPException

from models.schemas import AnalyzeRequest, AnalyzeResponse, JobStatus, RawMetrics
from services import session_store
from services.analysis_catalog import get_analysis_item
from services.analyzers import (
    catalog_segmentation,
    classification,
    classification_structure,
    code_composition,
    completeness,
    distribution,
    duplicates_exact,
    duplicates_fuzzy,
    duplicates_token,
    enrichment_score,
    information_sufficiency,
    language_detector,
    stock_ranking,
    taxonomy_consistency,
    text_quality,
    uom_analyzer,
    value_standardization,
)
from services.report_builder import build_session_results

router = APIRouter()

ANALYZER_MAP = {
    "completeness": completeness.run,
    "exact_duplicates": duplicates_exact.run,
    "fuzzy_duplicates": duplicates_fuzzy.run,
    "token_duplicates": duplicates_token.run,
    "distribution": distribution.run,
    "text_quality": text_quality.run,
    "language_detection": language_detector.run,
    "uom_standardization": uom_analyzer.run,
    "classification_validation": classification.run,
    "information_sufficiency": information_sufficiency.run,
    "taxonomy_consistency": taxonomy_consistency.run,
    "value_standardization": value_standardization.run,
    "classification_structure": classification_structure.run,
    "catalog_segmentation": catalog_segmentation.run,
    "code_composition": code_composition.run,
    "stock_ranking": stock_ranking.run,
}

RESULT_BUCKET_MAP = {
    "completeness": "completeness",
    "exact_duplicates": "exact_duplicates",
    "fuzzy_duplicates": "fuzzy_duplicates",
    "token_duplicates": "token_duplicates",
    "distribution": "distribution",
    "text_quality": "text_quality",
    "language_detection": "language",
    "uom_standardization": "uom",
    "classification_validation": "classification",
    "information_sufficiency": "information_sufficiency",
    "taxonomy_consistency": "taxonomy_consistency",
    "value_standardization": "value_standardization",
    "classification_structure": "classification_structure",
    "catalog_segmentation": "catalog_segmentation",
    "code_composition": "code_composition",
    "stock_ranking": "stock_ranking",
}


@router.post("/analyze", response_model=AnalyzeResponse)
def start_analysis(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    session = session_store.get_session(request.session_id)
    if not session:
        raise HTTPException(404, "Sesion no encontrada")

    job_id = session_store.create_job(request.session_id)
    background_tasks.add_task(_run_analysis, job_id, request)
    return AnalyzeResponse(job_id=job_id)



def _run_analysis(job_id: str, request: AnalyzeRequest) -> None:
    session = session_store.get_session(request.session_id)
    if not session:
        session_store.update_job(job_id, "error", 0.0, "Sesion no encontrada")
        return

    session_store.update_job(job_id, "running", 0.0)
    df = session.df
    raw = RawMetrics()

    selected_tasks = [
        (cfg.col_name, selection)
        for cfg in request.column_configs
        for selection in cfg.selected_analyses
        if selection.enabled
    ]
    total_tasks = len(selected_tasks)
    done = 0

    try:
        for cfg in request.column_configs:
            col = cfg.col_name
            if col not in df.columns:
                continue

            for selection in cfg.selected_analyses:
                if not selection.enabled:
                    continue

                analysis_name = selection.analysis_id
                analysis_item = get_analysis_item(analysis_name)
                if analysis_item and analysis_item.hidden:
                    done += 1
                    continue

                fn = ANALYZER_MAP.get(analysis_name)
                if fn is None:
                    done += 1
                    continue

                try:
                    result = fn(df, col, selection.params)
                    bucket = RESULT_BUCKET_MAP[analysis_name]
                    current_value = getattr(raw, bucket)
                    if bucket == "enrichment":
                        setattr(raw, bucket, result)
                    else:
                        current_value.append(result)
                except Exception as exc:
                    print(f"[analyzer] Error en {analysis_name}/{col}: {exc}")

                done += 1
                progress = round(done / max(total_tasks, 1), 2)
                session_store.update_job(job_id, "running", progress)

        # Enriquecimiento por fila: automático, no requiere selección del usuario
        analyzed_cols = [
            cfg.col_name for cfg in request.column_configs
            if any(sel.enabled for sel in cfg.selected_analyses) and cfg.col_name in df.columns
        ]
        if analyzed_cols:
            try:
                raw.enrichment = enrichment_score.run(df, "", {"selected_columns": analyzed_cols})
            except Exception as exc:
                print(f"[enrichment_score] Error automático: {exc}")

        session_results = build_session_results(
            session_id=request.session_id,
            df=df,
            document_context=request.document_context,
            raw=raw,
            selected_analysis_count=total_tasks,
            analyzed_columns=len([cfg for cfg in request.column_configs if any(sel.enabled for sel in cfg.selected_analyses)]),
        )
        session_store.update_session_results(request.session_id, session_results.model_dump())
        session_store.update_job(job_id, "done", 1.0)
    except Exception as exc:
        session_store.update_job(job_id, "error", 0.0, str(exc))


@router.get("/status/{job_id}", response_model=JobStatus)
def get_status(job_id: str):
    job = session_store.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job no encontrado")
    return JobStatus(
        job_id=job.job_id,
        status=job.status,
        progress=job.progress,
        error=job.error,
    )


@router.get("/results/{session_id}")
def get_results(session_id: str):
    session = session_store.get_session(session_id)
    if not session:
        raise HTTPException(404, "Sesion no encontrada")
    return session.results
