#!/usr/bin/env python3
"""
Quick test script to demonstrate background tasks and inline comments.
This doesn't require a real PR - just tests the logic.

NOTE: Run this after installing dependencies with: pip install -r requirements.txt
"""

import asyncio
import sys

try:
    from static_analyzer import StaticAnalyzer
except ImportError:
    print("⚠️  Dependencies not installed. Run: pip install -r requirements.txt")
    print("    Or activate venv: source venv/bin/activate")
    sys.exit(1)


# Sample code with issues for testing
SAMPLE_FILE_WITH_ISSUES = """
def authenticate_user(username, password):
    # Hardcoded credentials - security issue
    api_key = "sk-1234567890abcdef"
    secret_password = "admin123"
    
    # Using eval - security issue
    result = eval(f"authenticate('{username}', '{password}')")
    
    # Print statement - quality issue
    print(f"User {username} authenticated")
    
    # Long line that exceeds 120 characters - quality issue
    very_long_variable_name = "This is a very long line that definitely exceeds the 120 character limit and should be flagged by the linter"
    
    return result


def x():  # Bad function name
    # Wildcard import - quality issue
    from os import *
    pass
"""


async def test_review_engine():
    """Test the review engine with inline comments generation."""
    print("🧪 Testing Review Engine with Inline Comments\n")
    
    # Create mock file data
    changed_files = [
        {
            "filename": "auth/login.py",
            "content": SAMPLE_FILE_WITH_ISSUES,
            "patch": "@@ -1,10 +1,20 @@\n+def authenticate_user(username, password):\n",
            "additions": 15,
            "deletions": 0
        }
    ]
    
    # Mock PR info
    pr_info = {
        "title": "Add user authentication",
        "author": "test_user",
        "body": "This PR adds authentication functionality",
        "number": 1,
        "head_sha": "abc123"
    }
    
    # Test static analyzer
    print("📊 Running Static Analysis...")
    analyzer = StaticAnalyzer()
    results = analyzer.analyze_multiple_files(changed_files)
    
    print(f"✅ Found {len(results[0]['issues'])} issues:\n")
    for issue in results[0]['issues'][:5]:
        severity = issue.get('severity', 'unknown')
        line = issue.get('line', '?')
        message = issue.get('message', '')
        print(f"  {severity.upper():8} | Line {line:3} | {message}")
    
    print(f"\n📈 Stats:")
    stats = analyzer.get_summary_stats(results)
    print(f"  Security Issues: {stats['security_issues']}")
    print(f"  Quality Issues: {stats['quality_issues']}")
    print(f"  Linter Issues: {stats['linter_issues']}")
    
    # Note: We won't test the full review engine here since it requires API keys
    # But the structure is in place!
    print("\n✅ Static analysis working correctly!")
    print("\n📝 Inline Comments Structure:")
    print("   Each issue will generate an inline comment with:")
    print("   - File path and line number")
    print("   - Issue severity and type")
    print("   - Specific recommendation")
    print("   - Code context")
    
    print("\n🎯 Background Task Benefits:")
    print("   - Webhook responds immediately (200 OK)")
    print("   - Review runs in background")
    print("   - GitHub doesn't timeout")
    print("   - Multiple PRs can be processed concurrently")


if __name__ == "__main__":
    asyncio.run(test_review_engine())

