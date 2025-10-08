"""
Custom rules engine for configurable code review rules.
"""
import yaml
import re
import logging
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class RulesEngine:
    """Load and apply custom review rules from YAML configuration."""
    
    def __init__(self, config_file: Optional[str] = None):
        self.rules = {
            "security": [],
            "quality": [],
            "custom": []
        }
        
        if config_file:
            self.load_rules(config_file)
    
    def load_rules(self, config_file: str):
        """Load rules from YAML configuration file."""
        try:
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)
            
            # Load security rules
            if 'security_rules' in config:
                self.rules['security'] = config['security_rules']
            
            # Load quality rules
            if 'quality_rules' in config:
                self.rules['quality'] = config['quality_rules']
            
            # Load custom rules
            if 'custom_rules' in config:
                self.rules['custom'] = config['custom_rules']
            
            logger.info(f"Loaded {len(self.rules['security'])} security rules, "
                       f"{len(self.rules['quality'])} quality rules, "
                       f"{len(self.rules['custom'])} custom rules")
            
        except Exception as e:
            logger.error(f"Error loading rules: {e}")
            raise
    
    def apply_rules(self, content: str, filename: str) -> List[Dict]:
        """Apply all rules to content and return issues found."""
        issues = []
        
        # Apply security rules
        issues.extend(self._apply_rule_set(content, filename, self.rules['security'], 'security'))
        
        # Apply quality rules
        issues.extend(self._apply_rule_set(content, filename, self.rules['quality'], 'quality'))
        
        # Apply custom rules
        issues.extend(self._apply_rule_set(content, filename, self.rules['custom'], 'custom'))
        
        return issues
    
    def _apply_rule_set(
        self,
        content: str,
        filename: str,
        rules: List[Dict],
        rule_type: str
    ) -> List[Dict]:
        """Apply a set of rules to content."""
        issues = []
        lines = content.split('\n')
        
        for rule in rules:
            # Check if rule applies to this file
            if not self._rule_applies_to_file(rule, filename):
                continue
            
            pattern = rule.get('pattern')
            if not pattern:
                continue
            
            # Check each line
            for line_num, line in enumerate(lines, 1):
                try:
                    if re.search(pattern, line, re.IGNORECASE if rule.get('case_insensitive', False) else 0):
                        issues.append({
                            'type': rule_type,
                            'severity': rule.get('severity', 'medium'),
                            'line': line_num,
                            'message': rule.get('message', 'Custom rule violation'),
                            'code': line.strip(),
                            'rule_id': rule.get('id', 'custom'),
                            'recommendation': rule.get('recommendation', '')
                        })
                except re.error as e:
                    logger.warning(f"Invalid regex pattern in rule: {pattern} - {e}")
        
        return issues
    
    def _rule_applies_to_file(self, rule: Dict, filename: str) -> bool:
        """Check if rule should be applied to this file."""
        # Check file extensions
        if 'file_extensions' in rule:
            file_ext = Path(filename).suffix
            if file_ext not in rule['file_extensions']:
                return False
        
        # Check file patterns
        if 'file_patterns' in rule:
            if not any(re.search(pattern, filename) for pattern in rule['file_patterns']):
                return False
        
        # Check exclude patterns
        if 'exclude_patterns' in rule:
            if any(re.search(pattern, filename) for pattern in rule['exclude_patterns']):
                return False
        
        return True
    
    def get_rule_stats(self) -> Dict:
        """Get statistics about loaded rules."""
        return {
            'security_rules': len(self.rules['security']),
            'quality_rules': len(self.rules['quality']),
            'custom_rules': len(self.rules['custom']),
            'total_rules': sum(len(r) for r in self.rules.values())
        }


# Example rules configuration
EXAMPLE_RULES_CONFIG = """
# Custom Code Review Rules Configuration

security_rules:
  - id: "hardcoded-credentials"
    pattern: "(password|secret|api_key)\\s*=\\s*['\\\"][^'\\\"]+['\\\"]"
    severity: "high"
    message: "Potential hardcoded credentials detected"
    recommendation: "Use environment variables or secure vaults"
    file_extensions: [".py", ".js", ".ts", ".go"]
  
  - id: "sql-injection"
    pattern: "execute\\(.*%.*\\)"
    severity: "high"
    message: "Potential SQL injection vulnerability"
    recommendation: "Use parameterized queries"
    file_extensions: [".py", ".js", ".php"]

quality_rules:
  - id: "long-line"
    pattern: "^.{121,}$"
    severity: "low"
    message: "Line exceeds 120 characters"
    recommendation: "Break long lines for better readability"
  
  - id: "todo-comment"
    pattern: "#\\s*TODO|//\\s*TODO"
    severity: "low"
    message: "TODO comment found"
    recommendation: "Consider creating a ticket for this"
  
  - id: "console-log"
    pattern: "console\\.log\\("
    severity: "medium"
    message: "Console.log statement found"
    recommendation: "Remove debug statements before production"
    file_extensions: [".js", ".jsx", ".ts", ".tsx"]

custom_rules:
  - id: "company-specific-pattern"
    pattern: "oldDeprecatedFunction\\("
    severity: "high"
    message: "Usage of deprecated company function"
    recommendation: "Use newApprovedFunction() instead"
    file_patterns: ["src/.*\\.py"]
    exclude_patterns: ["test.*", ".*_test\\.py"]
"""


def create_example_rules_file(filename: str = "rules.yaml"):
    """Create an example rules configuration file."""
    with open(filename, 'w') as f:
        f.write(EXAMPLE_RULES_CONFIG)
    logger.info(f"Created example rules file: {filename}")

