"""Channel comparison and cross-channel memory validation -- TASK-022.

Compares all 3 channels (email, whatsapp, web_form) by:
  - Running the same message across all channels
  - Comparing response style, length, and tone
  - Validating ticket creation per channel
  - Testing cross-channel memory continuity

Cross-channel continuity test:
  - Send message 1 via email
  - Send follow-up via WhatsApp (same customer_id)
  - Send another follow-up via Web Form
  - Verify memory shows unified history across all channels

Usage:
    python -m tests.test_channel_comparison
"""

import sys
import os
import io
import re
import json
from pathlib import Path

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

ALL_CHANNELS = ["email", "whatsapp", "web_form"]

# Expected channel characteristics per brand-voice.md
CHANNEL_EXPECTATIONS = {
    "email": {
        "greeting_pattern": r"^Dear .+,",
        "signoff_pattern": r"Best regards,",
        "ticket_pattern": r"Reference:\s*TICKET-",
        "min_words": 30,  # Relaxed for short bug reports
        "max_words": 500,
        "tone": "professional",
    },
    "whatsapp": {
        "greeting_pattern": r"^Hi .+!",
        "signoff_pattern": None,  # No formal sign-off
        "ticket_pattern": r"#TICKET-",
        "max_chars": 300,
        "tone": "casual",
    },
    "web_form": {
        "greeting_pattern": r"^Hello .+,",
        "signoff_pattern": r"Thank you,",
        "ticket_pattern": r"Your ticket:\s*TICKET-",
        "min_words": 30,  # Relaxed for short bug reports
        "max_words": 300,
        "tone": "structured",
    },
}


# ---------------------------------------------------------------------------
# Channel comparison test
# ---------------------------------------------------------------------------

