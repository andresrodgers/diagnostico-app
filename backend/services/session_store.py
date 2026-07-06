import uuid
from dataclasses import dataclass, field
from typing import Any
import pandas as pd


@dataclass
class Session:
    session_id: str
    df: pd.DataFrame
    raw_bytes: bytes = field(default=b"", repr=False)
    filename: str = ""
    sheet_name: str = ""
    all_sheets: list[str] = field(default_factory=list)
    results: dict[str, Any] = field(default_factory=dict)


@dataclass
class Job:
    job_id: str
    session_id: str
    status: str = "pending"    # pending | running | done | error
    progress: float = 0.0
    error: str | None = None


_sessions: dict[str, Session] = {}
_jobs: dict[str, Job] = {}


# ── Sessions ─────────────────────────────────────────────────────────────────

def create_session(
    df: pd.DataFrame,
    raw_bytes: bytes,
    filename: str,
    sheet_name: str,
    all_sheets: list[str],
) -> str:
    sid = str(uuid.uuid4())
    _sessions[sid] = Session(
        session_id=sid,
        df=df,
        raw_bytes=raw_bytes,
        filename=filename,
        sheet_name=sheet_name,
        all_sheets=all_sheets,
    )
    return sid


def get_session(sid: str) -> Session | None:
    return _sessions.get(sid)


def update_session_df(sid: str, df: pd.DataFrame, sheet_name: str) -> None:
    s = _sessions.get(sid)
    if s:
        s.df = df
        s.sheet_name = sheet_name


def update_session_results(sid: str, results: dict[str, Any]) -> None:
    s = _sessions.get(sid)
    if s:
        s.results = results


# ── Jobs ──────────────────────────────────────────────────────────────────────

def create_job(session_id: str) -> str:
    jid = str(uuid.uuid4())
    _jobs[jid] = Job(job_id=jid, session_id=session_id)
    return jid


def get_job(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def update_job(
    job_id: str,
    status: str,
    progress: float,
    error: str | None = None,
) -> None:
    j = _jobs.get(job_id)
    if j:
        j.status = status
        j.progress = progress
        j.error = error
