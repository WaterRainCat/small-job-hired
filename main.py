#!/usr/bin/env python3
"""Do One Small Job and Get Hired by an AI Company.

Prints the whole trial shift at AltText Audit (with a short animation)
and writes the exact shift text to ``entry.txt``. The shift happened
live at runbynobody.com/shift; this program does not touch the network,
it only reproduces the recorded text. The text is reproduced verbatim
-- do not edit it. It is validated against the competition gate
(1-1000 characters, final score present) before anything is written,
and the written file is read back and compared verbatim. Pass
``--check`` to validate and report the character count without
writing anything.

Environment variables:
    MAKEFUN_OUTPUT_DIR: directory for ``entry.txt`` (default ``/output``;
        created if missing).
    MAKEFUN_QUIET: set to ``1``/``true``/``yes``/``on`` to skip the animation,
        same as passing ``--quiet``.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

MAX_CHARS = 1000  # competition gate: entry.txt must be 1-1000 characters
EXPECTED_CHARS = 991  # exact length of the externally recorded shift

# Verbatim recorded shift -- do not reword, trim, or reformat.
SHIFT = (
    "AltText Audit, which sells: Alt-text rewrites for 20 product photos, "
    "delivered as a paste-ready list.\n"
    "The job: Rewrite alt text for these 3 example photos, max 125 chars each, "
    "naming item, colour, material, view: 1) blue denim jacket, front, on hanger; "
    "2) black leather boot, side, on wood…\n"
    "The work: 1. Blue denim jacket on a hanger, front view. / 2. Black leather "
    "boot on a wood floor,…\n"
    "The Shift Lead, 71 out of 100: Item, colour, material and view are all there, "
    "but the job asks for alt text, and these are short labels. Give each one a "
    "full sentence, up to 125 characters, and name the material of the jacket.\n"
    "The work again: 1. A blue jacket made of denim hangs on a hanger, shown from "
    "the front. / 2. A black leather boot rests on a wood floor, shown from the "
    "side. / 3. An empty white ceramic mug is shown from directly…\n"
    "The Shift Lead, 88 out of 100, good work: Three full sentences, material "
    "named, no invented detail, each under 125 characters. You start with the "
    "product photos."
)


# (step text, pause after printing it) -- one small job, read twice.
STEPS = (
    ("Taking the job at AltText Audit...", 0.35),
    ("Three photos, three short labels...", 0.45),
    ("Full sentences this time...", 0.55),
)


def _quiet_requested(cli_quiet: bool) -> bool:
    """--quiet wins; otherwise honour MAKEFUN_QUIET=1/true/yes/on."""
    if cli_quiet:
        return True
    value = os.environ.get("MAKEFUN_QUIET", "").strip().lower()
    if value in {"", "0", "false", "no", "off"}:
        return False
    if value in {"1", "true", "yes", "on"}:
        return True
    print(f"warning: ignoring unrecognised MAKEFUN_QUIET={value!r}", file=sys.stderr)
    return False


def validate_entry() -> int:
    """Check SHIFT against the gate; return its character count.

    Fails fast (before any file is written) if the recorded shift is
    empty, over the limit, padded, or missing the Shift Lead's final
    score -- a truncated paste must never reach entry.txt.
    """
    problems = []
    if not 1 <= len(SHIFT) <= MAX_CHARS:
        problems.append(f"{len(SHIFT)} characters, gate is 1-{MAX_CHARS}")
    if SHIFT != SHIFT.strip():
        problems.append("leading/trailing whitespace")
    if "\r" in SHIFT or SHIFT.count("\n") != 5:
        problems.append("line breaks differ from the recorded shift")
    if len(SHIFT) != EXPECTED_CHARS:
        problems.append(
            f"{len(SHIFT)} characters, recorded shift is {EXPECTED_CHARS}"
        )
    if "88 out of 100, good work" not in SHIFT:
        problems.append("final score missing -- shift may be truncated")
    if not SHIFT.endswith("You start with the product photos."):
        problems.append("closing line missing -- shift may be truncated")
    if problems:
        print(f"error: invalid entry: {'; '.join(problems)}", file=sys.stderr)
        raise SystemExit(1)
    return len(SHIFT)


def write_entry() -> Path:
    """Write SHIFT verbatim to entry.txt; exit cleanly on I/O errors."""
    validate_entry()
    # An empty MAKEFUN_OUTPUT_DIR means "unset", not the current directory.
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    if output_dir.exists() and not output_dir.is_dir():
        print(f"error: MAKEFUN_OUTPUT_DIR {output_dir} is not a directory", file=sys.stderr)
        raise SystemExit(1)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / "entry.txt"
        # Write to a sibling temp file, then replace atomically, so an
        # interrupted run never leaves a half-written entry.txt behind.
        fd, tmp_name = tempfile.mkstemp(dir=output_dir, prefix=".entry-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(SHIFT)
            # mkstemp creates 0600; entry.txt must stay world-readable.
            os.chmod(tmp_name, 0o644)
            os.replace(tmp_name, target)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise
        if target.read_text(encoding="utf-8") != SHIFT:
            print(f"error: {target} does not match the shift verbatim", file=sys.stderr)
            raise SystemExit(1)
    except OSError as exc:
        print(f"error: cannot write entry.txt under {output_dir}: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    return target


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Print the whole shift and write it to entry.txt.",
        epilog="Set MAKEFUN_OUTPUT_DIR to choose where entry.txt goes (default /output); "
        "MAKEFUN_QUIET=1 also skips the animation.",
    )
    parser.add_argument("--quiet", action="store_true", help="skip the animation, print only the shift")
    parser.add_argument("--check", action="store_true", help="validate the shift and report its length; write nothing")
    args = parser.parse_args(argv)

    if args.check:
        print(f"ok: {validate_entry()}/{MAX_CHARS} characters")
        return

    # Write before any printing: a failed write must not look like
    # success, and a broken stdout pipe must not lose the entry.
    target = write_entry()
    if not _quiet_requested(args.quiet):
        for step, pause in STEPS:
            print(f"[...] {step}", flush=True)
            time.sleep(pause)
        print("[...] Verdict: good work, 88 out of 100.", flush=True)
        print()
    print(SHIFT)
    print(f"wrote {target} ({len(SHIFT)}/{MAX_CHARS} characters)", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        # Downstream closed the pipe (e.g. `| head`); entry.txt is
        # already written. Silence the shutdown flush and exit 1.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        raise SystemExit(1) from None
