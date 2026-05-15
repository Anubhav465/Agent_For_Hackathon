"""Example usage of the AIRA Diagnosis Agent.

This script demonstrates how to use the DiagnosisAgent to analyze errors
and generate diagnostic reports.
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

from agents.agent_3_diagnosis import DiagnosisAgent
from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.stack_parser import StackTraceParser


def print_separator(char="=", length=80):
    """Print a separator line."""
    print(char * length)


def print_diagnosis_result(result):
    """Pretty print diagnosis results."""
    print_separator()
    print("DIAGNOSIS RESULTS")
    print_separator()
    
    print(f"\n📋 Root Cause:")
    print(f"   {result['root_cause_summary']}")
    
    print(f"\n📁 Affected Files:")
    if result['affected_files']:
        for file in result['affected_files']:
            print(f"   - {file}")
    else:
        print("   - None identified")
    
    print(f"\n🔧 Suggested Fix:")
    print(f"   {result['suggested_fix_type']}")
    
    print(f"\n📊 Confidence Score:")
    confidence = result['confidence_score']
    confidence_pct = confidence * 100
    
    if confidence >= 0.90:
        emoji = "🟢"
        level = "High"
    elif confidence >= 0.85:
        emoji = "🟡"
        level = "Good"
    elif confidence >= 0.70:
        emoji = "🟠"
        level = "Moderate"
    else:
        emoji = "🔴"
        level = "Low"
    
    print(f"   {emoji} {confidence_pct:.1f}% ({level})")
    
    if result.get('context_code_snippets'):
        print(f"\n💡 Code Snippets:")
        for i, snippet in enumerate(result['context_code_snippets'], 1):
            print(f"\n   {i}. {snippet}")
    
    print_separator()


def example_1_null_pointer():
    """Example 1: NullPointerException / AttributeError."""
    print("\n" + "=" * 80)
    print("EXAMPLE 1: Null Pointer / AttributeError")
    print("=" * 80)
    
    triage_output = {
        "error_message": "AttributeError: 'NoneType' object has no attribute 'id'",
        "stack_trace": """Traceback (most recent call last):
  File "app/services/user_service.py", line 42, in get_user_name
    return f"{user['first_name']} {user['last_name']}"
  File "app/services/user_service.py", line 25, in get_user_by_id
    user = self.db.query("SELECT * FROM users WHERE id = ?", user_id)
AttributeError: 'NoneType' object has no attribute 'id'""",
        "severity": "P1",
        "service_name": "user-service",
        "confidence_score": 0.92,
    }
    
    return triage_output


def example_2_key_error():
    """Example 2: KeyError in dictionary access."""
    print("\n" + "=" * 80)
    print("EXAMPLE 2: KeyError in Dictionary Access")
    print("=" * 80)
    
    triage_output = {
        "error_message": "KeyError: 'email'",
        "stack_trace": """Traceback (most recent call last):
  File "app/api/user_handler.py", line 78, in update_profile
    email = request_data['email']
  File "app/api/user_handler.py", line 65, in validate_request
    return data['email']
KeyError: 'email'""",
        "severity": "P2",
        "service_name": "api-gateway",
        "confidence_score": 0.88,
    }
    
    return triage_output


def example_3_index_error():
    """Example 3: IndexError in array access."""
    print("\n" + "=" * 80)
    print("EXAMPLE 3: IndexError in Array Access")
    print("=" * 80)
    
    triage_output = {
        "error_message": "IndexError: list index out of range",
        "stack_trace": """Traceback (most recent call last):
  File "app/utils/parser.py", line 156, in parse_response
    first_item = items[0]
  File "app/utils/parser.py", line 142, in extract_items
    return response['data']['items']
IndexError: list index out of range""",
        "severity": "P2",
        "service_name": "data-processor",
        "confidence_score": 0.85,
    }
    
    return triage_output


def example_4_no_stack_trace():
    """Example 4: Error with no parseable stack trace."""
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Error with No Stack Trace (Fallback Mode)")
    print("=" * 80)
    
    triage_output = {
        "error_message": "Connection timeout after 30 seconds",
        "stack_trace": "No stack trace available",
        "severity": "P1",
        "service_name": "payment-service",
        "confidence_score": 0.75,
    }
    
    return triage_output


def main():
    """Run example scenarios."""
    print_separator("=")
    print("AIRA DIAGNOSIS AGENT - EXAMPLE USAGE")
    print_separator("=")
    print("\nThis script demonstrates the DiagnosisAgent with various error scenarios.")
    print("Note: Using mock implementations for GitHub and LLM clients.")
    
    # Initialize clients
    print("\n🔧 Initializing clients...")
    github_client = GitHubClient(
        repo_owner="example-org",
        repo_name="example-repo",
    )
    llm_client = LLMClient(provider="openai", model="gpt-4")
    stack_parser = StackTraceParser()
    
    # Initialize agent
    print("🤖 Initializing DiagnosisAgent...")
    agent = DiagnosisAgent(
        github_client=github_client,
        llm_client=llm_client,
        stack_parser=stack_parser,
        max_frames=2,
        token_budget=2000,
        cache_ttl_seconds=300,
    )
    
    # Run examples
    examples = [
        ("Null Pointer Error", example_1_null_pointer),
        ("KeyError", example_2_key_error),
        ("IndexError", example_3_index_error),
        ("No Stack Trace", example_4_no_stack_trace),
    ]
    
    for name, example_func in examples:
        triage_output = example_func()
        
        print(f"\n🔍 Running diagnosis for: {name}")
        print(f"   Error: {triage_output['error_message']}")
        print(f"   Severity: {triage_output['severity']}")
        print(f"   Service: {triage_output['service_name']}")
        
        result = agent.run(triage_output)
        print_diagnosis_result(result)
        
        input("\nPress Enter to continue to next example...")
    
    print("\n" + "=" * 80)
    print("✅ All examples completed!")
    print("=" * 80)
    print("\nKey Features Demonstrated:")
    print("  ✓ Stack trace parsing")
    print("  ✓ Frame filtering (excluding framework code)")
    print("  ✓ Progressive context expansion")
    print("  ✓ LLM-based diagnosis")
    print("  ✓ Confidence scoring")
    print("  ✓ Fallback diagnosis for unparseable traces")
    print("  ✓ Code context caching")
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
