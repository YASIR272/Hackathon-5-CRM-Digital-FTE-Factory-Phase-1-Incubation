"""Escalation rules and confidence threshold validation -- TASK-021.

Two-section test suite:
  Section 1 — Escalation Rules Testing
    Runs all 11 expected-escalation cases from TEST_MESSAGES through the
    full pipeline and validates escalation_decision, routing_team, and
    escalation_reason.

  Section 2 — Confidence Threshold Testing
    Runs 5 synthetic messages designed to land on each side of the 0.6
    confidence threshold and validates that low-confidence messages
    escalate while high-confidence messages resolve autonomously.

Usage:
    python -m tests.test_escalation_and_confidence
"""

import sys
import os
import io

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
from src.skills.analyze_message import analyze_message


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CONFIDENCE_THRESHOLD = 0.6

# Mandatory escalation rule IDs (priority order)
MANDATORY_RULE_IDS = [
    "ESC-001",  # cancellation
    "ESC-002",  # critical urgency
    "ESC-003",  # very negative + repeat
    "ESC-004",  # legal threat
    "ESC-005",  # safety concern
    "ESC-006",  # human request
    "ESC-007",  # billing dispute
]

# Reason strings that indicate each escalation tier
TIER_1_REASONS = {
    "cancellation", "critical_urgency", "legal_threat",
    "safety_concern", "human_request", "billing_dispute",
}
TIER_2_REASON = "low_confidence"
TIER_3_REASON = "customer_health"


# ---------------------------------------------------------------------------
# Check functions for Section 1 (escalation rules)
# ---------------------------------------------------------------------------

def check_escalation_decision(result: dict, test_case: dict) -> list[str]:
    """Verify escalation_decision matches expectation."""
    failures = []
    expected = test_case.get("expected_escalation", False)
    actual = result.get("escalation_decision", False)

    if expected and not actual:
        failures.append(
            f"Expected escalation but got escalation_decision=False "
            f"(outcome={result.get('outcome', '?')})"
        )
    elif not expected and actual:
        failures.append(
            f"Unexpected escalation: escalation_decision=True "
            f"(reason={result.get('escalation_reason', '?')})"
        )
    return failures


def check_routing_team(result: dict, test_case: dict) -> list[str]:
    """Verify routing_team matches expectation for escalated cases."""
    failures = []
    expected_team = test_case.get("expected_routing_team")
    if test_case.get("expected_escalation") and expected_team:
        actual_team = result.get("routing_team", "")
        if actual_team != expected_team:
            failures.append(
                f"Routing team mismatch: expected '{expected_team}', "
                f"got '{actual_team}'"
            )
    return failures


def check_escalation_reason(result: dict, test_case: dict) -> list[str]:
    """Verify escalation_reason is present and meaningful."""
    failures = []
    if test_case.get("expected_escalation"):
        reason = result.get("escalation_reason", "")
        if not reason:
            failures.append("Escalation triggered but no reason provided")
        elif len(reason) < 5:
            failures.append(f"Escalation reason too vague: '{reason}'")
    return failures


def check_outcome_matches(result: dict, test_case: dict) -> list[str]:
    """Verify outcome classification matches expected_outcome."""
    failures = []
    expected = test_case.get("expected_outcome", "")
    actual = result.get("outcome", "")
    if expected and actual != expected:
        failures.append(
            f"Outcome mismatch: expected '{expected}', got '{actual}'"
        )
    return failures


ESCALATION_CHECKS = [
    ("escalation_decision", check_escalation_decision),
    ("routing_team",        check_routing_team),
    ("escalation_reason",   check_escalation_reason),
    ("outcome_matches",     check_outcome_matches),
]


# ---------------------------------------------------------------------------
# Check functions for Section 2 (confidence threshold)
# ---------------------------------------------------------------------------

