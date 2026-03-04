#!/usr/bin/env python3
"""Cross-platform commit workflow with UTF-8 safety."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

PREFIX_PATTERN = re.compile(
    r"^(feat|fix|docs|chore|refactor|test|style|perf|build|ci|revert)(\([^)]+\))?: .+"
)
CHINESE_PATTERN = re.compile(r"[\u4e00-\u9fff]")
CODEX_TRAILER = "Co-authored-by: Codex <codex@users.noreply.github.com>"
BOM_ARTIFACT_PREFIXES = ("\ufeff", "ï»¿", "锘縛")


class WorkflowError(Exception):
    """Raised when commit workflow validation fails."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate commit message, normalize encoding, and commit."
    )
    parser.add_argument(
        "--message-file",
        required=True,
        help="Path to commit message file.",
    )
    parser.add_argument(
        "--codex-participated",
        choices=("yes", "no"),
        default="yes",
        help="Whether Codex participated and needs co-author trailer.",
    )
    parser.add_argument(
        "--amend",
        action="store_true",
        help="Use git commit --amend -F <message-file>.",
    )
    return parser.parse_args()


def read_utf8_message(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise WorkflowError(f"Failed to read commit message file: {exc}") from exc

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise WorkflowError(
            "Commit message file must be UTF-8 encoded (BOM allowed on input)."
        ) from exc

    return text.replace("\r\n", "\n").replace("\r", "\n")


def write_utf8_no_bom(path: Path, text: str) -> None:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    path.write_text(normalized, encoding="utf-8", newline="\n")


def strip_bom_artifact_prefix(subject: str) -> tuple[str, bool]:
    for marker in BOM_ARTIFACT_PREFIXES:
        if subject.startswith(marker):
            return subject[len(marker) :], True
    return subject, False


def validate_message(lines: list[str]) -> None:
    subject = lines[0] if lines else ""
    if not subject.strip():
        raise WorkflowError("Commit subject cannot be empty")

    if not PREFIX_PATTERN.match(subject):
        raise WorkflowError(
            "Commit subject must use prefix style, e.g. feat: ... / fix: ... / docs: ..."
        )

    body_text = "\n".join(lines[1:]) if len(lines) > 1 else ""
    if not body_text.strip():
        raise WorkflowError("Commit body is required")

    if not CHINESE_PATTERN.search(body_text):
        raise WorkflowError("Commit body must include Chinese content per AGENTS.md")


def run_git(args: list[str], capture_output: bool = False) -> subprocess.CompletedProcess[str]:
    if capture_output:
        return subprocess.run(
            args,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    return subprocess.run(args, check=False)


def normalize_message_file(path: Path, codex_participated: str) -> None:
    message_text = read_utf8_message(path)
    lines = message_text.split("\n")
    if not lines:
        lines = [""]

    cleaned_subject, _ = strip_bom_artifact_prefix(lines[0])
    lines[0] = cleaned_subject
    validate_message(lines)

    filtered_lines = [line for line in lines if line != CODEX_TRAILER]
    write_utf8_no_bom(path, "\n".join(filtered_lines))

    if codex_participated == "yes":
        trailer_result = run_git(
            [
                "git",
                "interpret-trailers",
                "--in-place",
                "--where",
                "end",
                "--if-exists",
                "doNothing",
                f"--trailer={CODEX_TRAILER}",
                str(path),
            ]
        )
        if trailer_result.returncode != 0:
            raise WorkflowError("Failed to append Codex co-author trailer")
        # Re-normalize in case platform tooling rewrites newline style.
        write_utf8_no_bom(path, read_utf8_message(path))


def has_bom_artifact(message: str) -> bool:
    first_line = message.splitlines()[0] if message.splitlines() else message
    return any(first_line.startswith(marker) for marker in BOM_ARTIFACT_PREFIXES)


def amend_if_needed(path: Path) -> int:
    log_result = run_git(["git", "log", "-1", "--pretty=%B"], capture_output=True)
    if log_result.returncode != 0:
        if log_result.stderr:
            print(log_result.stderr, file=sys.stderr, end="")
        return log_result.returncode

    latest_message = log_result.stdout
    if not has_bom_artifact(latest_message):
        return 0

    print(
        "Detected BOM artifact in latest commit message; auto-amending with normalized UTF-8.",
        file=sys.stderr,
    )
    write_utf8_no_bom(path, read_utf8_message(path))
    amend_result = run_git(["git", "commit", "--amend", "-F", str(path)])
    return amend_result.returncode


def main() -> int:
    args = parse_args()
    message_file = Path(args.message_file)

    if not message_file.is_file():
        print(f"Commit message file not found: {message_file}", file=sys.stderr)
        return 1

    try:
        normalize_message_file(message_file, args.codex_participated)
    except WorkflowError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Failed to write commit message file: {exc}", file=sys.stderr)
        return 1

    commit_cmd = ["git", "commit"]
    if args.amend:
        commit_cmd.append("--amend")
    commit_cmd.extend(["-F", str(message_file)])
    commit_result = run_git(commit_cmd)
    if commit_result.returncode != 0:
        return commit_result.returncode

    return amend_if_needed(message_file)


if __name__ == "__main__":
    sys.exit(main())
