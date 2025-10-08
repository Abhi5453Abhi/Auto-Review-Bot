import logging
import re
import subprocess
import tempfile
import os
from typing import Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class StaticAnalyzer:
    """Perform static code analysis on changed files."""
    
    def __init__(self):
        self.security_patterns = [
            (r'\beval\s*\(', "Avoid using eval() - potential security risk"),
            (r'\bexec\s*\(', "Avoid using exec() - potential security risk"),
            (r'__import__\s*\(', "Dynamic imports with __import__ can be risky"),
            (r'password\s*=\s*["\'][\w]+["\']', "Potential hardcoded password detected"),
            (r'api[_-]?key\s*=\s*["\'][\w]+["\']', "Potential hardcoded API key detected"),
            (r'secret\s*=\s*["\'][\w]+["\']', "Potential hardcoded secret detected"),
            (r'subprocess\.call\(.*shell\s*=\s*True', "Shell=True in subprocess can be dangerous"),
            (r'pickle\.loads?\(', "Pickle can execute arbitrary code - use with caution"),
        ]
        
        self.code_quality_patterns = [
            (r'^\s*#\s*TODO', "TODO comment found - consider addressing"),
            (r'^\s*#\s*FIXME', "FIXME comment found - needs attention"),
            (r'^\s*#\s*HACK', "HACK comment found - consider refactoring"),
            (r'print\(', "Print statement found - consider using proper logging"),
            (r'^\s*import \*', "Wildcard import - be explicit about what you import"),
        ]
    
    def analyze_file(self, filename: str, content: Optional[str], patch: str) -> Dict:
        """Analyze a single file for issues."""
        results = {
            "filename": filename,
            "issues": [],
            "security_issues": [],
            "quality_issues": [],
            "linter_issues": []
        }
        
        if not content:
            return results
        
        # Determine file type
        file_ext = Path(filename).suffix.lower()
        
        # Run pattern-based checks
        security_issues = self._check_security_patterns(content, filename)
        results["security_issues"].extend(security_issues)
        
        quality_issues = self._check_quality_patterns(content, filename)
        results["quality_issues"].extend(quality_issues)
        
        # Run language-specific linters
        if file_ext in ['.py']:
            linter_issues = self._run_python_linters(content, filename)
            results["linter_issues"].extend(linter_issues)
        elif file_ext in ['.js', '.jsx', '.ts', '.tsx']:
            # Could add ESLint here
            pass
        
        # Combine all issues
        results["issues"] = (
            results["security_issues"] +
            results["quality_issues"] +
            results["linter_issues"]
        )
        
        return results
    
    def _check_security_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check for security-related patterns."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.security_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append({
                        "type": "security",
                        "severity": "high",
                        "line": line_num,
                        "message": message,
                        "code": line.strip()
                    })
        
        return issues
    
    def _check_quality_patterns(self, content: str, filename: str) -> List[Dict]:
        """Check for code quality patterns."""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, message in self.code_quality_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "quality",
                        "severity": "medium",
                        "line": line_num,
                        "message": message,
                        "code": line.strip()
                    })
        
        # Check for long lines
        if len(line) > 120:
            issues.append({
                "type": "quality",
                "severity": "low",
                "line": line_num,
                "message": f"Line too long ({len(line)} characters, recommend < 120)",
                "code": line.strip()[:50] + "..."
            })
        
        # Check for long functions (basic heuristic)
        function_lines = self._check_function_length(content)
        for func_name, start_line, length in function_lines:
            if length > 50:
                issues.append({
                    "type": "quality",
                    "severity": "medium",
                    "line": start_line,
                    "message": f"Function '{func_name}' is too long ({length} lines). Consider refactoring.",
                    "code": f"def {func_name}(...)"
                })
        
        return issues
    
    def _check_function_length(self, content: str) -> List[tuple]:
        """Basic check for long functions."""
        functions = []
        lines = content.split('\n')
        current_func = None
        func_start = 0
        indent_level = 0
        
        for line_num, line in enumerate(lines, 1):
            # Python function definition
            if re.match(r'^\s*def\s+(\w+)\s*\(', line):
                if current_func:
                    functions.append((current_func, func_start, line_num - func_start))
                
                match = re.match(r'^\s*def\s+(\w+)\s*\(', line)
                current_func = match.group(1)
                func_start = line_num
                indent_level = len(line) - len(line.lstrip())
        
        if current_func:
            functions.append((current_func, func_start, len(lines) - func_start))
        
        return functions
    
    def _run_python_linters(self, content: str, filename: str) -> List[Dict]:
        """Run Python linters on content."""
        issues = []
        
        try:
            # Create temporary file for linting
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            
            try:
                # Run Flake8
                result = subprocess.run(
                    ['flake8', '--max-line-length=120', tmp_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.stdout:
                    for line in result.stdout.strip().split('\n'):
                        if line:
                            # Parse flake8 output: filename:line:col: code message
                            parts = line.split(':', 3)
                            if len(parts) >= 4:
                                try:
                                    line_num = int(parts[1])
                                    message = parts[3].strip()
                                    issues.append({
                                        "type": "linter",
                                        "severity": "medium",
                                        "line": line_num,
                                        "message": message,
                                        "tool": "flake8"
                                    })
                                except (ValueError, IndexError):
                                    pass
            
            except subprocess.TimeoutExpired:
                logger.warning(f"Flake8 timeout for {filename}")
            except FileNotFoundError:
                logger.debug("Flake8 not installed")
            finally:
                # Clean up temp file
                try:
                    os.unlink(tmp_path)
                except:
                    pass
        
        except Exception as e:
            logger.warning(f"Error running linters: {e}")
        
        return issues
    
    def analyze_multiple_files(self, files: List[Dict]) -> List[Dict]:
        """Analyze multiple files."""
        results = []
        
        for file_data in files:
            analysis = self.analyze_file(
                file_data["filename"],
                file_data.get("content"),
                file_data.get("patch", "")
            )
            results.append(analysis)
        
        return results
    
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