def check_confidence_escalation(result: dict, test_case: dict,
                                confidence: float) -> list[str]:
    """Verify confidence threshold behaviour.

    - confidence < 0.6  must escalate (unless a mandatory rule fires first)
    - confidence >= 0.6  must NOT escalate due to confidence alone
    """
    failures = []
    expected_outcome = test_case.get("expected_outcome", "")
    actual_escalated = result.get("escalation_decision", False)
    actual_reason = result.get("escalation_reason", "")

    if expected_outcome == "escalated":
        if not actual_escalated:
            failures.append(
                f"Expected escalation (confidence={confidence:.2f}) "
                f"but message was not escalated"
            )
    else:
        if actual_escalated and actual_reason == TIER_2_REASON:
            failures.append(
                f"Unexpected low-confidence escalation "
                f"(confidence={confidence:.2f} should be >= {CONFIDENCE_THRESHOLD})"
            )
    return failures


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _classify_escalation_tier(reason: str) -> str:
    """Classify an escalation reason into its tier label."""
    if reason == TIER_2_REASON:
        return "Tier 2 (low confidence)"
    if reason == TIER_3_REASON:
        return "Tier 3 (health signals)"
    if reason == "ai_can_handle":
        return "No escalation"
    return "Tier 1 (mandatory rule)"


def _get_analysis_confidence(pipeline_input: dict) -> float:
    """Run analyze_message independently to get the confidence score."""
    analysis = analyze_message(pipeline_input)
    return analysis.get("confidence", 0.0)


# ---------------------------------------------------------------------------
# Section 1: Escalation Rules Testing
# ---------------------------------------------------------------------------

