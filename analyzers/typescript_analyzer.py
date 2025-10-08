"""
TypeScript code analyzer.
"""
import logging
from typing import Dict, List, Optional
from analyzers.javascript_analyzer import JavaScriptAnalyzer

logger = logging.getLogger(__name__)


class TypeScriptAnalyzer(JavaScriptAnalyzer):
    """Analyze TypeScript code - extends JavaScript analyzer."""
    
    def __init__(self):
        super().__init__()
        
        # TypeScript-specific patterns
        self.ts_patterns = [
            (r':\s*any\b', "Avoid using 'any' type - defeats purpose of TypeScript"),
            (r'as\s+any\b', "Type assertion to 'any' - reduces type safety"),
            (r'@ts-ignore', "@ts-ignore comment - fix the underlying type issue instead"),
            (r'@ts-nocheck', "@ts-nocheck - entire file ignores type checking"),
            (r'\/\/\s*@ts-expect-error', "@ts-expect-error - ensure this is necessary"),
            (r'!\s*[;\)]', "Non-null assertion operator (!) - ensure value is not null/undefined"),
            (r'<\w+>', "Type assertion with <> syntax - prefer 'as' syntax"),
            (r'enum\s+\w+\s*\{[^}]*\}', "Consider using const enum or union types instead of enum"),
        ]
        
        self.ts_quality_patterns = [
            (r'interface\s+I[A-Z]', "Interface name starts with 'I' - not recommended in TypeScript"),
            (r'public\s+\w+', "Explicit 'public' modifier - redundant in TypeScript"),
            (r'constructor\s*\([^)]*private', "Private constructor parameters - ensure intentional"),
            (r'namespace\s+', "Using namespace - prefer ES modules"),
            (r'module\s+', "Using module - prefer ES modules"),
            (r'require\(', "Using require() - prefer ES6 import"),
            (r'export\s*=', "Using export = syntax - prefer ES6 exports"),
        ]
    
    def analyze_file(self, filename: str, content: Optional[str]) -> Dict:
        """Analyze a TypeScript file."""
        # Get JavaScript analysis first
        results = super().analyze_file(filename, content)
        
        if not content:
            return results
        
        # Add TypeScript-specific checks
        ts_issues = self._check_typescript_patterns(content, filename)
        results["quality_issues"].extend(ts_issues)
        
        ts_quality_issues = self._check_typescript_quality(content, filename)
        results["quality_issues"].extend(ts_quality_issues)
        
        # Check for type coverage
        type_issues = self._check_type_coverage(content, filename)
        results["quality_issues"].extend(type_issues)
        
        # Recombine all issues
        results["issues"] = (
            results["security_issues"] +
            results["quality_issues"] +
            results["linter_issues"]
        )
        
        return results
    
    def _check_typescript_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check TypeScript-specific patterns."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.ts_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": line_num,
                        "message": f"TypeScript: {message}",
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_typescript_quality(self, content: str, filename: str) -> List[Dict]:
        """Check TypeScript quality patterns."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.ts_quality_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "low",
                        "line": line_num,
                        "message": f"TypeScript: {message}",
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_type_coverage(self, content: str, filename: str) -> List[Dict]:
        """Check for missing type annotations."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Check for untyped function parameters
            if re.search(r'function\s+\w+\s*\([^)]*\w+\s*[,)]', line):
                if not re.search(r':\s*\w+', line):
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": line_num,
                        "message": "TypeScript: Function parameter missing type annotation",
                        "code": line.strip()
                    })
            
            # Check for untyped function return
            if re.search(r'function\s+\w+\s*\([^)]*\)\s*\{', line):
                if not re.search(r'\)\s*:\s*\w+', line):
                    issues.append({
                        "type": "quality",
                        "severity": "low",
                        "line": line_num,
                        "message": "TypeScript: Function missing return type annotation",
                        "code": line.strip()
                    })
        
        return issues


import re

