"""
JavaScript/Node.js code analyzer.
"""
import logging
import re
import subprocess
import tempfile
import os
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class JavaScriptAnalyzer:
    """Analyze JavaScript code for issues and best practices."""
    
    def __init__(self):
        self.security_patterns = [
            (r'\beval\s*\(', "Avoid using eval() - security risk and performance issue"),
            (r'new\s+Function\s*\(', "Avoid using Function constructor - similar risks to eval()"),
            (r'document\.write\s*\(', "Avoid document.write() - can lead to XSS vulnerabilities"),
            (r'innerHTML\s*=', "Be careful with innerHTML - potential XSS vector, use textContent or sanitize"),
            (r'dangerouslySetInnerHTML', "Using dangerouslySetInnerHTML - ensure content is sanitized"),
            (r'localStorage\.setItem.*password', "Potential password in localStorage - use secure storage"),
            (r'sessionStorage\.setItem.*token', "Storing token in sessionStorage - consider security implications"),
            (r'process\.env\.[A-Z_]+\s*=', "Modifying process.env at runtime - can cause issues"),
            (r'__dirname.*\.\.', "Path traversal detected - validate paths carefully"),
            (r'child_process.*shell:\s*true', "Shell execution with shell:true is dangerous"),
            (r'require\(.*(http|https):\/\/', "Remote code loading via require - security risk"),
        ]
        
        self.quality_patterns = [
            (r'console\.log\(', "Console.log found - remove before production"),
            (r'console\.(warn|error|debug)\(', "Console statement found - consider proper logging"),
            (r'debugger;', "Debugger statement found - remove before production"),
            (r'\/\/\s*TODO', "TODO comment - consider addressing"),
            (r'\/\/\s*FIXME', "FIXME comment - needs attention"),
            (r'var\s+\w+', "Using 'var' - prefer 'const' or 'let' for better scoping"),
            (r'==(?!=)', "Using loose equality (==) - prefer strict equality (===)"),
            (r'!=(?!=)', "Using loose inequality (!=) - prefer strict inequality (!==)"),
            (r'new\s+Promise\([^)]*\)\.then', "Promise constructor anti-pattern - consider async/await"),
            (r'\.catch\(\s*\)', "Empty catch block - should handle errors properly"),
            (r'for\s*\(\s*var\s+', "Using var in for loop - use let or const"),
        ]
        
        self.react_patterns = [
            (r'componentWillMount', "componentWillMount is deprecated - use componentDidMount or useEffect"),
            (r'componentWillReceiveProps', "componentWillReceiveProps is deprecated - use getDerivedStateFromProps"),
            (r'componentWillUpdate', "componentWillUpdate is deprecated - use componentDidUpdate"),
            (r'findDOMNode', "findDOMNode is deprecated - use refs instead"),
            (r'setState.*callback.*setState', "Nested setState calls - can cause issues"),
            (r'onClick=\{.*\(\)\s*=>.*\}', "Arrow function in onClick - creates new function on each render"),
        ]
    
    def analyze_file(self, filename: str, content: Optional[str]) -> Dict:
        """Analyze a JavaScript file."""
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
        
        # React-specific checks
        if self._is_react_file(content):
            react_issues = self._check_react_patterns(content, filename)
            results["quality_issues"].extend(react_issues)
        
        # Check for common anti-patterns
        antipattern_issues = self._check_antipatterns(content, filename)
        results["quality_issues"].extend(antipattern_issues)
        
        # Try to run ESLint if available
        linter_issues = self._run_eslint(content, filename)
        results["linter_issues"].extend(linter_issues)
        
        # Combine all issues
        results["issues"] = (
            results["security_issues"] +
            results["quality_issues"] +
            results["linter_issues"]
        )
        
        return results
    
    def _is_react_file(self, content: str) -> bool:
        """Check if file is a React component."""
        react_indicators = [
            r'import.*React',
            r'from\s+["\']react["\']',
            r'React\.Component',
            r'React\.FC',
            r'useState',
            r'useEffect',
            r'<\/\w+>'  # JSX closing tag
        ]
        return any(re.search(pattern, content) for pattern in react_indicators)
    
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
            
            # Check line length
            if len(line) > 120:
                issues.append({
                    "type": "quality",
                    "severity": "low",
                    "line": line_num,
                    "message": f"Line too long ({len(line)} chars, recommend < 120)",
                    "code": line.strip()[:50] + "..."
                })
        
        return issues
    
    def _check_react_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check for React-specific issues."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.react_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": line_num,
                        "message": f"React: {message}",
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_antipatterns(self, content: str, filename: str) -> List[Dict]:
        """Check for common JavaScript anti-patterns."""
        issues = []
        lines = content.split('\n')
        
        # Check for callback hell
        indent_levels = []
        for line_num, line in enumerate(lines, 1):
            indent = len(line) - len(line.lstrip())
            if 'function' in line or '=>' in line:
                indent_levels.append(indent)
                if len(indent_levels) > 4:
                    issues.append({
                        "type": "quality",
                        "severity": "high",
                        "line": line_num,
                        "message": "Callback hell detected - consider using async/await or Promise chains",
                        "code": line.strip()
                    })
            elif indent < (indent_levels[-1] if indent_levels else 0):
                indent_levels = [i for i in indent_levels if i <= indent]
        
        # Check for large functions
        function_start = None
        brace_count = 0
        for line_num, line in enumerate(lines, 1):
            if re.match(r'^\s*(function|const\s+\w+\s*=.*=>|async\s+function)', line):
                function_start = line_num
                brace_count = 0
            
            brace_count += line.count('{') - line.count('}')
            
            if function_start and brace_count == 0 and '{' in lines[function_start-1]:
                if line_num - function_start > 50:
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": function_start,
                        "message": f"Function too long ({line_num - function_start} lines) - consider breaking it down",
                        "code": lines[function_start-1].strip()
                    })
                function_start = None
        
        return issues
    
    def _run_eslint(self, content: str, filename: str) -> List[Dict]:
        """Run ESLint on the code."""
        issues = []
        
        try:
            # Create temporary file
            suffix = Path(filename).suffix or '.js'
            with tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            
            try:
                # Try to run eslint
                result = subprocess.run(
                    ['npx', 'eslint', '--format=json', '--no-eslintrc', tmp_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.stdout:
                    import json
                    eslint_results = json.loads(result.stdout)
                    
                    for file_result in eslint_results:
                        for message in file_result.get('messages', []):
                            severity = "high" if message.get('severity') == 2 else "medium"
                            issues.append({
                                "type": "linter",
                                "severity": severity,
                                "line": message.get('line', 1),
                                "message": f"ESLint: {message.get('message', '')}",
                                "tool": "eslint",
                                "rule": message.get('ruleId', '')
                            })
            
            except subprocess.TimeoutExpired:
                logger.warning(f"ESLint timeout for {filename}")
            except FileNotFoundError:
                logger.debug("ESLint not available")
            except Exception as e:
                logger.debug(f"ESLint error: {e}")
            finally:
                # Clean up
                try:
                    os.unlink(tmp_path)
                except:
                    pass
        
        except Exception as e:
            logger.warning(f"Error running ESLint: {e}")
        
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

