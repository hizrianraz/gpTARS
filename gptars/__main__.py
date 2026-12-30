"""Run a synthetic Console 03 session or chat with the offline guide."""

import argparse
import json
import sys

from .demo import Demo, exercise


def chat(source, sink, selector=None):
    demo = Demo(selector=selector)
    if source.isatty():
        print("One line per turn. Begin with en or id. Ctrl-D to finish.", file=sink, flush=True)
    while line := source.readline(2049):
        if len(line) >= 2049:
            while line and not line.endswith("\n"):
                line = source.readline(2049)
            line = ""
        language, _, text = line.rstrip().partition(" ")
        if language not in ("en", "id") or not 0 < len(text) <= 2000:
            print("Expected en or id and a question of 1–2000 characters.", file=sink, flush=True)
            continue
        try:
            reply = demo.ask(language, text)
        except RuntimeError:
            # Discard the synthetic session and its consent. Never relaunch a
            # possibly blocked selector or reuse stale observations.
            demo = Demo()
            print("Turn cancelled. Topic memory and model selection are off.", file=sink, flush=True)
            continue
        print(reply["lang"], reply["text"], file=sink, flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--chat", action="store_true", help="read typed English or Indonesian turns")
    mode.add_argument("--trace", action="store_true", help="print synthetic Console 03 JSON Lines")
    parser.add_argument(
        "--local-selector",
        action="store_true",
        help="with --chat, optionally resolve ties using a model on 127.0.0.1:8081",
    )
    args = parser.parse_args(argv)
    if args.local_selector and not args.chat:
        parser.error("--local-selector requires --chat")
    if args.chat:
        selector = None
        if args.local_selector:
            from .selector import local_topic

            selector = local_topic
        chat(sys.stdin, sys.stdout, selector)
        return

    def show(row):
        if args.trace:
            print(json.dumps(row, separators=(",", ":")))
        else:
            view = row["view"]
            note = row["event"] if row["cancelled"] else view["reason"]
            print(f"{row['ms']:5} ms  {view['label']:10} {view['controller']:8} {note}")

    if not args.trace:
        print("MK1 / simulated time, controller status and audio")
    exercise(show)


if __name__ == "__main__":
    main()
