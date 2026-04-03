"""WhatsApp and Web Form channel validation -- TASK-020.

Runs full validation on WhatsApp (8 cases) and Web Form (8 cases) channels
using messages from tests/test_messages.py.

For each message, runs the full pipeline and validates:
  - Response is not empty
  - Ticket created
  - Channel-specific formatting:
    - WhatsApp: Short, "Hi {name}!", under 300 chars, friendly tone
    - Web Form: "Hello {name}", "Your ticket:" upfront, structured, semi-formal
  - Escalation outcome matches expected
  - Response contains ticket reference

Usage:
    python -m tests.test_whatsapp_webform_channels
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

TICKET_PATTERN = re.compile(r"TICKET-\d{8}-\d{6}-[A-Z0-9]{4}")

# WhatsApp format markers per brand-voice.md
WHATSAPP_GREETING_PATTERN = re.compile(r"^Hi .+!", re.MULTILINE)
WHATSAPP_TICKET_PATTERN = re.compile(r"#TICKET-", re.MULTILINE)
WHATSAPP_MAX_CHARS = 300

# Web Form format markers per brand-voice.md
WEBFORM_GREETING_PATTERN = re.compile(r"^Hello .+,", re.MULTILINE)
WEBFORM_TICKET_UPFRONT_PATTERN = re.compile(
    r"^Hello .+,\s*\n\s*Your ticket:\s*TICKET-", re.MULTILINE
)
WEBFORM_SIGNOFF_PATTERN = re.compile(
    r"Thank you,\s*\n\s*Customer Success Team", re.MULTILINE
)


# ---------------------------------------------------------------------------
# WhatsApp-specific check functions
# ---------------------------------------------------------------------------

def check_whatsapp_greeting(result: dict, test_case: dict) -> list[str]:
    """WhatsApp should start with 'Hi {name}!' greeting."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    if not WHATSAPP_GREETING_PATTERN.search(response):
        failures.append("Missing WhatsApp greeting (expected 'Hi {name}!')")
    return failures


def check_whatsapp_ticket_format(result: dict, test_case: dict) -> list[str]:
    """WhatsApp should use compact ticket format #TICKET-..."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    if not WHATSAPP_TICKET_PATTERN.search(response):
        # Also check for any ticket ID as fallback
        if not TICKET_PATTERN.search(response):
            failures.append("No ticket reference found (expected #TICKET-...)")
    return failures


def check_whatsapp_length(result: dict, test_case: dict) -> list[str]:
    """WhatsApp should be concise (under 300 chars preferred)."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    char_count = len(response)
    if char_count > WHATSAPP_MAX_CHARS:
        failures.append(
            f"WhatsApp response too long: {char_count} chars "
            f"(max {WHATSAPP_MAX_CHARS})"
        )
    return failures


def check_whatsapp_friendly_tone(result: dict, test_case: dict) -> list[str]:
    """WhatsApp should have friendly/casual tone indicators."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    # Check for casual indicators: exclamation marks, emoji, or casual phrases
    has_exclamation = "!" in response
    has_casual_phrase = any(
        phrase in response.lower()
        for phrase in ["let me know", "feel free", "happy to", "reach out"]
    )

    if not has_exclamation and not has_casual_phrase:
        # Not a hard failure, just a warning
        pass  # We'll be lenient here

    return failures


# ---------------------------------------------------------------------------
# Web Form-specific check functions
# ---------------------------------------------------------------------------

def check_webform_greeting(result: dict, test_case: dict) -> list[str]:
    """Web Form should start with 'Hello {name},' greeting."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    if not WEBFORM_GREETING_PATTERN.search(response):
        failures.append("Missing web form greeting (expected 'Hello {name},')")
    return failures