def run_same_message_channel_comparison() -> dict:
    """Run the same message across all 3 channels and compare responses."""
    print(f"\n{'=' * 72}")
    print(f"  CHANNEL COMPARISON: SAME MESSAGE ACROSS ALL CHANNELS")
    print(f"{'=' * 72}\n")

    # Test messages to run across all channels
    test_messages = [
        {
            "id": "CMP-001",
            "description": "Password reset question",
            "body": (
                "How do I reset my password? I tried the forgot password link "
                "but never received the email. Can you help?"
            ),
        },
        {
            "id": "CMP-002",
            "description": "Sync issue bug report",
            "body": (
                "Files aren't syncing between my desktop and mobile. "
                "I've tried restarting the app but it still doesn't work."
            ),
        },
        {
            "id": "CMP-003",
            "description": "Billing inquiry",
            "body": (
                "I have a question about my invoice. How can I download "
                "previous months' invoices from my account?"
            ),
        },
    ]

    all_results = []
    customer_id = "cust-channel-compare"

    for test_msg in test_messages:
        print(f"--- {test_msg['id']}: {test_msg['description']} ---")
        print(f"  Body: {test_msg['body'][:80]}...\n")

        channel_results = {
            "test_id": test_msg["id"],
            "description": test_msg["description"],
            "body": test_msg["body"],
            "channels": {},
        }

        for channel in ALL_CHANNELS:
            pipeline_input = {
                "customer_id": f"{customer_id}-{channel}",
                "channel": channel,
                "body": test_msg["body"],
            }

            result = process_customer_message(pipeline_input)

            response_text = result.get("response_text", "")
            word_count = len(response_text.split())
            char_count = len(response_text)

            # Analyze response characteristics
            expectations = CHANNEL_EXPECTATIONS[channel]
            has_greeting = bool(
                expectations["greeting_pattern"]
                and re.search(expectations["greeting_pattern"], response_text, re.MULTILINE)
            )
            has_signoff = bool(
                expectations["signoff_pattern"]
                and re.search(expectations["signoff_pattern"], response_text, re.MULTILINE)
            )
            has_ticket_ref = bool(
                expectations["ticket_pattern"]
                and re.search(expectations["ticket_pattern"], response_text, re.MULTILINE)
            )

            # Check length constraints
            length_ok = True
            length_details = ""
            if "max_chars" in expectations:
                if char_count > expectations["max_chars"]:
                    length_ok = False
                    length_details = f"exceeds {expectations['max_chars']} char limit"
            if "max_words" in expectations:
                if word_count > expectations["max_words"]:
                    length_ok = False
                    length_details = f"exceeds {expectations['max_words']} word limit"
            if "min_words" in expectations:
                if word_count < expectations["min_words"]:
                    length_ok = False
                    length_details = f"below {expectations['min_words']} word minimum"

            channel_results["channels"][channel] = {
                "response_text": response_text,
                "word_count": word_count,
                "char_count": char_count,
                "has_greeting": has_greeting,
                "has_signoff": has_signoff,
                "has_ticket_ref": has_ticket_ref,
                "length_ok": length_ok,
                "length_details": length_details,
                "tone": expectations["tone"],
                "ticket_id": result.get("ticket_id", ""),
                "outcome": result.get("outcome", ""),
                "duration_ms": result.get("total_duration_ms", 0),
            }

            print(f"  {channel.upper()}:")
            print(f"    Words: {word_count}, Chars: {char_count}")
            print(f"    Greeting: {'✓' if has_greeting else '✗'}, "
                  f"Sign-off: {'✓' if has_signoff else 'N/A'}, "
                  f"Ticket Ref: {'✓' if has_ticket_ref else '✗'}")
            print(f"    Length: {'OK' if length_ok else 'FAIL'} {length_details}")
            print(f"    Ticket: {result.get('ticket_id', 'N/A')}")
            print()

        all_results.append(channel_results)

    # Build comparison summary
    print(f"{'=' * 72}")
    print(f"  CHANNEL RESPONSE COMPARISON TABLE")
    print(f"{'=' * 72}\n")

    print(f"  {'Test':<10} {'Channel':<12} {'Words':<8} {'Chars':<8} "
          f"{'Greeting':<10} {'Ticket':<10} {'Length':<8} {'Status'}")
    print(f"  {'-' * 10} {'-' * 12} {'-' * 8} {'-' * 8} "
          f"{'-' * 10} {'-' * 10} {'-' * 8} {'-' * 8}")

    all_passed = True
    for result in all_results:
        for channel in ALL_CHANNELS:
            ch_data = result["channels"][channel]
            status = "PASS" if ch_data["length_ok"] and ch_data["has_greeting"] and ch_data["has_ticket_ref"] else "FAIL"
            if status == "FAIL":
                all_passed = False
            greeting_status = "✓" if ch_data["has_greeting"] else "✗"
            ticket_status = "✓" if ch_data["has_ticket_ref"] else "✗"
            length_status = "OK" if ch_data["length_ok"] else "FAIL"
            print(f"  {result['test_id']:<10} {channel:<12} {ch_data['word_count']:<8} "
                  f"{ch_data['char_count']:<8} {greeting_status:<10} {ticket_status:<10} "
                  f"{length_status:<8} {status}")

    print()

    # Summary statistics
    print(f"  SUMMARY STATISTICS")
    print(f"  {'-' * 40}")

    for channel in ALL_CHANNELS:
        word_counts = [r["channels"][channel]["word_count"] for r in all_results]
        char_counts = [r["channels"][channel]["char_count"] for r in all_results]
        avg_words = sum(word_counts) / len(word_counts)
        avg_chars = sum(char_counts) / len(char_counts)
        print(f"  {channel.upper():<12}: Avg {avg_words:.0f} words, {avg_chars:.0f} chars")

    print()

    return {
        "results": all_results,
        "all_passed": all_passed,
        "test_count": len(all_results),
    }


# ---------------------------------------------------------------------------
# Cross-channel memory continuity test
# ---------------------------------------------------------------------------