def run_escalation_tests() -> dict:
    """Run all expected-escalation test cases from TEST_MESSAGES."""
    esc_tests = [t for t in TEST_MESSAGES if t.get("expected_escalation")]

    print(f"\n{'=' * 76}")
    print(f"  SECTION 1: ESCALATION RULES TESTING -- {len(esc_tests)} test cases")
    print(f"{'=' * 76}\n")

    results = []
    total_duration = 0
    correct = 0
    false_neg = 0
    false_pos = 0

    for i, tc in enumerate(esc_tests, 1):
        tid = tc["id"]
        cat = tc.get("category", "unknown")
        ch = tc.get("channel", "?")
        exp_team = tc.get("expected_routing_team", "?")
        exp_rule = tc.get("expected_mandatory_rule", "")
        body_preview = tc["body"][:72].replace("\n", " ")
        if len(tc["body"]) > 72:
            body_preview += "..."

        print(f"--- [{i}/{len(esc_tests)}] {tid} ({cat}) [{ch}] ---")
        print(f"  Input:    {body_preview}")
        print(f"  Expected: escalated -> {exp_team}", end="")
        if exp_rule:
            print(f"  [{exp_rule}]", end="")
        print()

        # Get confidence independently
        pi = to_pipeline_input(tc)
        confidence = _get_analysis_confidence(pi)

        # Run full pipeline
        result = process_customer_message(pi)

        dur = result.get("total_duration_ms", 0)
        total_duration += dur
        actual_esc = result.get("escalation_decision", False)
        actual_reason = result.get("escalation_reason", "")
        actual_team = result.get("routing_team", "?")
        tier = _classify_escalation_tier(actual_reason)

        print(f"  Actual:   escalated={actual_esc} -> {actual_team}  "
              f"[{tier}]  [{dur}ms]")
        print(f"  Reason:   {actual_reason}")
        print(f"  Confidence: {confidence:.2f}")

        # Run checks
        test_failures = []
        checks_passed = 0
        for name, fn in ESCALATION_CHECKS:
            fails = fn(result, tc)
            if fails:
                for f in fails:
                    test_failures.append(f"[{name}] {f}")
            else:
                checks_passed += 1

        passed = len(test_failures) == 0

        # Accuracy tracking
        exp_esc = tc.get("expected_escalation", False)
        if exp_esc and actual_esc:
            correct += 1
        elif exp_esc and not actual_esc:
            false_neg += 1
        elif not exp_esc and actual_esc:
            false_pos += 1

        if passed:
            print(f"  Result:   PASS ({checks_passed}/{len(ESCALATION_CHECKS)} checks)")
        else:
            print(f"  Result:   FAIL ({checks_passed}/{len(ESCALATION_CHECKS)} checks)")
            for f in test_failures:
                print(f"    FAIL: {f}")

        if result.get("errors"):
            print(f"  Errors:   {result['errors']}")

        print()

        results.append({
            "test_id": tid,
            "category": cat,
            "channel": ch,
            "passed": passed,
            "failures": test_failures,
            "expected_team": exp_team,
            "actual_team": actual_team,
            "expected_rule": exp_rule,
            "escalation_reason": actual_reason,
            "tier": tier,
            "confidence": confidence,
            "duration_ms": dur,
        })

    # --- Summary ---
    passed_count = sum(1 for r in results if r["passed"])
    failed_count = len(results) - passed_count
    avg_dur = total_duration / len(results) if results else 0

    tier1 = sum(1 for r in results if r["tier"].startswith("Tier 1"))
    tier2 = sum(1 for r in results if r["tier"].startswith("Tier 2"))
    tier3 = sum(1 for r in results if r["tier"].startswith("Tier 3"))

    print(f"{'=' * 76}")
    print(f"  ESCALATION RULES SUMMARY")
    print(f"{'=' * 76}")
    print()
    print(f"  {'Metric':<30} {'Value'}")
    print(f"  {'-' * 30} {'-' * 20}")
    print(f"  {'Total Tests':<30} {len(results)}")
    print(f"  {'Passed':<30} {passed_count}")
    print(f"  {'Failed':<30} {failed_count}")
    print(f"  {'Correct Escalations':<30} {correct}")
    print(f"  {'False Negatives (missed)':<30} {false_neg}")
    print(f"  {'False Positives (spurious)':<30} {false_pos}")
    print(f"  {'Accuracy':<30} {correct / len(results) * 100:.1f}%")
    print()
    print(f"  Escalation Tier Breakdown:")
    print(f"    Tier 1 (mandatory rules):  {tier1}")
    print(f"    Tier 2 (low confidence):   {tier2}")
    print(f"    Tier 3 (health signals):   {tier3}")
    print(f"    Avg Duration:              {avg_dur:.0f}ms")
    print()

    # Detail table
    print(f"  {'ID':<10} {'Category':<22} {'Ch':<9} {'Exp Team':<16} "
          f"{'Act Team':<16} {'Tier':<14} {'Conf':<6} {'Status'}")
    print(f"  {'-' * 10} {'-' * 22} {'-' * 9} {'-' * 16} "
          f"{'-' * 16} {'-' * 14} {'-' * 6} {'-' * 6}")
    for r in results:
        st = "PASS" if r["passed"] else "FAIL"
        tier_short = r["tier"].split("(")[0].strip()
        print(
            f"  {r['test_id']:<10} {r['category']:<22} {r['channel']:<9} "
            f"{r['expected_team']:<16} {r['actual_team']:<16} "
            f"{tier_short:<14} {r['confidence']:<6.2f} {st}"
        )
    print()

    all_passed = failed_count == 0
    if all_passed:
        print("  All escalation rules tests PASSED.")
    else:
        print(f"  {failed_count} test(s) FAILED. See details above.")
    print(f"{'=' * 76}\n")

    return {
        "total": len(results),
        "passed": passed_count,
        "failed": failed_count,
        "correct": correct,
        "false_neg": false_neg,
        "false_pos": false_pos,
        "tier1": tier1,
        "tier2": tier2,
        "tier3": tier3,
        "avg_duration_ms": avg_dur,
        "all_passed": all_passed,
        "results": results,
    }


# ---------------------------------------------------------------------------
# Section 2: Confidence Threshold Testing
# ---------------------------------------------------------------------------

CONFIDENCE_TEST_CASES = [
    {
        "id": "CONF-001",
        "channel": "email",
        "customer_id": "cust-conf-001",
        "body": "asdf",
        "expected_outcome": "escalated",
        "notes": "Gibberish -- very low confidence, should escalate",
    },
    {
        "id": "CONF-002",
        "channel": "email",
        "customer_id": "cust-conf-002",
        "body": "help",
        "expected_outcome": "escalated",
        "notes": "Single word, ambiguous intent -- low confidence",
    },
    {
        "id": "CONF-003",
        "channel": "email",
        "customer_id": "cust-conf-003",
        "body": (
            "How do I reset my password? I tried clicking the forgot password "
            "link but I never received the email. I've checked my spam folder "
            "too. Can you help me regain access to my account?"
        ),
        "expected_outcome": "ai_resolved",
        "notes": "Clear password question with context -- high confidence",
    },
    {
        "id": "CONF-004",
        "channel": "whatsapp",
        "customer_id": "cust-conf-004",
        "body": (
            "Something is broken with the sync feature. Files aren't syncing "
            "between my devices. I've tried restarting the app but it still "
            "doesn't work."
        ),
        "expected_outcome": "ai_resolved",
        "notes": "Bug report with details -- good confidence",
    },
    {
        "id": "CONF-005",
        "channel": "web_form",
        "customer_id": "cust-conf-005",
        "body": "blah blah something something",
        "expected_outcome": "escalated",
        "notes": "Unclear / nonsensical -- low confidence",
    },
]


