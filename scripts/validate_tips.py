import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
TIPS_PATH = REPO_ROOT / "tips.json"

sys.path.insert(0, str(SCRIPT_DIR))
from post_tip import build_payload  # noqa: E402

REQUIRED_FIELDS = ("topic", "difficulty", "title", "prompt", "code", "answerTitle", "answerBody")
OPTIONAL_FIELDS = ("docTitle", "docUrl")
ALLOWED_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)
DIFFICULTIES = ("Beginner+", "Intermediate", "Advanced")

# Teams Workflows webhook payload cap (~28 KB)
MAX_PAYLOAD_BYTES = 28 * 1024
WARN_PAYLOAD_BYTES = 24 * 1024

# Mobile readability soft limits (warnings only)
MAX_CODE_LINES = 18
MAX_CODE_LINE_LEN = 88

IS_CI = os.environ.get("GITHUB_ACTIONS") == "true"


def emit(level: str, message: str, tip_ref: str = "") -> None:
    prefix = f"[{tip_ref}] " if tip_ref else ""
    if IS_CI:
        title = f",title={tip_ref}" if tip_ref else ""
        print(f"::{level} file=tips.json{title}::{prefix}{message}")
    else:
        stream = sys.stderr if level == "error" else sys.stdout
        print(f"{level.upper()}: {prefix}{message}", file=stream)


def is_valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def write_summary(total: int, max_bytes: int, errors: int, warnings: int) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    status = "Passed" if errors == 0 else "Failed"
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(
            f"### `tips.json` Validation: {status}\n\n"
            f"| Metric | Value |\n"
            f"|---|---|\n"
            f"| Tips checked | {total} |\n"
            f"| Largest rendered card | {max_bytes:,} / {MAX_PAYLOAD_BYTES:,} bytes ({max_bytes / 1024:.1f} KB) |\n"
            f"| Errors | {errors} |\n"
            f"| Warnings | {warnings} |\n"
        )


def main() -> int:
    if not TIPS_PATH.exists():
        emit("error", f"Missing {TIPS_PATH.name} at repository root.")
        return 1

    try:
        raw = TIPS_PATH.read_text(encoding="utf-8")
        tips = json.loads(raw)
    except json.JSONDecodeError as exc:
        if IS_CI:
            print(f"::error file=tips.json,line={exc.lineno},col={exc.colno}::Invalid JSON syntax: {exc.msg}")
        else:
            print(f"ERROR: Invalid JSON at line {exc.lineno}, col {exc.colno}: {exc.msg}", file=sys.stderr)
        return 1

    if not isinstance(tips, list) or len(tips) == 0:
        emit("error", "Root element must be a non-empty JSON array.")
        return 1

    error_count = 0
    warning_count = 0
    max_payload_bytes = 0
    seen_titles: dict[str, int] = {}

    for idx, tip in enumerate(tips):
        ref = f"Tip #{idx}"
        if not isinstance(tip, dict):
            emit("error", "Entry must be a JSON object.", ref)
            error_count += 1
            continue

        title_preview = tip.get("title")
        if isinstance(title_preview, str) and title_preview.strip():
            ref = f"Tip #{idx} ({title_preview.strip()[:40]})"

        unknown = sorted(set(tip.keys()) - ALLOWED_FIELDS)
        if unknown:
            emit("error", f"Unknown field(s): {', '.join(unknown)}.", ref)
            error_count += 1

        schema_ok = True
        for field in REQUIRED_FIELDS:
            val = tip.get(field)
            if not isinstance(val, str) or not val.strip():
                emit("error", f"Field '{field}' must be a non-empty string.", ref)
                error_count += 1
                schema_ok = False
            elif field == "difficulty" and val not in DIFFICULTIES:
                emit("error", f"Field 'difficulty' must be one of: {', '.join(DIFFICULTIES)}.", ref)
                error_count += 1
                schema_ok = False

        doc_url = tip.get("docUrl")
        doc_title = tip.get("docTitle")

        if doc_url is not None:
            if not isinstance(doc_url, str) or not is_valid_url(doc_url.strip()):
                emit("error", "Field 'docUrl' must be a valid http(s) URL.", ref)
                error_count += 1
                schema_ok = False

        if doc_title is not None:
            if not isinstance(doc_title, str) or not doc_title.strip():
                emit("error", "Field 'docTitle' must be a non-empty string when provided.", ref)
                error_count += 1
            elif not doc_url:
                emit("warning", "Field 'docTitle' is set without 'docUrl' and will be ignored.", ref)
                warning_count += 1

        if isinstance(title_preview, str) and title_preview.strip():
            normalized = title_preview.strip().lower()
            if normalized in seen_titles:
                emit("error", f"Duplicate title (already used at Tip #{seen_titles[normalized]}).", ref)
                error_count += 1
            else:
                seen_titles[normalized] = idx

        if schema_ok:
            payload_bytes = len(json.dumps(build_payload(tip)).encode("utf-8"))
            max_payload_bytes = max(max_payload_bytes, payload_bytes)
            if payload_bytes > MAX_PAYLOAD_BYTES:
                emit(
                    "error",
                    f"Rendered Adaptive Card is {payload_bytes:,} bytes (limit is {MAX_PAYLOAD_BYTES:,} bytes).",
                    ref,
                )
                error_count += 1
            elif payload_bytes > WARN_PAYLOAD_BYTES:
                emit(
                    "warning",
                    f"Rendered Adaptive Card is {payload_bytes:,} bytes — approaching the 28 KB Teams limit.",
                    ref,
                )
                warning_count += 1

            lines = tip["code"].splitlines()
            if len(lines) > MAX_CODE_LINES:
                emit(
                    "warning",
                    f"Code snippet has {len(lines)} lines (recommended max {MAX_CODE_LINES} for 2-min reads).",
                    ref,
                )
                warning_count += 1

            longest_line = max((len(line) for line in lines), default=0)
            if longest_line > MAX_CODE_LINE_LEN:
                emit(
                    "warning",
                    f"Longest code line is {longest_line} chars; may wrap awkwardly on Teams Mobile.",
                    ref,
                )
                warning_count += 1

    write_summary(len(tips), max_payload_bytes, error_count, warning_count)

    if error_count:
        print(f"\nValidation failed: {error_count} error(s), {warning_count} warning(s).")
        return 1

    print(
        f"Validation passed: {len(tips)} tip(s) OK "
        f"(largest card: {max_payload_bytes / 1024:.1f} KB, {warning_count} warning(s))."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
