"""Email channel validation -- TASK-019.

Runs all 8 email test cases from tests/test_messages.py through the
full pipeline and validates:
  - Response text is not empty (unless expected)
  - Ticket was created
  - Email formatting (Dear, Best regards, Reference: TICKET-...)
  - Escalation outcome matches expectation
  - Routing team matches expectation (for escalated cases)

Usage:
    python -m tests.test_email_channel
"""

import sys
import os
import io
import re

# Force UTF-8 stdout on Windows to avoid cp1252 encoding errors
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace"
    )
if sys.stderr.encoding != "utf-8":
    sys.stderr = io.TextIOWrapper(
        sys.stderr.buffer, encoding="utf-8", errors="replace"
    )

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tests.test_messages import TEST_MESSAGES, to_pipeline_input
from src.agent.pipeline_orchestrator import process_customer_message


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CHANNEL = "email"
TICKET_PATTERN = re.compile(r"TICKET-\d{8}-\d{6}-[A-Z0-9]{4}")

# Email format markers per brand-voice.md
EMAIL_GREETING_PATTERN = re.compile(r"^Dear .+,", re.MULTILINE)
EMAIL_SIGNOFF_PATTERN = re.compile(
    r"Best regards,\s*\n\s*CloudSync Support", re.MULTILINE
)
EMAIL_TICKET_REF_PATTERN = re.compile(r"Reference:\s*TICKET-", re.MULTILINE)


# ---------------------------------------------------------------------------
# Individual check functions
# ---------------------------------------------------------------------------

def check_response_not_empty(result: dict, test_case: dict) -> list[str]:
    """Response text should not be empty for any successfully processed message."""
    failures = []
    response = result.get("response_text", "")
    if not response and result.get("success"):
        failures.append("response_text is empty despite successful pipeline run")
    return failures


def check_ticket_created(result: dict, test_case: dict) -> list[str]:
    """A ticket ID should always be present on a successful run."""
    failures = []
    ticket_id = result.get("ticket_id", "")
    if not ticket_id:
        failures.append("No ticket_id returned")
    elif not TICKET_PATTERN.match(ticket_id):
        failures.append(
            f"ticket_id '{ticket_id}' does not match expected format "
            f"TICKET-YYYYMMDD-HHmmss-XXXX"
        )
    return failures