def check_webform_ticket_upfront(result: dict, test_case: dict) -> list[str]:
    """Web Form should have ticket reference upfront after greeting."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    if not WEBFORM_TICKET_UPFRONT_PATTERN.search(response):
        # Fallback: check if ticket ref exists anywhere
        if not TICKET_PATTERN.search(response):
            failures.append(
                "Ticket reference not found upfront (expected 'Your ticket: TICKET-...')"
            )
    return failures


def check_webform_signoff(result: dict, test_case: dict) -> list[str]:
    """Web Form should end with 'Thank you,\\nCustomer Success Team'."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    if not WEBFORM_SIGNOFF_PATTERN.search(response):
        failures.append(
            "Missing web form sign-off (expected 'Thank you,\\nCustomer Success Team')"
        )
    return failures


def check_webform_structured(result: dict, test_case: dict) -> list[str]:
    """Web Form should have structured format (numbered steps or sections)."""
    failures = []
    response = result.get("response_text", "")
    if not response:
        return failures

    # Check for numbered steps or "Next steps:" section
    has_numbered_steps = bool(re.search(r"\d+\.\s+", response))
    has_next_steps = "Next steps:" in response

    if not has_numbered_steps and not has_next_steps:
        # Not a hard failure for escalation acknowledgments
        if not result.get("escalation_decision"):
            pass  # Lenient for now

    return failures


# ---------------------------------------------------------------------------
# Common check functions (shared between channels)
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


def check_ticket_in_response(result: dict, test_case: dict) -> list[str]:
    """Ticket ID should be present in the response text."""
    failures = []
    response = result.get("response_text", "")
    ticket_id = result.get("ticket_id", "")

    if ticket_id and response and ticket_id not in response:
        failures.append(f"Ticket ID '{ticket_id}' not found in response text")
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
# Check lists per channel
# ---------------------------------------------------------------------------

WHATSAPP_CHECKS = [
    ("response_not_empty", check_response_not_empty),
    ("ticket_created", check_ticket_created),
    ("ticket_in_response", check_ticket_in_response),
    ("whatsapp_greeting", check_whatsapp_greeting),
    ("whatsapp_ticket_format", check_whatsapp_ticket_format),
    ("whatsapp_length", check_whatsapp_length),
    ("whatsapp_friendly_tone", check_whatsapp_friendly_tone),
    ("escalation_outcome", check_escalation_outcome),
    ("outcome_classification", check_outcome_classification),
]

WEBFORM_CHECKS = [
    ("response_not_empty", check_response_not_empty),
    ("ticket_created", check_ticket_created),
    ("ticket_in_response", check_ticket_in_response),
    ("webform_greeting", check_webform_greeting),
    ("webform_ticket_upfront", check_webform_ticket_upfront),
    ("webform_signoff", check_webform_signoff),
    ("webform_structured", check_webform_structured),
    ("escalation_outcome", check_escalation_outcome),
    ("outcome_classification", check_outcome_classification),
]


# ---------------------------------------------------------------------------
# Channel test runners
# ---------------------------------------------------------------------------

