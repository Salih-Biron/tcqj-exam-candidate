#!/usr/bin/env python3
"""Record decisions of the pinned MASt3R optimizer's confidence gate."""

import argparse
import json
from pathlib import Path
import runpy
import sys


def inspect_gate(project, config, overrides):
    entry = project / "scripts/run_reconstruction.py"
    optimizer = project / "vendor/mast3r/mast3r/cloud_opt/sparse_ga.py"
    records = []

    def trace_calls(frame, event, _arg):
        if event != "call" or frame.f_code.co_name != "matching_check":
            return None
        if Path(frame.f_code.co_filename).resolve() != optimizer:
            return None
        outer = frame.f_back
        if outer.f_code.co_name != "sparse_scene_optimizer":
            raise RuntimeError("Unexpected optimizer call site")
        index = outer.f_locals["s"]
        images = outer.f_locals["imgs"]
        threshold = float(outer.f_locals["matching_conf_thr"])
        pair = [Path(images[i]).name for i in (index.img1, index.img2)]
        frame.f_trace_lines = False

        def trace_return(frame, event, result):
            if event == "return" and result is not None:
                values = frame.f_locals["x"]
                records.append({
                    "pair": pair,
                    "confidence_count": values.numel(),
                    "max_confidence": float(values.detach().max().item()),
                    "threshold": threshold,
                    "branch": "matching" if bool(result.item()) else "dust3r_regression",
                })
            return trace_return

        return trace_return

    argv = [str(entry), "--config", str(config)]
    for override in overrides:
        argv.extend(("--set", override))
    old_argv = sys.argv
    previous_trace = sys.gettrace()
    sys.argv = argv
    sys.settrace(trace_calls)
    try:
        try:
            runpy.run_path(str(entry), run_name="__main__")
        except SystemExit as exit_status:
            if exit_status.code not in (0, None):
                raise
    finally:
        sys.settrace(previous_trace)
        sys.argv = old_argv
    if not records:
        raise RuntimeError("No optimizer gate decisions were observed")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--set", action="append", default=[], dest="overrides")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    if args.out.exists():
        parser.error(f"Output already exists: {args.out}")
    rows = inspect_gate(project, args.config, args.overrides)
    with args.out.open("x", encoding="utf-8") as output:
        json.dump({"decisions": rows}, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")
    print(f"Recorded {len(rows)} optimizer confidence decisions in {args.out}")


if __name__ == "__main__":
    main()
