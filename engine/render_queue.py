"""Overnight render queue: JSON-backed list of episode jobs.

Queue file: output/render_queue.json. Writes are atomic and serialized.
A job left in "running" by a crashed process is reset to "pending" on
the next run, so the queue is safe to resume without losing jobs added
concurrently while a render is in progress.
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path

_QUEUE_LOCK = threading.RLock()


def _queue_path(base_dir) -> Path:
    return Path(base_dir) / "output" / "render_queue.json"


def _load(base_dir) -> list[dict]:
    path = _queue_path(base_dir)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save(base_dir, jobs: list[dict]) -> None:
    path = _queue_path(base_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        for attempt in range(5):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (attempt + 1))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _update_job(base_dir, job_id: str, **updates) -> dict | None:
    """Atomically reload queue, update a single job by id, and persist."""
    with _QUEUE_LOCK:
        jobs = _load(base_dir)
        target = None
        for job in jobs:
            if job.get("id") == job_id:
                job.update(updates)
                target = dict(job)
                break
        if target is not None:
            _save(base_dir, jobs)
        return target


def _claim_next_pending(base_dir) -> dict | None:
    """Atomically find the first pending job, mark it running, and return a copy."""
    with _QUEUE_LOCK:
        jobs = _load(base_dir)
        for job in jobs:
            if job.get("status") == "pending":
                job["status"] = "running"
                job["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                _save(base_dir, jobs)
                return dict(job)
        return None


def add_job(base_dir, job: dict) -> dict:
    """Append a job {topic, project_name, script?, voice_engine?, ...}."""
    if not str(job.get("topic") or "").strip():
        raise ValueError("add_job: job needs a topic")
    if not str(job.get("project_name") or "").strip():
        raise ValueError("add_job: job needs a project_name")
    entry = {
        "id": uuid.uuid4().hex[:12],
        "status": "pending",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "error": "",
        "result": None,
        **{
            k: job[k]
            for k in (
                "topic",
                "project_name",
                "script",
                "voice_engine",
                "render",
                "make_shorts",
                "bg_theme",
            )
            if k in job
        },
    }
    with _QUEUE_LOCK:
        jobs = _load(base_dir)
        jobs.append(entry)
        _save(base_dir, jobs)
    return entry


def list_jobs(base_dir) -> list[dict]:
    with _QUEUE_LOCK:
        return _load(base_dir)


def run_all(base_dir, progress_cb=None) -> list[dict]:
    """Run every pending job through pipeline.run_episode, in order.

    Returns the updated job list. One job's failure never stops the rest,
    and jobs added mid-run are preserved and executed.
    """
    from engine.pipeline import run_episode

    log = progress_cb or (lambda msg: print(f"[Queue] {msg}"))

    # Crash recovery: reset any jobs left in "running" by a dead process.
    with _QUEUE_LOCK:
        jobs = _load(base_dir)
        changed = False
        for job in jobs:
            if job.get("status") == "running":
                job["status"] = "pending"
                changed = True
        if changed:
            _save(base_dir, jobs)

    while True:
        job = _claim_next_pending(base_dir)
        if job is None:
            break

        job_id = job["id"]
        log(f"Running {job['project_name']}: {job['topic']}")
        try:
            result = run_episode(
                base_dir,
                job["topic"],
                job["project_name"],
                script=job.get("script", ""),
                render=job.get("render", True),
                make_shorts=job.get("make_shorts", True),
                voice_engine=job.get("voice_engine", "kokoro"),
                bg_theme=job.get("bg_theme", "cosmic"),
                progress_cb=progress_cb,
            )
            compact_result = {
                k: result.get(k) for k in ("clips_count", "video", "short", "errors")
            }
            status = (
                "done"
                if result.get("video") or not job.get("render", True)
                else "failed"
            )
            error_str = "; ".join(result.get("errors") or [])
            _update_job(
                base_dir,
                job_id,
                result=compact_result,
                status=status,
                error=error_str,
                finished_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
            )
        except Exception as exc:
            log(f"Job {job['project_name']} failed: {exc}")
            _update_job(
                base_dir,
                job_id,
                status="failed",
                error=str(exc),
                finished_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
            )

    return list_jobs(base_dir)