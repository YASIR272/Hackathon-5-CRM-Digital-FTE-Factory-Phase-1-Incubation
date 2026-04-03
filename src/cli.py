"""CLI entry point for the Customer Success Digital FTE pipeline.

Usage:
    python src/cli.py "How do I reset my password?"
    python src/cli.py --channel whatsapp --customer-id cust-001 "My files won't sync"
    python src/cli.py --message "I want to cancel" --channel email
    python src/cli.py --file data/test-messages/email/msg-001.json
    echo '{"customer_id":"c1","channel":"email","body":"help"}' | python src/cli.py --stdin

Exit codes: 0 = success, 1 = error
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Ensure project root is on sys.path so imports work when invoked as
# `python src/cli.py` from the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.pipeline_orchestrator import process_customer_message

# ---------------------------------------------------------------------------
# ANSI color helpers (stdlib only — no external deps)
# ---------------------------------------------------------------------------

# Disable color when output is piped or on dumb terminals
_COLOR = (
    hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    and os.environ.get("TERM") != "dumb"
    and "NO_COLOR" not in os.environ
)

def _c(code: str, text: str) -> str:
    """Wrap text in ANSI escape codes if color is enabled."""
    if not _COLOR:
        return text
    return f"\033[{code}m{text}\033[0m"

def _bold(t: str) -> str:      return _c("1", t)
def _green(t: str) -> str:     return _c("32", t)
def _yellow(t: str) -> str:    return _c("33", t)
def _red(t: str) -> str:       return _c("31", t)
def _cyan(t: str) -> str:      return _c("36", t)
def _dim(t: str) -> str:       return _c("2", t)
def _magenta(t: str) -> str:   return _c("35", t)


# ---------------------------------------------------------------------------
# CLI log persistence
# ---------------------------------------------------------------------------

CLI_LOGS_DIR = Path("data") / "cli_logs"


def _save_cli_log(result: dict) -> Path | None:
    """Save the full pipeline result to data/cli_logs/ as JSON."""
    CLI_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    filename = f"cli_{now.strftime('%Y%m%d_%H%M%S')}_{result.get('ticket_id', 'no-ticket')}.json"
    filepath = CLI_LOGS_DIR / filename
    try:
        filepath.write_text(
            json.dumps(result, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        return filepath
    except OSError:
        return None


# ---------------------------------------------------------------------------
# Output formatting
# ---------------------------------------------------------------------------

def _print_header() -> None:
    print()
    print(_bold(_cyan("=" * 60)))
    print(_bold(_cyan("  CloudSync Customer Success FTE — Pipeline Runner")))
    print(_bold(_cyan("=" * 60)))
    print()


def _print_result(result: dict) -> None:
    """Print a nicely formatted pipeline result to stdout."""
    outcome = result.get("outcome", "unknown")
    success = result.get("success", False)

    # Outcome badge
    if outcome == "ai_resolved":
        badge = _bold(_green("AI RESOLVED"))
    elif outcome == "escalated":
        badge = _bold(_yellow("ESCALATED"))
    elif outcome == "partial":
        badge = _bold(_yellow("PARTIAL"))
    else:
        badge = _bold(_red("FAILED"))

    print(_bold("  Outcome:     ") + badge)
    print(_bold("  Ticket ID:   ") + _cyan(result.get("ticket_id", "—")))
    print(_bold("  Channel:     ") + result.get("channel", "—"))
    print(_bold("  Customer:    ") + result.get("customer_id", "—"))

    # Escalation info
    if result.get("escalation_decision"):
        print()
        print(_bold(_yellow("  Escalation Details:")))
        print(f"    Reason:  {result.get('escalation_reason', '—')}")
        print(f"    Team:    {result.get('routing_team', '—')}")

    # Response
    print()
    print(_bold("  Response:"))
    print(_dim("  " + "-" * 56))
    response = result.get("response_text", "")
    if response:
        for line in response.split("\n"):
            print(f"  {line}")
    else:
        print(_dim("  (no response generated)"))
    print(_dim("  " + "-" * 56))

    # Stage timing
    stages = result.get("stages", {})
    if stages:
        print()
        print(_bold("  Stage Timing:"))
        for stage_name, info in stages.items():
            status = info.get("status", "?")
            ms = info.get("duration_ms", 0)
            if status == "success":
                status_str = _green("OK")
            else:
                status_str = _red("FAIL")
                error = info.get("error", "")
                if error:
                    status_str += f" {_dim(error[:60])}"
            print(f"    {stage_name:<22s} {status_str}  {_dim(str(ms) + 'ms')}")

    # Summary line
    print()
    total_ms = result.get("total_duration_ms", 0)
    mem = _green("yes") if result.get("memory_updated") else _red("no")
    log_id = result.get("log_id", "—")
    print(_bold("  Duration:    ") + f"{total_ms}ms")
    print(_bold("  Memory:      ") + mem)
    print(_bold("  Log ID:      ") + _dim(log_id))
    print(_bold("  Version:     ") + _dim(result.get("pipeline_version", "—")))

    # Errors
    errors = result.get("errors", [])
    if errors:
        print()
        print(_bold(_red("  Errors:")))
        for err in errors:
            print(f"    {_red('!')} {err}")


def _print_footer(log_path: Path | None) -> None:
    if log_path:
        print()
        print(_dim(f"  Full result saved to: {log_path}"))
    print()
    print(_bold(_cyan("=" * 60)))
    print()


# ---------------------------------------------------------------------------
# Input building
# ---------------------------------------------------------------------------

def _build_message_from_args(args: argparse.Namespace) -> dict:
    """Build a raw_message dict from CLI arguments."""
    # Determine the message body from the various input sources
    body = None

    # 1. Positional argument (highest priority)
    if args.message_positional:
        body = " ".join(args.message_positional)

    # 2. --message flag (allow empty string to test empty-message handling)
    if body is None and args.message is not None:
        body = args.message

    # 3. --file flag (JSON file)
    if body is None and args.file:
        return _load_message_file(args.file, args)

    # 4. --stdin flag (JSON from stdin)
    if body is None and args.stdin:
        return _load_stdin(args)

    if body is None:
        _error_exit("No message provided. Use a positional argument, "
                    "--message, --file, or --stdin.")

    return {
        "customer_id": args.customer_id,
        "channel":     args.channel,
        "body":        body,
    }


def _load_message_file(filepath: str, args: argparse.Namespace) -> dict:
    """Load a message from a JSON file."""
    path = Path(filepath)
    if not path.is_file():
        _error_exit(f"File not found: {filepath}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        _error_exit(f"Invalid JSON in {filepath}: {e}")

    if not isinstance(data, dict):
        _error_exit(f"Expected a JSON object in {filepath}, got {type(data).__name__}")

    # CLI flags override file values
    if args.customer_id != "test-customer":
        data["customer_id"] = args.customer_id
    if args.channel != "email":
        data["channel"] = args.channel

    # Ensure required fields
    data.setdefault("customer_id", args.customer_id)
    data.setdefault("channel", args.channel)

    if "body" not in data:
        _error_exit(f"JSON file {filepath} missing required 'body' field")

    return data


def _load_stdin(args: argparse.Namespace) -> dict:
    """Load a message from stdin JSON."""
    if sys.stdin.isatty():
        _error_exit("--stdin specified but no data piped to stdin")

    raw = sys.stdin.read().strip()
    if not raw:
        _error_exit("--stdin specified but stdin is empty")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        _error_exit(f"Invalid JSON from stdin: {e}")

    if not isinstance(data, dict):
        _error_exit(f"Expected a JSON object from stdin, got {type(data).__name__}")

    # CLI flags override stdin values
    if args.customer_id != "test-customer":
        data["customer_id"] = args.customer_id
    if args.channel != "email":
        data["channel"] = args.channel

    data.setdefault("customer_id", args.customer_id)
    data.setdefault("channel", args.channel)

    if "body" not in data:
        _error_exit("JSON from stdin missing required 'body' field")

    return data


def _error_exit(msg: str) -> None:
    """Print an error to stderr and exit with code 1."""
    print(f"\n  {_red('Error:')} {msg}\n", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python src/cli.py",
        description="CloudSync Customer Success FTE — Pipeline Runner",
        epilog=(
            "Examples:\n"
            '  python src/cli.py "How do I reset my password?"\n'
            '  python src/cli.py --channel whatsapp "My files won\'t sync"\n'
            '  python src/cli.py --channel email --customer-id cust-001 --message "Help me"\n'
            '  python src/cli.py --file data/test-messages/email/msg-001.json\n'
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "message_positional",
        nargs="*",
        default=None,
        help="Message text (positional). Wrap in quotes for multi-word messages.",
    )
    parser.add_argument(
        "--message", "-m",
        type=str,
        default=None,
        help="Message text (alternative to positional argument).",
    )
    parser.add_argument(
        "--channel", "-c",
        type=str,
        default="email",
        choices=["email", "whatsapp", "web_form"],
        help="Channel: email (default), whatsapp, or web_form.",
    )
    parser.add_argument(
        "--customer-id", "-u",
        type=str,
        default="test-customer",
        help='Customer ID (default: "test-customer").',
    )
    parser.add_argument(
        "--file", "-f",
        type=str,
        default=None,
        help="Path to a JSON message file.",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        default=False,
        help="Read JSON message from stdin.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Output raw JSON instead of formatted text.",
    )
    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    """CLI entry point. Returns exit code (0=success, 1=error)."""
    parser = _build_parser()
    args = parser.parse_args()

    # No input at all → show help
    if (not args.message_positional
            and args.message is None
            and args.file is None
            and not args.stdin):
        parser.print_help()
        return 1

    # Build the message dict
    raw_message = _build_message_from_args(args)

    # Run the pipeline
    if not args.json:
        _print_header()
        print(_dim(f"  Processing {raw_message.get('channel', '?')} message "
                    f"for {raw_message.get('customer_id', '?')}..."))
        print()

    result = process_customer_message(raw_message)

    # Save full result to cli_logs
    log_path = _save_cli_log(result)

    # Output
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    else:
        _print_result(result)
        _print_footer(log_path)

    # Exit code
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
