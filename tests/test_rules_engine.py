"""
Tests for custom rules engine.
"""
import pytest
import tempfile
import os
from rules_engine import RulesEngine


class TestRulesEngine:
    """Test suite for RulesEngine."""
    
    @pytest.fixture
    def sample_rules_file(self):
        """Create a temporary rules file."""
        rules_content = """
security_rules:
  - id: "test-hardcoded-password"
    pattern: "password\\s*=\\s*['\\\"]"
    severity: "high"
    message: "Hardcoded password detected"
    file_extensions: [".py"]

quality_rules:
  - id: "test-todo"
    pattern: "TODO"
    severity: "low"
    message: "TODO comment found"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(rules_content)
            temp_file = f.name
        
        yield temp_file
        
        # Cleanup
        os.unlink(temp_file)
    
    def test_load_rules(self, sample_rules_file):
        """Test loading rules from file."""
        engine = RulesEngine(sample_rules_file)
        
        assert len(engine.rules['security']) > 0
        assert len(engine.rules['quality']) > 0
    
    def test_apply_security_rule(self, sample_rules_file):
        """Test applying security rules."""
        engine = RulesEngine(sample_rules_file)
        
        code = '''
def login():
    password = "admin123"
    return password
'''
        
        issues = engine.apply_rules(code, "test.py")
        
        assert len(issues) > 0
        assert any(issue['type'] == 'security' for issue in issues)
    
    def test_apply_quality_rule(self, sample_rules_file):
        """Test applying quality rules."""
        engine = RulesEngine(sample_rules_file)
        
        code = '''
def process():
    # TODO: implement this
    pass
'''
        
        issues = engine.apply_rules(code, "test.py")
        
        assert len(issues) > 0
        assert any('TODO' in issue['message'] for issue in issues)
    
    def test_get_rule_stats(self, sample_rules_file):
        """Test getting rule statistics."""
        engine = RulesEngine(sample_rules_file)
        stats = engine.get_rule_stats()
        
        assert 'total_rules' in stats
        assert stats['total_rules'] > 0

