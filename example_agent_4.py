"""Example usage of the AIRA Fix Agent (Agent 4).

This script demonstrates how to use the FixAgent to automatically generate
code fixes and create Pull Requests or escalate to Slack.
"""

import sys
import os
import io

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.agent_4_fix import FixAgent
from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.patch_generator import PatchGenerator
from utils.slack_client import SlackClient


def print_separator(char="=", length=80):
    """Print a separator line."""
    print(char * length)


def print_fix_result(result):
    """Pretty print fix results."""
    print_separator()
    print("FIX AGENT RESULTS")
    print_separator()
    
    action = result.get("action", "unknown")
    print(f"\n🎯 Action: {action.upper()}")
    
    if action == "auto_pr":
        print(f"\n✅ Pull Request Created Successfully!")
        print(f"\n📋 Details:")
        print(f"   Branch: {result.get('branch_name', 'N/A')}")
        print(f"   PR URL: {result.get('pr_url', 'N/A')}")
        print(f"   Commit SHA: {result.get('commit_sha', 'N/A')}")
        
        print(f"\n📝 Patch Summary:")
        print(f"   {result.get('patch_summary', 'N/A')}")
        
        print(f"\n🧪 Tests Generated:")
        tests = result.get('tests_generated', [])
        if tests:
            for test in tests:
                print(f"   - {test}")
        else:
            print("   - None")
        
        print(f"\n📊 Confidence Score:")
        confidence = result.get('confidence_score', 0.0)
        confidence_pct = confidence * 100
        
        if confidence >= 0.90:
            emoji = "🟢"
            level = "High"
        elif confidence >= 0.85:
            emoji = "🟡"
            level = "Good"
        else:
            emoji = "🟠"
            level = "Moderate"
        
        print(f"   {emoji} {confidence_pct:.1f}% ({level})")
        
        print(f"\n✓ Validation: {'Passed' if result.get('validation_passed') else 'Failed'}")
        
    elif action == "escalated":
        print(f"\n⚠️  Incident Escalated to Slack")
        print(f"\n📋 Details:")
        print(f"   Reason: {result.get('reason', 'N/A')}")
        print(f"   Slack Message ID: {result.get('slack_message_ts', 'N/A')}")
        print(f"   Confidence: {result.get('confidence_score', 0.0):.1%}")
        print(f"   Validation: {'Passed' if result.get('validation_passed') else 'Failed'}")
    
    print_separator()


def example_1_auto_fix():
    """Example 1: High confidence fix - should create PR."""
    print("\n" + "=" * 80)
    print("EXAMPLE 1: High Confidence Fix (Auto-PR)")
    print("=" * 80)
    
    diagnosis_output = {
        "root_cause_summary": "The user object is None when accessing user.id.",
        "affected_files": ["app/services/user_service.py"],
        "affected_functions": ["get_user_name"],
        "suggested_fix_type": "Add null check before accessing user.id",
        "fix_description": "Validate user is not None before dereferencing.",
        "confidence_score": 0.93,
        "severity": "P1",
        "service_name": "user-service",
    }
    
    return diagnosis_output


def example_2_low_confidence():
    """Example 2: Low confidence - should escalate."""
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Low Confidence (Escalation)")
    print("=" * 80)
    
    diagnosis_output = {
        "root_cause_summary": "Complex race condition in async handler.",
        "affected_files": ["app/handlers/async_processor.py"],
        "affected_functions": ["process_batch"],
        "suggested_fix_type": "Add synchronization primitives",
        "fix_description": "Implement proper locking mechanism.",
        "confidence_score": 0.72,  # Below threshold
        "severity": "P2",
        "service_name": "async-service",
    }
    
    return diagnosis_output


def example_3_unsafe_file():
    """Example 3: Unsafe file (auth) - should escalate."""
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Unsafe File Pattern (Escalation)")
    print("=" * 80)
    
    diagnosis_output = {
        "root_cause_summary": "Missing permission check in authentication handler.",
        "affected_files": ["app/auth/permissions.py"],  # Unsafe pattern
        "affected_functions": ["check_permissions"],
        "suggested_fix_type": "Add role validation",
        "fix_description": "Validate user role before granting access.",
        "confidence_score": 0.95,  # High confidence but unsafe file
        "severity": "P1",
        "service_name": "auth-service",
    }
    
    return diagnosis_output


def example_4_critical_severity():
    """Example 4: P0 severity - should escalate."""
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Critical Severity P0 (Escalation)")
    print("=" * 80)
    
    diagnosis_output = {
        "root_cause_summary": "Database connection pool exhausted.",
        "affected_files": ["app/database/connection.py"],
        "affected_functions": ["get_connection"],
        "suggested_fix_type": "Increase pool size and add timeout",
        "fix_description": "Configure connection pool with larger size.",
        "confidence_score": 0.91,
        "severity": "P0",  # Critical - requires human review
        "service_name": "database-service",
    }
    
    return diagnosis_output


def main():
    """Run example scenarios."""
    print_separator("=")
    print("AIRA FIX AGENT (AGENT 4) - EXAMPLE USAGE")
    print_separator("=")
    print("\nThis script demonstrates the FixAgent with various scenarios.")
    print("Note: Using mock implementations for GitHub, LLM, and Slack clients.")
    
    # Initialize clients
    print("\n🔧 Initializing clients...")
    github_client = GitHubClient(
        repo_owner="example-org",
        repo_name="example-repo",
    )
    llm_client = LLMClient(provider="openai", model="gpt-4")
    patch_generator = PatchGenerator()
    slack_client = SlackClient()
    
    # Initialize agent
    print("🤖 Initializing FixAgent...")
    agent = FixAgent(
        github_client=github_client,
        llm_client=llm_client,
        patch_generator=patch_generator,
        slack_client=slack_client,
        auto_fix_threshold=0.85,
        max_files=3,
        max_changed_lines=500,
    )
    
    # Run examples
    examples = [
        ("High Confidence Auto-Fix", example_1_auto_fix),
        ("Low Confidence Escalation", example_2_low_confidence),
        ("Unsafe File Escalation", example_3_unsafe_file),
        ("Critical Severity Escalation", example_4_critical_severity),
    ]
    
    for name, example_func in examples:
        diagnosis_output = example_func()
        
        print(f"\n🔍 Running Fix Agent for: {name}")
        print(f"   Root Cause: {diagnosis_output['root_cause_summary'][:60]}...")
        print(f"   Confidence: {diagnosis_output['confidence_score']:.1%}")
        print(f"   Severity: {diagnosis_output['severity']}")
        print(f"   Files: {', '.join(diagnosis_output['affected_files'])}")
        
        result = agent.run(diagnosis_output)
        print_fix_result(result)
        
        input("\nPress Enter to continue to next example...")
    
    print("\n" + "=" * 80)
    print("✅ All examples completed!")
    print("=" * 80)
    print("\nKey Features Demonstrated:")
    print("  ✓ Auto-fix decision routing")
    print("  ✓ Confidence threshold checking")
    print("  ✓ Unsafe file pattern detection")
    print("  ✓ Severity-based escalation")
    print("  ✓ Code patch generation")
    print("  ✓ Test generation")
    print("  ✓ GitHub PR creation")
    print("  ✓ Slack escalation")
    print("  ✓ Patch validation")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

# Made with Bob
