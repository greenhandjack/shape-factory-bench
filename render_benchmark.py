"""Paired, pixel-preserving measurement of the renderer's font cache."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import time


def measure(lesson, repeats=5, frames=8):
    os.environ["FACTORY_LESSON"] = lesson
    import render
    from session import Session
    cached = render.font
    uncached = cached.__wrapped__
    timings = {"cached": [], "uncached": []}
    hashes = set()
    try:
        # Alternate ordering to reduce disk/font warm-up and CPU drift effects.
        for repeat in range(repeats):
            for mode in (("uncached", "cached") if repeat % 2 == 0 else ("cached", "uncached")):
                render.font = cached if mode == "cached" else uncached
                session = Session()
                session.act({"op":"observe"})
                started = time.perf_counter()
                for _ in range(frames):
                    reply = session.act({"op":"observe"})
                timings[mode].append((time.perf_counter()-started)/frames)
                hashes.add(hashlib.sha256(reply["image"].encode("ascii")).hexdigest())
    finally:
        render.font = cached
    if len(hashes) != 1:
        raise ValueError("Font cache changed the rendered PNG")
    medians = {mode: statistics.median(values) for mode,values in timings.items()}
    return dict(lesson=lesson, repeats=repeats, frames_per_repeat=frames,
                median_seconds_per_frame=medians, samples=timings,
                speedup=medians["uncached"]/medians["cached"], png_sha256=next(iter(hashes)),
                identical_png=True, scope="Repeated static observations on this machine; excludes model/network time")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", default="shift-change")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--frames", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.repeats < 1 or args.frames < 1:
        parser.error("repeats and frames must be positive")
    text = json.dumps(measure(args.level,args.repeats,args.frames), ensure_ascii=False, indent=2)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text,"utf8")
    print(text)
