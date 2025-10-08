"""
Go language code analyzer.
"""
import logging
import re
import subprocess
import tempfile
import os
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class GoAnalyzer:
    """Analyze Go code for issues and best practices."""
    
    def __init__(self):
        self.security_patterns = [
            (r'os\.Exec\(', "os.Exec usage - ensure command is safe and not user-controlled"),
            (r'exec\.Command\([^)]*\+', "Command concatenation - potential command injection"),
            (r'unsafe\.Pointer', "Using unsafe.Pointer - breaks Go's type safety"),
            (r'crypto/md5', "MD5 is cryptographically broken - use SHA256 or better"),
            (r'crypto/sha1', "SHA1 is deprecated - use SHA256 or better"),
            (r'math/rand\.Seed', "Using math/rand for security - use crypto/rand instead"),
            (r'\.innerHTML\s*=', "Setting innerHTML - potential XSS in WebAssembly"),
            (r'sql\.Query\([^)]*\+', "SQL query concatenation - use parameterized queries"),
            (r'fmt\.Sprintf.*SELECT', "SQL query with string formatting - use parameterized queries"),
        ]
        
        self.quality_patterns = [
            (r'panic\(', "Using panic() - consider returning error instead"),
            (r'recover\(\)', "Using recover() - ensure it's in deferred function"),
            (r'\/\/\s*TODO', "TODO comment - consider addressing"),
            (r'\/\/\s*FIXME', "FIXME comment - needs attention"),
            (r'\/\/\s*HACK', "HACK comment - consider refactoring"),
            (r'fmt\.Print', "Using fmt.Print - use structured logging instead"),
            (r'log\.Fatal', "Using log.Fatal - consider returning error"),
            (r'time\.Sleep\(.*Second', "Long time.Sleep - consider context with timeout"),
            (r'for\s+\{', "Infinite loop - ensure there's a break condition"),
            (r'select\s*\{[^}]*\}', "Select without default - may block forever"),
        ]
        
        self.error_handling_patterns = [
            (r'_,\s*_\s*:?=', "Ignoring multiple return values including error"),
            (r'err\s*:?=.*\n\s*(?!if)', "Error not checked immediately after assignment"),
            (r'if\s+err\s*!=\s*nil\s*\{\s*\}', "Empty error handling block"),
            (r'errors\.New\(""\)', "Empty error message"),
        ]
    
    def analyze_file(self, filename: str, content: Optional[str]) -> Dict:
        """Analyze a Go file."""
        results = {
            "filename": filename,
            "issues": [],
            "security_issues": [],
            "quality_issues": [],
            "linter_issues": []
        }
        
        if not content:
            return results
        
        # Pattern-based checks
        security_issues = self._check_security_patterns(content, filename)
        results["security_issues"].extend(security_issues)
        
        quality_issues = self._check_quality_patterns(content, filename)
        results["quality_issues"].extend(quality_issues)
        
        # Error handling checks
        error_issues = self._check_error_handling(content, filename)
        results["quality_issues"].extend(error_issues)
        
        # Check Go idioms
        idiom_issues = self._check_go_idioms(content, filename)
        results["quality_issues"].extend(idiom_issues)
        
        # Try to run golangci-lint if available
        linter_issues = self._run_golangci_lint(content, filename)
        results["linter_issues"].extend(linter_issues)
        
        # Combine all issues
        results["issues"] = (
            results["security_issues"] +
            results["quality_issues"] +
            results["linter_issues"]
        )
        
        return results
    
    def _check_security_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check for security issues."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.security_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "security",
                        "severity": "high",
                        "line": line_num,
                        "message": message,
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_quality_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check for code quality issues."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.quality_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": line_num,
                        "message": message,
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_error_handling(self, content: str, filename: str) -> List[Dict]:
        """Check for error handling issues."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.error_handling_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "high",
                        "line": line_num,
                        "message": f"Error handling: {message}",
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_go_idioms(self, content: str, filename: str) -> List[Dict]:
        """Check for Go idioms and best practices."""
        issues = []
        lines = content.split('\n')
        
        # Check for proper naming
        for line_num, line in enumerate(lines, 1):
            # Check for non-idiomatic variable names
            if re.search(r'\b[a-z]+_[a-z]+\b', line) and 'import' not in line:
                if not re.search(r'//.*snake_case', line):  # Allow if explained in comment
                    issues.append({
                        "type": "quality",
                        "severity": "low",
                        "line": line_num,
                        "message": "Go style: Use camelCase instead of snake_case for variable names",
                        "code": line.strip()
                    })
            
            # Check for getter/setter naming
            if re.match(r'func\s+Get[A-Z]', line):
                issues.append({
                    "type": "quality",
                    "severity": "low",
                    "line": line_num,
                    "message": "Go style: Getters shouldn't be named GetX - just use X()",
                    "code": line.strip()
                })
            
            # Check for long functions
            if re.match(r'^func\s+', line):
                # This is simplified - full implementation would track braces
                pass
        
        return issues
    
    def _run_golangci_lint(self, content: str, filename: str) -> List[Dict]:
        """Run golangci-lint on the code."""
        issues = []
        
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.go', delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            
            try:
                # Try to run golangci-lint
                result = subprocess.run(
                    ['golangci-lint', 'run', '--out-format=json', tmp_path],
                    capture_output=True,
                    text=True,
                    timeout=15
                )
                
                if result.stdout:
                    import json
                    try:
                        lint_results = json.loads(result.stdout)
                        
                        for issue in lint_results.get('Issues', []):
                            issues.append({
                                "type": "linter",
                                "severity": "medium",
                                "line": issue.get('Pos', {}).get('Line', 1),
                                "message": f"golangci-lint ({issue.get('FromLinter', '')}): {issue.get('Text', '')}",
                                "tool": "golangci-lint"
                            })
                    except json.JSONDecodeError:
                        pass
            
            except subprocess.TimeoutExpired:
                logger.warning(f"golangci-lint timeout for {filename}")
            except FileNotFoundError:
                logger.debug("golangci-lint not available")
            except Exception as e:
                logger.debug(f"golangci-lint error: {e}")
            finally:
                # Clean up
                try:
                    os.unlink(tmp_path)
                except:
                    pass
        
        except Exception as e:
            logger.warning(f"Error running golangci-lint: {e}")
        
        return issues
    
    def get_summary_stats(self, analysis_results: List[Dict]) -> Dict:
        """Get summary statistics from analysis results."""
        total_issues = 0
        security_count = 0
        quality_count = 0
        linter_count = 0
        
        for result in analysis_results:
            total_issues += len(result["issues"])
            security_count += len(result["security_issues"])
            quality_count += len(result["quality_issues"])
            linter_count += len(result["linter_issues"])
        
        return {
            "total_issues": total_issues,
            "security_issues": security_count,
            "quality_issues": quality_count,
            "linter_issues": linter_count,
            "files_analyzed": len(analysis_results)
        }