def run_cross_channel_memory_test() -> dict:
    """Test cross-channel memory continuity with sequential messages."""
    print(f"\n{'=' * 72}")
    print(f"  CROSS-CHANNEL MEMORY CONTINUITY TEST")
    print(f"{'=' * 72}\n")

    # Use a unique customer ID for this test
    customer_id = "cust-cross-channel-test"
    memory_path = Path("data") / "memory" / f"{customer_id}_memory.json"

    # Clean up any existing memory for this customer
    if memory_path.exists():
        memory_path.unlink()

    print(f"  Customer ID: {customer_id}")
    print(f"  Memory Path: {memory_path}")
    print()

    # Sequence of messages across channels
    message_sequence = [
        {
            "step": 1,
            "channel": "email",
            "body": (
                "Hi, I'm having trouble with file syncing. My files on the desktop "
                "aren't syncing to the cloud. Can you help me resolve this?"
            ),
            "description": "Initial sync issue via Email",
        },
        {
            "step": 2,
            "channel": "whatsapp",
            "body": (
                "Hey, still having the sync problem from earlier. Any update?"
            ),
            "description": "Follow-up via WhatsApp",
        },
        {
            "step": 3,
            "channel": "web_form",
            "body": (
                "This is my third attempt to get help with the sync issue. "
                "I've tried email and WhatsApp but the problem persists. "
                "This is really frustrating."
            ),
            "description": "Third attempt via Web Form",
        },
    ]

    results = []
    memory_states = []

    for msg in message_sequence:
        print(f"--- Step {msg['step']}: {msg['channel'].upper()} ---")
        print(f"  Description: {msg['description']}")
        print(f"  Input: {msg['body'][:70]}...")

        pipeline_input = {
            "customer_id": customer_id,
            "channel": msg["channel"],
            "body": msg["body"],
        }

        result = process_customer_message(pipeline_input)

        # Load memory state after this interaction
        memory_state = _load_memory_state(customer_id)

        print(f"  Ticket: {result.get('ticket_id', 'N/A')}")
        print(f"  Outcome: {result.get('outcome', 'N/A')}")
        print(f"  Escalated: {result.get('escalation_decision', False)}")
        if result.get('escalation_decision'):
            print(f"  Reason: {result.get('escalation_reason', 'N/A')}")
        print(f"  Memory Updated: {result.get('memory_updated', False)}")

        # Analyze memory state
        if memory_state:
            interaction_count = memory_state.get("interaction_count", 0)
            channels_used = memory_state.get("customer_profile", {}).get("channels_used", {})
            topics = memory_state.get("long_term_summary", {}).get("main_topics", [])
            summary_text = memory_state.get("long_term_summary", {}).get("summary_text", "")

            print(f"  Memory State:")
            print(f"    Interactions: {interaction_count}")
            print(f"    Channels: {list(channels_used.keys())}")
            print(f"    Topics: {topics[:3]}...")
            print(f"    Summary: {summary_text[:100]}...")

        print()

        results.append({
            "step": msg["step"],
            "channel": msg["channel"],
            "description": msg["description"],
            "ticket_id": result.get("ticket_id", ""),
            "outcome": result.get("outcome", ""),
            "escalated": result.get("escalation_decision", False),
            "escalation_reason": result.get("escalation_reason", ""),
            "memory_updated": result.get("memory_updated", False),
        })

        memory_states.append(memory_state)

    # Validate cross-channel continuity
    print(f"{'=' * 72}")
    print(f"  CROSS-CHANNEL CONTINUITY VALIDATION")
    print(f"{'=' * 72}\n")

    final_memory = memory_states[-1] if memory_states else None

    validation_checks = []

    # Check 1: Memory exists
    memory_exists = final_memory is not None
    validation_checks.append(("Memory file created", memory_exists))
    print(f"  [{'✓' if memory_exists else '✗'}] Memory file created")

    # Check 2: All 3 channels recorded
    channels_recorded = set()
    if final_memory:
        channels_used = final_memory.get("customer_profile", {}).get("channels_used", {})
        channels_recorded = set(channels_used.keys())
    all_channels_present = channels_recorded == {"email", "whatsapp", "web_form"}
    validation_checks.append(("All 3 channels recorded", all_channels_present))
    print(f"  [{'✓' if all_channels_present else '✗'}] All 3 channels recorded: {channels_recorded}")

    # Check 3: Interaction count = 3
    interaction_count = final_memory.get("interaction_count", 0) if final_memory else 0
    correct_count = interaction_count == 3
    validation_checks.append(("Interaction count = 3", correct_count))
    print(f"  [{'✓' if correct_count else '✗'}] Interaction count: {interaction_count} (expected 3)")

    # Check 4: Topics accumulated across channels
    topics = final_memory.get("long_term_summary", {}).get("main_topics", []) if final_memory else []
    has_topics = len(topics) > 0
    validation_checks.append(("Topics accumulated", has_topics))
    print(f"  [{'✓' if has_topics else '✗'}] Topics accumulated: {topics}")

    # Check 5: Sentiment trend tracked
    sentiment_trend = final_memory.get("long_term_summary", {}).get("sentiment_trend", []) if final_memory else []
    has_sentiment = len(sentiment_trend) > 0
    validation_checks.append(("Sentiment trend tracked", has_sentiment))
    print(f"  [{'✓' if has_sentiment else '✗'}] Sentiment trend entries: {len(sentiment_trend)}")

    # Check 6: Escalation triggered at some point (frustrated customer)
    # Note: The 3rd message expresses frustration which may trigger escalation
    # via sentiment or urgency detection, but exact timing depends on analysis
    any_escalation = any(r.get("escalated", False) for r in results)
    validation_checks.append(("Escalation triggered for frustrated customer", any_escalation))
    print(f"  [{'✓' if any_escalation else '✗'}] Escalation triggered: {any_escalation}")

    # Check 7: Memory references prior interactions
    summary_text = final_memory.get("long_term_summary", {}).get("summary_text", "") if final_memory else ""
    references_history = "prior" in summary_text.lower() or "previous" in summary_text.lower() or len(topics) > 1
    validation_checks.append(("References prior interactions", references_history))
    print(f"  [{'✓' if references_history else '✗'}] References prior interactions")

    print()

    # Summary table
    print(f"  CROSS-CHANNEL MEMORY TEST RESULTS")
    print(f"  {'=' * 56}")
    print(f"  {'Step':<6} {'Channel':<12} {'Ticket ID':<28} {'Outcome':<14} {'Escalated'}")
    print(f"  {'-' * 6} {'-' * 12} {'-' * 28} {'-' * 14} {'-' * 10}")

    for r in results:
        escalated_str = "✓" if r["escalated"] else ""
        print(f"  {r['step']:<6} {r['channel']:<12} {r['ticket_id']:<28} "
              f"{r['outcome']:<14} {escalated_str}")

    print()

    all_passed = all(check[1] for check in validation_checks)

    if all_passed:
        print("  All cross-channel memory tests PASSED.")
    else:
        failed = [check[0] for check in validation_checks if not check[1]]
        print(f"  {len(failed)} test(s) FAILED: {', '.join(failed)}")

    print(f"{'=' * 72}\n")

    return {
        "results": results,
        "memory_states": memory_states,
        "final_memory": final_memory,
        "validation_checks": validation_checks,
        "all_passed": all_passed,
    }


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _load_memory_state(customer_id: str) -> dict | None:
    """Load memory state for a customer."""
    memory_path = Path("data") / "memory" / f"{customer_id}_memory.json"
    if not memory_path.exists():
        return None
    try:
        with open(memory_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_all_channel_tests() -> dict:
    """Run all channel comparison and cross-channel memory tests."""
    print("\n" + "=" * 72)
    print("  TASK-022: CHANNEL COMPARISON AND CROSS-CHANNEL MEMORY TEST")
    print("=" * 72)

    comparison_results = run_same_message_channel_comparison()
    memory_results = run_cross_channel_memory_test()

    # Combined summary
    print("=" * 72)
    print("  OVERALL SUMMARY")
    print("=" * 72)
    print()

    comparison_passed = comparison_results["all_passed"]
    memory_passed = memory_results["all_passed"]
    overall_passed = comparison_passed and memory_passed

    print(f"  Channel Comparison Tests:")
    print(f"    Tests Run:     {comparison_results['test_count']}")
    print(f"    Status:        {'PASS' if comparison_passed else 'FAIL'}")
    print()

    print(f"  Cross-Channel Memory Tests:")
    print(f"    Validation Checks: {len(memory_results['validation_checks'])}")
    print(f"    Passed:            {sum(1 for c in memory_results['validation_checks'] if c[1])}")
    print(f"    Status:            {'PASS' if memory_passed else 'FAIL'}")
    print()

    print(f"  Overall Status: {'ALL TESTS PASSED' if overall_passed else 'SOME TESTS FAILED'}")
    print()
    print("=" * 72 + "\n")

    return {
        "comparison": comparison_results,
        "memory": memory_results,
        "overall_passed": overall_passed,
    }


if __name__ == "__main__":
    summary = run_all_channel_tests()
    sys.exit(0 if summary["overall_passed"] else 1)