def check_email_formatting(result: dict, test_case: dict) -> list[str]:
    """Verify email-specific formatting: greeting, sign-off, ticket ref."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures  # Skip format checks if no response

    # Greeting: "Dear <Name>,"
    if not EMAIL_GREETING_PATTERN.search(response):
        failures.append("Missing email greeting (expected 'Dear <Name>,')")

    # Sign-off: "Best regards,\nCloudSync Support"
    if not EMAIL_SIGNOFF_PATTERN.search(response):
        failures.append(
            "Missing email sign-off (expected 'Best regards,\\nCloudSync Support')"
        )

    # Ticket reference: "Reference: TICKET-..."
    if not EMAIL_TICKET_REF_PATTERN.search(response):
        # Also check for inline ticket ref as fallback
        if not TICKET_PATTERN.search(response):
            failures.append("No ticket reference found in response")

    return failures


def check_escalation_outcome(result: dict, test_case: dict) -> list[str]:
    """Verify escalation matches expectation."""
    failures = []
    expected_escalated = test_case.get("expected_escalation", False)
    actual_escalated = result.get("escalation_decision", False)
    actual_outcome = result.get("outcome", "")

    if expected_escalated and not actual_escalated:
        failures.append(
            f"Expected escalation but got outcome='{actual_outcome}'"
        )
    elif not expected_escalated and actual_escalated:
        failures.append(
            f"Unexpected escalation (outcome='{actual_outcome}', "
            f"reason='{result.get('escalation_reason', '')}')"
        )

    # Check routing team for escalated cases
    expected_team = test_case.get("expected_routing_team")
    if expected_escalated and expected_team:
        actual_team = result.get("routing_team", "")
        if actual_team != expected_team:
            failures.append(
                f"Routing team mismatch: expected '{expected_team}', "
                f"got '{actual_team}'"
            )

    return failures


def check_outcome_classification(result: dict, test_case: dict) -> list[str]:
    """Verify overall outcome matches expected classification."""
    failures = []
    expected = test_case.get("expected_outcome", "")
    actual = result.get("outcome", "")

    if expected and actual != expected:
        failures.append(
            f"Outcome mismatch: expected '{expected}', got '{actual}'"
        )
    return failures


# ---------------------------------------------------------------------------
# All checks in order
# ---------------------------------------------------------------------------

ALL_CHECKS = [
    ("response_not_empty", check_response_not_empty),
    ("ticket_created", check_ticket_created),
    ("email_formatting", check_email_formatting),
    ("escalation_outcome", check_escalation_outcome),
    ("outcome_classification", check_outcome_classification),
]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def run_email_tests() -> dict:
    """Run all email tests and return summary."""
    email_tests = [t for t in TEST_MESSAGES if t["channel"] == CHANNEL]
    print(f"\n{'=' * 72}")
    print(f"  EMAIL CHANNEL VALIDATION — {len(email_tests)} test cases")
    print(f"{'=' * 72}\n")

    results = []
    total_duration = 0
    escalated_count = 0

    for i, test_case in enumerate(email_tests, 1):
        test_id = test_case["id"]
        category = test_case.get("category", "unknown")
        body_preview = test_case["body"][:80].replace("\n", " ")
        if len(test_case["body"]) > 80:
            body_preview += "..."

        print(f"--- [{i}/{len(email_tests)}] {test_id} ({category}) ---")
        print(f"  Input:    {body_preview}")
        print(f"  Expected: {test_case['expected_outcome']}", end="")
        if test_case.get("expected_escalation"):
            print(f" → {test_case.get('expected_routing_team', '?')}", end="")
        print()

        # Run pipeline
        pipeline_input = to_pipeline_input(test_case)
        result = process_customer_message(pipeline_input)

        duration_ms = result.get("total_duration_ms", 0)
        total_duration += duration_ms
        outcome = result.get("outcome", "failed")
        if result.get("escalation_decision"):
            escalated_count += 1

        print(f"  Actual:   {outcome}", end="")
        if result.get("escalation_decision"):
            print(
                f" → {result.get('routing_team', '?')} "
                f"({result.get('escalation_reason', '?')})",
                end="",
            )
        print(f"  [{duration_ms}ms]")

        # Run all checks
        test_failures = []
        checks_passed = 0
        for check_name, check_fn in ALL_CHECKS:
            failures = check_fn(result, test_case)
            if failures:
                for f in failures:
                    test_failures.append(f"  [{check_name}] {f}")
            else:
                checks_passed += 1

        passed = len(test_failures) == 0

        if passed:
            print(f"  Result:   PASS ({checks_passed}/{len(ALL_CHECKS)} checks)")
        else:
            print(f"  Result:   FAIL ({checks_passed}/{len(ALL_CHECKS)} checks)")
            for f in test_failures:
                print(f"    FAIL: {f}")

        # Show response preview
        response_text = result.get("response_text", "")
        if response_text:
            preview_lines = response_text.split("\n")[:3]
            preview = "\n            ".join(preview_lines)
            print(f"  Response: {preview}")
            if len(response_text.split("\n")) > 3:
                print(f"            ... ({len(response_text)} chars total)")

        # Pipeline errors
        if result.get("errors"):
            print(f"  Errors:   {result['errors']}")

        print()

        results.append({
            "test_id": test_id,
            "category": category,
            "passed": passed,
            "failures": test_failures,
            "outcome": outcome,
            "expected_outcome": test_case["expected_outcome"],
            "escalated": result.get("escalation_decision", False),
            "duration_ms": duration_ms,
            "ticket_id": result.get("ticket_id", ""),
        })

    # Summary
    passed_count = sum(1 for r in results if r["passed"])
    failed_count = len(results) - passed_count
    avg_duration = total_duration / len(results) if results else 0
    escalation_rate = (
        escalated_count / len(results) * 100 if results else 0
    )

    print(f"{'=' * 72}")
    print(f"  SUMMARY")
    print(f"{'=' * 72}")
    print()
    print(
        f"  {'Total Tests':<16} {'Passed':<10} {'Failed':<10} "
        f"{'Escalation Rate':<18} {'Avg Duration'}"
    )
    print(f"  {'-' * 16} {'-' * 10} {'-' * 10} {'-' * 18} {'-' * 12}")
    print(
        f"  {len(results):<16} {passed_count:<10} {failed_count:<10} "
        f"{escalation_rate:<17.1f}% {avg_duration:<11.0f}ms"
    )
    print()

    # Show failed tests
    if failed_count > 0:
        print(f"  FAILED TESTS:")
        for r in results:
            if not r["passed"]:
                print(f"    {r['test_id']} ({r['category']}):")
                for f in r["failures"]:
                    print(f"      {f}")
        print()

    # Show per-test detail table
    print(f"  {'ID':<10} {'Category':<25} {'Expected':<14} {'Actual':<14} "
          f"{'Status':<8} {'Duration'}")
    print(f"  {'-' * 10} {'-' * 25} {'-' * 14} {'-' * 14} {'-' * 8} {'-' * 10}")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(
            f"  {r['test_id']:<10} {r['category']:<25} "
            f"{r['expected_outcome']:<14} {r['outcome']:<14} "
            f"{status:<8} {r['duration_ms']}ms"
        )
    print()

    all_passed = failed_count == 0
    if all_passed:
        print("  All email channel tests PASSED.")
    else:
        print(f"  {failed_count} test(s) FAILED. See details above.")

    print(f"{'=' * 72}\n")

    return {
        "total": len(results),
        "passed": passed_count,
        "failed": failed_count,
        "escalation_rate": escalation_rate,
        "avg_duration_ms": avg_duration,
        "all_passed": all_passed,
        "results": results,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    summary = run_email_tests()
    sys.exit(0 if summary["all_passed"] else 1)
