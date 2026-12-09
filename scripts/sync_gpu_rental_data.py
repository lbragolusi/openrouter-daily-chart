#!/usr/bin/env python3
"""Refresh the GPU CSV from SharePoint's synced workbook and optionally publish it."""

from __future__ import annotations

import argparse
import os
import subprocess
from datetime import datetime
from pathlib import Path

from update_gpu_rental_data import extract_rows, write_csv


REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = REPO_ROOT / "data" / "gpu_rental_prices.csv"
OUTPUT_GIT_PATH = "data/gpu_rental_prices.csv"
DEFAULT_WORKBOOK = (
    Path.home()
    / "Tenax Capital Ltd"
    / "S Drive Site - Documents"
    / "Analysis"
    / "Reports"
    / "Semiconductors"
    / "GPU Rental Prices.xlsm"
)
COMMIT_PREFIX = "Refresh GPU rental prices through "


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workbook",
        type=Path,
        default=Path(os.environ.get("GPU_RENTAL_WORKBOOK", DEFAULT_WORKBOOK)),
        help="Source workbook (defaults to the locally synced S Drive workbook)",
    )
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=2,
        help="Reject a workbook whose latest HC date is older than this (default: 2)",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Commit the refreshed CSV and push main, triggering GitHub Pages",
    )
    return parser.parse_args()


def run_git(*arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments],
        cwd=REPO_ROOT,
        check=check,
        text=True,
        capture_output=True,
    )


def ensure_clean_for_publish() -> None:
    result = run_git("status", "--porcelain", "--untracked-files=no")
    if result.stdout.strip():
        raise RuntimeError(
            "The repository has tracked changes. Refusing an unattended commit:\n"
            + result.stdout.strip()
        )


def refresh(workbook_path: Path, max_age_days: int) -> str:
    if max_age_days < 0:
        raise ValueError("--max-age-days cannot be negative.")
    workbook_path = workbook_path.expanduser().resolve()
    if not workbook_path.is_file():
        raise FileNotFoundError(f"GPU rental workbook was not found: {workbook_path}")

    records = extract_rows(workbook_path, "HC")
    latest = records[-1][0]
    today = datetime.now().astimezone().date()
    age_days = (today - latest).days
    if age_days < 0:
        raise ValueError(f"GPU rental workbook contains a future date: {latest}.")
    if age_days > max_age_days:
        raise ValueError(
            f"GPU rental workbook is stale: latest HC date is {latest} "
            f"({age_days} days old; maximum allowed is {max_age_days})."
        )

    write_csv(OUTPUT_PATH, records)
    print(
        f"Refreshed {len(records)} GPU rental-price rows from {records[0][0]} "
        f"through {latest}."
    )
    return latest.isoformat()


def publish(latest: str) -> None:
    changed = run_git("diff", "--quiet", "--", OUTPUT_GIT_PATH, check=False)
    if changed.returncode not in (0, 1):
        raise RuntimeError(changed.stderr.strip() or "git diff failed")
    if changed.returncode == 1:
        run_git("add", "--", OUTPUT_GIT_PATH)
        commit = run_git(
            "commit",
            "--only",
            "-m",
            f"{COMMIT_PREFIX}{latest}",
            "--",
            OUTPUT_GIT_PATH,
        )
        print(commit.stdout.strip())
    else:
        print("GPU rental-price CSV is already current.")

    ahead = run_git("log", "--format=%s", "@{upstream}..HEAD")
    pending_subjects = [line for line in ahead.stdout.splitlines() if line.strip()]
    if pending_subjects and any(
        not subject.startswith(COMMIT_PREFIX) for subject in pending_subjects
    ):
        raise RuntimeError(
            "Refusing to push unrelated local commits:\n" + "\n".join(pending_subjects)
        )
    if pending_subjects:
        pushed = run_git("push", "origin", "HEAD:main")
        print((pushed.stdout or pushed.stderr).strip())
    else:
        print("No GPU refresh commit needs to be pushed.")


def main() -> int:
    args = parse_args()
    try:
        if args.push:
            ensure_clean_for_publish()
            pulled = run_git("pull", "--ff-only", "origin", "main")
            if pulled.stdout.strip():
                print(pulled.stdout.strip())
        latest = refresh(args.workbook, args.max_age_days)
        if args.push:
            publish(latest)
        return 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
