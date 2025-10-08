"""
Tests for static code analyzer.
"""
import pytest
from static_analyzer import StaticAnalyzer


class TestStaticAnalyzer:
    """Test suite for StaticAnalyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return StaticAnalyzer()
    
    def test_detect_hardcoded_password(self, analyzer):
        """Test detection of hardcoded passwords."""
        code = '''
def login():
    password = "admin123"
    return password
'''
        result = analyzer.analyze_file("test.py", code)
        
        assert result['security_issues']
        assert any('password' in issue['message'].lower() for issue in result['security_issues'])
    
    def test_detect_eval_usage(self, analyzer):
        """Test detection of eval() usage."""
        code = '''
def execute_code(code_string):
    result = eval(code_string)
    return result
'''
        result = analyzer.analyze_file("test.py", code)
        
        assert result['security_issues']
        assert any('eval' in issue['message'].lower() for issue in result['security_issues'])
    
    def test_detect_print_statement(self, analyzer):
        """Test detection of print statements."""
        code = '''
def debug_function():
    print("Debug message")
    return True
'''
        result = analyzer.analyze_file("test.py", code)
        
        assert result['quality_issues']
        assert any('print' in issue['message'].lower() for issue in result['quality_issues'])
    
    def test_clean_code_no_issues(self, analyzer):
        """Test that clean code produces no security issues."""
        code = '''
import logging

logger = logging.getLogger(__name__)

def process_data(data):
    \"\"\"Process incoming data.\"\"\"
    logger.info(f"Processing {len(data)} items")
    return [item.strip() for item in data]
'''
        result = analyzer.analyze_file("test.py", code)
        
        # Should have no security issues
        assert len(result['security_issues']) == 0
    
    def test_get_summary_stats(self, analyzer):
        """Test summary statistics generation."""
        results = [
            {"issues": [1, 2, 3], "security_issues": [1], "quality_issues": [2], "linter_issues": []},
            {"issues": [1, 2], "security_issues": [], "quality_issues": [1, 2], "linter_issues": []}
        ]
        
        stats = analyzer.get_summary_stats(results)
        
        assert stats['total_issues'] == 5
        assert stats['security_issues'] == 1
        assert stats['quality_issues'] == 4
        assert stats['files_analyzed'] == 2