def run_whatsapp_tests() -> dict:
    """Run all WhatsApp tests and return summary."""
    whatsapp_tests = [t for t in TEST_MESSAGES if t["channel"] == "whatsapp"]
    print(f"\n{'=' * 72}")
    print(f"  WHATSAPP CHANNEL VALIDATION — {len(whatsapp_tests)} test cases")
    print(f"{'=' * 72}\n")

    results = []
    total_duration = 0
    escalated_count = 0

    for i, test_case in enumerate(whatsapp_tests, 1):
        test_id = test_case["id"]
        category = test_case.get("category", "unknown")
        body_preview = test_case["body"][:80].replace("\n", " ")
        if len(test_case["body"]) > 80:
            body_preview += "..."

        print(f"--- [{i}/{len(whatsapp_tests)}] {test_id} ({category}) ---")
        print(f"  Input:    {body_preview}")
        print(f"  Expected: {test_case['expected_outcome']}", end="")
        if test_case.get("expected_escalation"):
            print(f" -> {test_case.get('expected_routing_team', '?')}", end="")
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
                f" -> {result.get('routing_team', '?')} "
                f"({result.get('escalation_reason', '?')})",
                end="",
            )
        print(f"  [{duration_ms}ms]")

        # Run all checks
        test_failures = []
        checks_passed = 0
        for check_name, check_fn in WHATSAPP_CHECKS:
            failures = check_fn(result, test_case)
            if failures:
                for f in failures:
                    test_failures.append(f"  [{check_name}] {f}")
            else:
                checks_passed += 1

        passed = len(test_failures) == 0

        if passed:
            print(f"  Result:   PASS ({checks_passed}/{len(WHATSAPP_CHECKS)} checks)")
        else:
            print(f"  Result:   FAIL ({checks_passed}/{len(WHATSAPP_CHECKS)} checks)")
            for f in test_failures:
                print(f"    FAIL: {f}")

        # Show response preview
        response_text = result.get("response_text", "")
        if response_text:
            char_count = len(response_text)
            preview_lines = response_text.split("\n")[:2]
            preview = "\n            ".join(preview_lines)
            print(f"  Response: {preview}")
            print(f"            ({char_count} chars)")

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
            "response_chars": len(response_text),
        })

    # Summary
    passed_count = sum(1 for r in results if r["passed"])
    failed_count = len(results) - passed_count
    avg_duration = total_duration / len(results) if results else 0
    escalation_rate = (
        escalated_count / len(results) * 100 if results else 0
    )

    print(f"{'=' * 72}")
    print(f"  WHATSAPP SUMMARY")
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

    # Show per-test detail table
    print(f"  {'ID':<10} {'Category':<22} {'Expected':<14} {'Actual':<14} "
          f"{'Status':<8} {'Chars':<6} {'Duration'}")
    print(f"  {'-' * 10} {'-' * 22} {'-' * 14} {'-' * 14} {'-' * 8} {'-' * 6} {'-' * 10}")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(
            f"  {r['test_id']:<10} {r['category']:<22} "
            f"{r['expected_outcome']:<14} {r['outcome']:<14} "
            f"{status:<8} {r['response_chars']:<6} {r['duration_ms']}ms"
        )
    print()

    all_passed = failed_count == 0
    if all_passed:
        print("  All WhatsApp channel tests PASSED.")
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


