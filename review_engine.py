import logging
from typing import Dict, List
from anthropic import Anthropic
from static_analyzer import StaticAnalyzer
from config import settings

logger = logging.getLogger(__name__)


class ReviewEngine:
    """Main review engine that combines static analysis and AI feedback."""
    
    def __init__(self, anthropic_api_key: str):
        self.anthropic = Anthropic(api_key=anthropic_api_key)
        self.static_analyzer = StaticAnalyzer()
        self.model = settings.review_model
    
    async def review_changes(self, pr_info: Dict, changed_files: List[Dict]) -> Dict:
        """Perform comprehensive review of PR changes."""
        
        # Step 1: Static analysis
        logger.info("Running static analysis...")
        static_results = self.static_analyzer.analyze_multiple_files(changed_files)
        stats = self.static_analyzer.get_summary_stats(static_results)
        
        # Step 2: AI-powered review
        logger.info("Running AI analysis...")
        ai_review = await self._get_ai_review(pr_info, changed_files, static_results)
        
        # Step 3: Generate inline comments from issues
        inline_comments = self._generate_inline_comments(static_results)
        logger.info(f"Generated {len(inline_comments)} inline comments")
        
        # Step 4: Generate final review comment
        review_comment = self._generate_review_comment(
            pr_info,
            static_results,
            stats,
            ai_review
        )
        
        return {
            "comment": review_comment,
            "inline_comments": inline_comments,
            "static_analysis": static_results,
            "stats": stats,
            "ai_review": ai_review
        }
    
    async def _get_ai_review(
        self,
        pr_info: Dict,
        changed_files: List[Dict],
        static_results: List[Dict]
    ) -> Dict:
        """Get AI-powered code review from Claude."""
        
        # Prepare context for Claude
        context = self._prepare_ai_context(pr_info, changed_files, static_results)
        
        prompt = f"""You are an expert code reviewer. Review the following pull request changes and provide constructive feedback.

PR Information:
- Title: {pr_info.get('title')}
- Author: {pr_info.get('author')}
- Description: {pr_info.get('body', 'No description provided')[:500]}

Files Changed: {len(changed_files)}

{context}

Please provide a code review that includes:
1. Overall assessment of the changes
2. Code quality observations (design patterns, structure, readability)
3. Potential bugs or logical errors
4. Performance considerations
5. Best practices and recommendations
6. Positive observations (what's done well)

Keep your feedback constructive, specific, and actionable. Focus on significant issues rather than minor style preferences."""

        try:
            response = self.anthropic.messages.create(
                model=self.model,
                max_tokens=2000,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            ai_feedback = response.content[0].text
            
            return {
                "feedback": ai_feedback,
                "model": self.model,
                "success": True
            }
        
        except Exception as e:
            logger.error(f"Error getting AI review: {e}")
            return {
                "feedback": "AI review unavailable due to an error.",
                "error": str(e),
                "success": False
            }
    
    def _generate_inline_comments(self, static_results: List[Dict]) -> List[Dict]:
        """
        Generate inline comments from static analysis results.
        
        Returns list of comments in format:
        [
            {
                "path": "file.py",
                "line": 10,
                "body": "Issue description"
            }
        ]
        """
        inline_comments = []
        
        for result in static_results:
            filename = result["filename"]
            
            # Only generate inline comments for high and medium severity issues
            for issue in result["issues"]:
                severity = issue.get("severity", "medium")
                
                # Skip low severity issues for inline comments
                if severity == "low":
                    continue
                
                line = issue.get("line")
                if not line:
                    continue
                
                # Format comment body
                emoji = "🚨" if severity == "high" else "⚠️"
                issue_type = issue.get("type", "").title()
                message = issue.get("message", "")
                
                comment_body = f"{emoji} **{issue_type}**\n\n{message}"
                
                # Add code context if available
                if issue.get("code"):
                    code = issue["code"]
                    if len(code) > 100:
                        code = code[:100] + "..."
                    comment_body += f"\n\n```\n{code}\n```"
                
                # Add recommendation based on issue type
                recommendation = self._get_issue_recommendation(issue)
                if recommendation:
                    comment_body += f"\n\n💡 **Recommendation:** {recommendation}"
                
                inline_comments.append({
                    "path": filename,
                    "line": line,
                    "body": comment_body
                })
        
        # Limit to 30 inline comments to avoid overwhelming the PR
        if len(inline_comments) > 30:
            logger.warning(f"Limiting inline comments from {len(inline_comments)} to 30")
            # Prioritize high severity issues
            high_severity = [c for c in inline_comments if "🚨" in c["body"]]
            medium_severity = [c for c in inline_comments if "⚠️" in c["body"]]
            
            inline_comments = high_severity[:20] + medium_severity[:10]
        
        return inline_comments
    
    def _get_issue_recommendation(self, issue: Dict) -> str:
        """Get a recommendation for a specific issue."""
        message = issue.get("message", "").lower()
        
        if "eval" in message:
            return "Use `ast.literal_eval()` for safe evaluation of Python literals."
        elif "exec" in message:
            return "Avoid `exec()`. Consider refactoring to use safer alternatives."
        elif "password" in message or "api" in message or "secret" in message:
            return "Move credentials to environment variables or a secure vault."
        elif "shell=true" in message:
            return "Use `shell=False` and pass command as a list to avoid shell injection."
        elif "pickle" in message:
            return "Consider using JSON or other safer serialization formats."
        elif "print" in message:
            return "Replace with `logging` module for production code."
        elif "wildcard import" in message:
            return "Import specific names explicitly to avoid namespace pollution."
        elif "too long" in message:
            return "Break this down into smaller, focused functions."
        elif "line too long" in message:
            return "Wrap lines at 79-88 characters for better readability."
        
        return ""
    
    def _prepare_ai_context(
        self,
        pr_info: Dict,
        changed_files: List[Dict],
        static_results: List[Dict]
    ) -> str:
        """Prepare context for AI review."""
        context_parts = []
        
        # Add file changes
        for i, file_data in enumerate(changed_files[:10]):  # Limit to 10 files for context
            filename = file_data["filename"]
            patch = file_data.get("patch", "")
            
            context_parts.append(f"\n### File: {filename}")
            context_parts.append(f"Changes: +{file_data['additions']} -{file_data['deletions']}")
            
            # Add patch (diff)
            if patch:
                # Limit patch size
                patch_lines = patch.split('\n')[:50]  # First 50 lines
                context_parts.append("```diff")
                context_parts.append('\n'.join(patch_lines))
                if len(patch.split('\n')) > 50:
                    context_parts.append("... (truncated)")
                context_parts.append("```")
        
        # Add static analysis findings
        if static_results:
            context_parts.append("\n### Static Analysis Findings:")
            for result in static_results:
                if result["issues"]:
                    context_parts.append(f"\n**{result['filename']}:**")
                    for issue in result["issues"][:5]:  # Top 5 issues per file
                        severity = issue.get("severity", "medium")
                        message = issue.get("message", "")
                        line = issue.get("line", "?")
                        context_parts.append(f"- Line {line} [{severity}]: {message}")
        
        return '\n'.join(context_parts)
    
    def _generate_review_comment(
        self,
        pr_info: Dict,
        static_results: List[Dict],
        stats: Dict,
        ai_review: Dict
    ) -> str:
        """Generate the final review comment in markdown format."""
        
        comment_parts = []
        
        # Header
        comment_parts.append("## 🤖 Auto-Review-Bot Report\n")
        
        # Overall grade
        grade = self._calculate_grade(stats)
        grade_emoji = self._get_grade_emoji(grade)
        
        comment_parts.append(f"**Overall:** {grade_emoji} {self._get_grade_description(grade)}\n")
        
        # Summary stats
        comment_parts.append("### 📊 Summary")
        comment_parts.append(f"- **Files Analyzed:** {stats['files_analyzed']}")
        comment_parts.append(f"- **Total Issues Found:** {stats['total_issues']}")
        
        if stats['security_issues'] > 0:
            comment_parts.append(f"- **🔒 Security Issues:** {stats['security_issues']}")
        if stats['linter_issues'] > 0:
            comment_parts.append(f"- **📝 Linting Warnings:** {stats['linter_issues']}")
        if stats['quality_issues'] > 0:
            comment_parts.append(f"- **✨ Quality Improvements:** {stats['quality_issues']}")
        
        comment_parts.append("")
        
        # AI Review
        if ai_review.get("success"):
            comment_parts.append("### 🧠 AI Review\n")
            comment_parts.append(ai_review["feedback"])
            comment_parts.append("")
        
        # Detailed issues
        if stats['total_issues'] > 0:
            comment_parts.append("### 🔍 Detailed Findings\n")
            
            for result in static_results:
                if result["issues"]:
                    comment_parts.append(f"#### 📄 `{result['filename']}`\n")
                    
                    # Group by severity
                    high_issues = [i for i in result["issues"] if i.get("severity") == "high"]
                    medium_issues = [i for i in result["issues"] if i.get("severity") == "medium"]
                    low_issues = [i for i in result["issues"] if i.get("severity") == "low"]
                    
                    for severity, issues, emoji in [
                        ("high", high_issues, "🚨"),
                        ("medium", medium_issues, "⚠️"),
                        ("low", low_issues, "ℹ️")
                    ]:
                        if issues:
                            for issue in issues[:10]:  # Limit to 10 per file
                                line = issue.get("line", "?")
                                message = issue.get("message", "")
                                issue_type = issue.get("type", "").title()
                                
                                comment_parts.append(f"{emoji} **Line {line}** [{issue_type}]: {message}")
                                
                                if issue.get("code"):
                                    code = issue["code"]
                                    if len(code) > 100:
                                        code = code[:100] + "..."
                                    comment_parts.append(f"  ```\n  {code}\n  ```")
                    
                    comment_parts.append("")
        
        # Recommendations section
        if stats['total_issues'] > 0:
            comment_parts.append("### 💡 Recommendations\n")
            
            recommendations = self._generate_recommendations(static_results, stats)
            for rec in recommendations:
                comment_parts.append(f"- {rec}")
            comment_parts.append("")
        
        # Footer with grade
        comment_parts.append(f"### 📈 Grade: **{grade:.1f} / 10**\n")
        
        grade_explanation = self._get_grade_explanation(grade, stats)
        comment_parts.append(grade_explanation)
        
        comment_parts.append("\n---")
        comment_parts.append("*This review was automatically generated by Auto-Review-Bot using AI and static analysis.*")
        
        return '\n'.join(comment_parts)
    
    def _calculate_grade(self, stats: Dict) -> float:
        """Calculate a numeric grade (0-10) based on issues found."""
        base_score = 10.0
        
        # Deduct points for issues
        base_score -= stats['security_issues'] * 2.0  # Security issues are serious
        base_score -= stats['linter_issues'] * 0.3
        base_score -= stats['quality_issues'] * 0.5
        
        # Ensure score is between 0 and 10
        return max(0.0, min(10.0, base_score))
    
    def _get_grade_emoji(self, grade: float) -> str:
        """Get emoji for grade."""
        if grade >= 9.0:
            return "🌟"
        elif grade >= 8.0:
            return "👍"
        elif grade >= 7.0:
            return "✅"
        elif grade >= 6.0:
            return "⚠️"
        else:
            return "❌"
    
    def _get_grade_description(self, grade: float) -> str:
        """Get description for grade."""
        if grade >= 9.0:
            return "Excellent! Very few issues found."
        elif grade >= 8.0:
            return "Good! Minor improvements suggested."
        elif grade >= 7.0:
            return "Some issues found that should be addressed."
        elif grade >= 6.0:
            return "Several issues found. Review recommended."
        else:
            return "Major issues found. Significant changes needed."
    
    def _get_grade_explanation(self, grade: float, stats: Dict) -> str:
        """Get detailed grade explanation."""
        parts = ["**Grade Breakdown:**"]
        parts.append("- Base score: 10.0")
        
        if stats['security_issues'] > 0:
            deduction = stats['security_issues'] * 2.0
            parts.append(f"- Security issues: -{deduction:.1f} ({stats['security_issues']} × 2.0)")
        
        if stats['linter_issues'] > 0:
            deduction = stats['linter_issues'] * 0.3
            parts.append(f"- Linting issues: -{deduction:.1f} ({stats['linter_issues']} × 0.3)")
        
        if stats['quality_issues'] > 0:
            deduction = stats['quality_issues'] * 0.5
            parts.append(f"- Quality issues: -{deduction:.1f} ({stats['quality_issues']} × 0.5)")
        
        return '\n'.join(parts)
    
    def _generate_recommendations(self, static_results: List[Dict], stats: Dict) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Check for common patterns
        has_security = stats['security_issues'] > 0
        has_quality = stats['quality_issues'] > 0
        has_linting = stats['linter_issues'] > 0
        
        if has_security:
            recommendations.append("🔒 **Priority:** Address security issues immediately before merging.")
        
        if has_linting:
            recommendations.append("📝 Run linters locally (`flake8`, `black`, `isort`) to fix code style issues.")
        
        if has_quality:
            recommendations.append("✨ Consider refactoring long functions and improving code readability.")
        
        # Check for specific patterns across all files
        all_issues = []
        for result in static_results:
            all_issues.extend(result["issues"])
        
        # Check for eval/exec
        if any("eval" in i.get("message", "").lower() for i in all_issues):
            recommendations.append("Use safer alternatives to `eval()` such as `ast.literal_eval()`.")
        
        # Check for hardcoded secrets
        if any("hardcoded" in i.get("message", "").lower() for i in all_issues):
            recommendations.append("Move sensitive data to environment variables or a secrets manager.")
        
        # Check for print statements
        if any("print statement" in i.get("message", "").lower() for i in all_issues):
            recommendations.append("Replace `print()` statements with proper logging using the `logging` module.")
        
        # Check for long functions
        if any("too long" in i.get("message", "").lower() for i in all_issues):
            recommendations.append("Break down long functions into smaller, more focused functions.")
        
        # If no issues, add positive note
        if not recommendations:
            recommendations.append("✅ Great work! The code looks clean and well-structured.")
            recommendations.append("Consider adding more tests to ensure code coverage.")
        
        return recommendations

