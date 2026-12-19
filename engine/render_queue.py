"""Overnight render queue: JSON-backed list of episode jobs.

Queue file: output/render_queue.json. Writes are atomic. A job left in
"running" by a crashed process is reset to "pending" on the next run,
so the queue is safe to resume.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path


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
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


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
        **{k: job[k] for k in
           ("topic", "project_name", "script", "voice_engine",
            "render", "make_shorts", "bg_theme") if k in job},
    }
    jobs = _load(base_dir)
    jobs.append(entry)
    _save(base_dir, jobs)
    return entry


def list_jobs(base_dir) -> list[dict]:
    return _load(base_dir)


def run_all(base_dir, progress_cb=None) -> list[dict]:
    """Run every pending job through pipeline.run_episode, in order.

    Returns the updated job list. One job's failure never stops the rest.
    """
    from engine.pipeline import run_episode

    log = progress_cb or (lambda msg: print(f"[Queue] {msg}"))
    jobs = _load(base_dir)
    # Crash recovery: a previous process died mid-job.
    for job in jobs:
        if job.get("status") == "running":
            job["status"] = "pending"
    _save(base_dir, jobs)

    for job in jobs:
        if job.get("status") != "pending":
            continue
        job["status"] = "running"
        job["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        _save(base_dir, jobs)
        log(f"Running {job['project_name']}: {job['topic']}")
        try:
            result = run_episode(
                base_dir, job["topic"], job["project_name"],
                script=job.get("script", ""),
                render=job.get("render", True),
                make_shorts=job.get("make_shorts", True),
                voice_engine=job.get("voice_engine", "kokoro"),
                bg_theme=job.get("bg_theme", "cosmic"),
                progress_cb=progress_cb,
            )
            job["result"] = {k: result.get(k) for k in
                             ("clips_count", "video", "short", "errors")}
            job["status"] = "done" if result.get("video") or not job.get("render", True) else "failed"
            job["error"] = "; ".join(result.get("errors") or [])
        except Exception as exc:
            job["status"] = "failed"
            job["error"] = str(exc)
            log(f"Job {job['project_name']} failed: {exc}")
        job["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        _save(base_dir, jobs)
    return jobs