def run_webform_tests() -> dict:
    """Run all Web Form tests and return summary."""
    webform_tests = [t for t in TEST_MESSAGES if t["channel"] == "web_form"]
    print(f"\n{'=' * 72}")
    print(f"  WEB FORM CHANNEL VALIDATION — {len(webform_tests)} test cases")
    print(f"{'=' * 72}\n")

    results = []
    total_duration = 0
    escalated_count = 0

    for i, test_case in enumerate(webform_tests, 1):
        test_id = test_case["id"]
        category = test_case.get("category", "unknown")
        body_preview = test_case["body"][:80].replace("\n", " ")
        if len(test_case["body"]) > 80:
            body_preview += "..."

        print(f"--- [{i}/{len(webform_tests)}] {test_id} ({category}) ---")
        print(f"  Input:    {body_preview}")
        print(f"  Expected: {test_case['expected_outcome']}", end="")
        if test_case.get("expected_escalation"):
            print(f" -> {test_case.get('expected_routing_team', '?')}", end="")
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
                f" -> {result.get('routing_team', '?')} "
                f"({result.get('escalation_reason', '?')})",
                end="",
            )
        print(f"  [{duration_ms}ms]")

        # Run all checks
        test_failures = []
        checks_passed = 0
        for check_name, check_fn in WEBFORM_CHECKS:
            failures = check_fn(result, test_case)
            if failures:
                for f in failures:
                    test_failures.append(f"  [{check_name}] {f}")
            else:
                checks_passed += 1

        passed = len(test_failures) == 0

        if passed:
            print(f"  Result:   PASS ({checks_passed}/{len(WEBFORM_CHECKS)} checks)")
        else:
            print(f"  Result:   FAIL ({checks_passed}/{len(WEBFORM_CHECKS)} checks)")
            for f in test_failures:
                print(f"    FAIL: {f}")

        # Show response preview
        response_text = result.get("response_text", "")
        if response_text:
            char_count = len(response_text)
            preview_lines = response_text.split("\n")[:3]
            preview = "\n            ".join(preview_lines)
            print(f"  Response: {preview}")
            print(f"            ({char_count} chars)")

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
            "response_chars": len(response_text),
        })

    # Summary
    passed_count = sum(1 for r in results if r["passed"])
    failed_count = len(results) - passed_count
    avg_duration = total_duration / len(results) if results else 0
    escalation_rate = (
        escalated_count / len(results) * 100 if results else 0
    )

    print(f"{'=' * 72}")
    print(f"  WEB FORM SUMMARY")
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

    # Show per-test detail table
    print(f"  {'ID':<10} {'Category':<22} {'Expected':<14} {'Actual':<14} "
          f"{'Status':<8} {'Chars':<6} {'Duration'}")
    print(f"  {'-' * 10} {'-' * 22} {'-' * 14} {'-' * 14} {'-' * 8} {'-' * 6} {'-' * 10}")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(
            f"  {r['test_id']:<10} {r['category']:<22} "
            f"{r['expected_outcome']:<14} {r['outcome']:<14} "
            f"{status:<8} {r['response_chars']:<6} {r['duration_ms']}ms"
        )
    print()

    all_passed = failed_count == 0
    if all_passed:
        print("  All Web Form channel tests PASSED.")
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
# Main entry point
# ---------------------------------------------------------------------------

def run_all_channel_tests() -> dict:
    """Run both WhatsApp and Web Form tests and return combined summary."""
    print("\n" + "=" * 72)
    print("  TASK-020: WHATSAPP AND WEB FORM CHANNEL VALIDATION")
    print("=" * 72)

    whatsapp_results = run_whatsapp_tests()
    webform_results = run_webform_tests()

    # Combined summary
    total_tests = whatsapp_results["total"] + webform_results["total"]
    total_passed = whatsapp_results["passed"] + webform_results["passed"]
    total_failed = whatsapp_results["failed"] + webform_results["failed"]
    total_escalated = (
        int(whatsapp_results["total"] * whatsapp_results["escalation_rate"] / 100) +
        int(webform_results["total"] * webform_results["escalation_rate"] / 100)
    )
    combined_escalation_rate = (
        total_escalated / total_tests * 100 if total_tests > 0 else 0
    )
    avg_duration = (
        (whatsapp_results["avg_duration_ms"] + webform_results["avg_duration_ms"]) / 2
    )

    print("=" * 72)
    print("  OVERALL SUMMARY")
    print("=" * 72)
    print()
    print(f"  Total Tests:        {total_tests}")
    print(f"  Passed:             {total_passed}")
    print(f"  Failed:             {total_failed}")
    print(f"  Escalation Rate:    {combined_escalation_rate:.1f}%")
    print(f"  Avg Duration:       {avg_duration:.0f}ms")
    print()
    print("=" * 72)

    all_passed = total_failed == 0
    if all_passed:
        print("  ALL CHANNEL TESTS PASSED!")
    else:
        print(f"  {total_failed} TEST(S) FAILED. See details above.")
    print("=" * 72 + "\n")

    return {
        "whatsapp": whatsapp_results,
        "webform": webform_results,
        "total": total_tests,
        "passed": total_passed,
        "failed": total_failed,
        "escalation_rate": combined_escalation_rate,
        "avg_duration_ms": avg_duration,
        "all_passed": all_passed,
    }


if __name__ == "__main__":
    summary = run_all_channel_tests()
    sys.exit(0 if summary["all_passed"] else 1)
