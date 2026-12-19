"""AstroLab pipeline CLI.

Examples:
  python pipeline_cli.py episode "Why time stops at a black hole" --project black_hole_time
  python pipeline_cli.py queue-add "Dark matter" --project dark_matter
  python pipeline_cli.py queue-run
  python pipeline_cli.py short output/black_hole_time/full_video.mp4 --start 12 --hook "TIME STOPS?"
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="AstroLab episode pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ep = sub.add_parser("episode", help="Run one episode end to end")
    p_ep.add_argument("topic")
    p_ep.add_argument("--project", required=True)
    p_ep.add_argument("--script", default="", help="Raw script text (optional)")
    p_ep.add_argument("--voice", default="kokoro")
    p_ep.add_argument("--theme", default="cosmic", choices=["cosmic", "paper"],
                      help="Background theme: cosmic (dark) or paper (warm)")
    p_ep.add_argument("--no-render", action="store_true")
    p_ep.add_argument("--no-shorts", action="store_true")

    p_sb = sub.add_parser("storyboard", help="Render a ready-made storyboard JSON")
    p_sb.add_argument("file", help="Path to storyboard .json (list of clips)")
    p_sb.add_argument("--project", required=True)
    p_sb.add_argument("--title", default="")
    p_sb.add_argument("--voice", default="kokoro")
    p_sb.add_argument("--theme", default="cosmic", choices=["cosmic", "paper"],
                      help="Background theme: cosmic (dark) or paper (warm)")
    p_sb.add_argument("--no-render", action="store_true")
    p_sb.add_argument("--no-shorts", action="store_true")

    p_add = sub.add_parser("queue-add", help="Add an episode to the render queue")
    p_add.add_argument("topic")
    p_add.add_argument("--project", required=True)
    p_add.add_argument("--voice", default="kokoro")
    p_add.add_argument("--theme", default="cosmic", choices=["cosmic", "paper"],
                      help="Background theme: cosmic (dark) or paper (warm)")

    sub.add_parser("queue-run", help="Run all pending queue jobs")
    sub.add_parser("queue-list", help="List queue jobs")

    p_short = sub.add_parser("short", help="Cut a 9:16 short from a video")
    p_short.add_argument("video")
    p_short.add_argument("--out", default="")
    p_short.add_argument("--start", type=float, default=0.0)
    p_short.add_argument("--duration", type=float, default=40.0)
    p_short.add_argument("--hook", default="")

    args = parser.parse_args()

    if args.cmd == "episode":
        from engine.pipeline import run_episode
        result = run_episode(BASE_DIR, args.topic, args.project,
                             script=args.script, render=not args.no_render,
                             make_shorts=not args.no_shorts,
                             voice_engine=args.voice, bg_theme=args.theme)
        print(json.dumps({k: result[k] for k in
                          ("clips_count", "video", "short", "errors")},
                         indent=2, ensure_ascii=False))
    elif args.cmd == "storyboard":
        from engine.pipeline import render_storyboard
        result = render_storyboard(BASE_DIR, args.file, args.project,
                                   title=args.title,
                                   render=not args.no_render,
                                   make_shorts=not args.no_shorts,
                                   voice_engine=args.voice, bg_theme=args.theme)
        print(json.dumps({k: result[k] for k in
                          ("clips_count", "video", "short", "errors")},
                         indent=2, ensure_ascii=False))
    elif args.cmd == "queue-add":
        from engine.render_queue import add_job
        job = add_job(BASE_DIR, {"topic": args.topic,
                                 "project_name": args.project,
                                 "voice_engine": args.voice,
                                 "bg_theme": args.theme})
        print(f"Queued {job['id']}: {job['project_name']}")
    elif args.cmd == "queue-run":
        from engine.render_queue import run_all
        for job in run_all(BASE_DIR):
            print(f"{job['status']:8} {job['project_name']}  {job.get('error', '')}")
    elif args.cmd == "queue-list":
        from engine.render_queue import list_jobs
        for job in list_jobs(BASE_DIR):
            print(f"{job['status']:8} {job['project_name']}  {job['topic']}")
    elif args.cmd == "short":
        from engine.shorts import make_short
        out = args.out or str(Path(args.video).with_name("short_9x16.mp4"))
        print(make_short(BASE_DIR, args.video, out, start=args.start,
                         duration=args.duration, hook_text=args.hook))


if __name__ == "__main__":
    main()