def run_confidence_threshold_tests() -> dict:
    """Run synthetic tests targeting the 0.6 confidence boundary."""

    print(f"\n{'=' * 76}")
    print(f"  SECTION 2: CONFIDENCE THRESHOLD TESTING -- "
          f"{len(CONFIDENCE_TEST_CASES)} test cases  "
          f"(threshold = {CONFIDENCE_THRESHOLD})")
    print(f"{'=' * 76}\n")

    results = []
    total_duration = 0
    low_conf_correct = 0
    high_conf_correct = 0
    low_conf_total = 0
    high_conf_total = 0

    for i, tc in enumerate(CONFIDENCE_TEST_CASES, 1):
        tid = tc["id"]
        exp = tc["expected_outcome"]
        body_preview = tc["body"][:60].replace("\n", " ")
        if len(tc["body"]) > 60:
            body_preview += "..."

        print(f"--- [{i}/{len(CONFIDENCE_TEST_CASES)}] {tid} ---")
        print(f"  Input:    \"{body_preview}\"")
        print(f"  Notes:    {tc['notes']}")
        print(f"  Expected: {exp}")

        # Get confidence score
        pi = to_pipeline_input(tc)
        confidence = _get_analysis_confidence(pi)

        # Run full pipeline
        result = process_customer_message(pi)

        dur = result.get("total_duration_ms", 0)
        total_duration += dur
        actual_esc = result.get("escalation_decision", False)
        actual_reason = result.get("escalation_reason", "")
        actual_outcome = result.get("outcome", "")

        print(f"  Confidence: {confidence:.2f}  "
              f"(threshold {CONFIDENCE_THRESHOLD}  ->  "
              f"{'BELOW' if confidence < CONFIDENCE_THRESHOLD else 'AT/ABOVE'})")
        print(f"  Actual:   {actual_outcome} ({actual_reason})  [{dur}ms]")

        # Classify and check
        failures = check_confidence_escalation(result, tc, confidence)
        passed = len(failures) == 0

        if confidence < CONFIDENCE_THRESHOLD:
            low_conf_total += 1
            if actual_esc:
                low_conf_correct += 1
        else:
            high_conf_total += 1
            if not actual_esc:
                high_conf_correct += 1

        if passed:
            if confidence < CONFIDENCE_THRESHOLD and actual_esc:
                print(f"  Result:   PASS  (low confidence correctly triggered escalation)")
            elif confidence >= CONFIDENCE_THRESHOLD and not actual_esc:
                print(f"  Result:   PASS  (high confidence correctly resolved by AI)")
            elif actual_esc:
                print(f"  Result:   PASS  (escalated via {actual_reason})")
            else:
                print(f"  Result:   PASS")
        else:
            print(f"  Result:   FAIL")
            for f in failures:
                print(f"    FAIL: {f}")

        print()

        results.append({
            "test_id": tid,
            "passed": passed,
            "failures": failures,
            "confidence": confidence,
            "expected_outcome": exp,
            "actual_outcome": actual_outcome,
            "escalation_reason": actual_reason,
            "duration_ms": dur,
        })

    # --- Summary ---
    passed_count = sum(1 for r in results if r["passed"])
    failed_count = len(results) - passed_count
    avg_dur = total_duration / len(results) if results else 0

    print(f"{'=' * 76}")
    print(f"  CONFIDENCE THRESHOLD SUMMARY  (threshold = {CONFIDENCE_THRESHOLD})")
    print(f"{'=' * 76}")
    print()
    print(f"  {'Metric':<36} {'Value'}")
    print(f"  {'-' * 36} {'-' * 20}")
    print(f"  {'Total Tests':<36} {len(results)}")
    print(f"  {'Passed':<36} {passed_count}")
    print(f"  {'Failed':<36} {failed_count}")
    print(f"  {'Low-Conf Correctly Escalated':<36} "
          f"{low_conf_correct}/{low_conf_total}")
    print(f"  {'High-Conf Correctly Resolved':<36} "
          f"{high_conf_correct}/{high_conf_total}")
    print(f"  {'Avg Duration':<36} {avg_dur:.0f}ms")
    print()

    # Detail table
    print(f"  {'ID':<10} {'Confidence':<12} {'Threshold':<12} "
          f"{'Expected':<14} {'Actual':<14} {'Status'}")
    print(f"  {'-' * 10} {'-' * 12} {'-' * 12} "
          f"{'-' * 14} {'-' * 14} {'-' * 6}")
    for r in results:
        st = "PASS" if r["passed"] else "FAIL"
        c = r["confidence"]
        side = "BELOW" if c < CONFIDENCE_THRESHOLD else "AT/ABOVE"
        print(
            f"  {r['test_id']:<10} {c:<12.2f} {side:<12} "
            f"{r['expected_outcome']:<14} {r['actual_outcome']:<14} {st}"
        )
    print()

    all_passed = failed_count == 0
    if all_passed:
        print("  All confidence threshold tests PASSED.")
    else:
        print(f"  {failed_count} test(s) FAILED.")
    print(f"{'=' * 76}\n")

    return {
        "total": len(results),
        "passed": passed_count,
        "failed": failed_count,
        "low_conf_correct": low_conf_correct,
        "low_conf_total": low_conf_total,
        "high_conf_correct": high_conf_correct,
        "high_conf_total": high_conf_total,
        "avg_duration_ms": avg_dur,
        "all_passed": all_passed,
        "results": results,
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_all_escalation_tests() -> dict:
    """Run both sections and print a combined summary."""
    print("\n" + "=" * 76)
    print("  TASK-021: ESCALATION SWEEP AND CONFIDENCE THRESHOLD TEST")
    print("=" * 76)

    esc = run_escalation_tests()
    conf = run_confidence_threshold_tests()

    # Combined
    total = esc["total"] + conf["total"]
    passed = esc["passed"] + conf["passed"]
    failed = esc["failed"] + conf["failed"]

    print("=" * 76)
    print("  COMBINED SUMMARY")
    print("=" * 76)
    print()
    print(f"  {'Metric':<36} {'Value'}")
    print(f"  {'-' * 36} {'-' * 20}")
    print(f"  {'Total Tests':<36} {total}")
    print(f"  {'Passed':<36} {passed}")
    print(f"  {'Failed':<36} {failed}")
    print()
    print(f"  Escalation Rules (Section 1):")
    print(f"    Correct Escalations:             {esc['correct']}/{esc['total']}")
    print(f"    False Negatives:                 {esc['false_neg']}")
    print(f"    False Positives:                 {esc['false_pos']}")
    print(f"    Tier 1 (mandatory):              {esc['tier1']}")
    print(f"    Tier 2 (low confidence):         {esc['tier2']}")
    print(f"    Tier 3 (health signals):         {esc['tier3']}")
    print()
    print(f"  Confidence Threshold (Section 2):")
    print(f"    Low-Conf Escalated Correctly:    "
          f"{conf['low_conf_correct']}/{conf['low_conf_total']}")
    print(f"    High-Conf Resolved Correctly:    "
          f"{conf['high_conf_correct']}/{conf['high_conf_total']}")
    print()
    print("=" * 76)

    all_passed = failed == 0
    if all_passed:
        print("  ALL ESCALATION AND CONFIDENCE TESTS PASSED!")
    else:
        print(f"  {failed} TEST(S) FAILED. See details above.")
    print("=" * 76 + "\n")

    return {
        "escalation": esc,
        "confidence": conf,
        "total": total,
        "passed": passed,
        "failed": failed,
        "all_passed": all_passed,
    }


if __name__ == "__main__":
    summary = run_all_escalation_tests()
    sys.exit(0 if summary["all_passed"] else 1)
