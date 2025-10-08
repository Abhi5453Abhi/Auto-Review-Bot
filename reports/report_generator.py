"""
Main report generation class.
"""
import logging
from typing import Dict, List, Optional
from datetime import datetime
from database import get_db_context
from models.review import Review
from models.repository import Repository
from utils.formatters import format_grade, format_duration, format_cost

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate comprehensive reports from review data."""
    
    @staticmethod
    def generate_review_report(review_id: int) -> Dict:
        """Generate a detailed report for a single review."""
        with get_db_context() as db:
            review = db.query(Review).filter(Review.id == review_id).first()
            
            if not review:
                raise ValueError(f"Review {review_id} not found")
            
            return {
                "review_id": review.id,
                "metadata": {
                    "repository": review.repo_full_name,
                    "pr_number": review.pr_number,
                    "pr_title": review.pr_title,
                    "author": review.pr_author,
                    "url": review.pr_url,
                    "commit": review.commit_sha,
                    "created_at": review.created_at.isoformat() if review.created_at else None,
                    "completed_at": review.completed_at.isoformat() if review.completed_at else None,
                },
                "results": {
                    "status": review.review_status,
                    "grade": review.overall_grade,
                    "grade_formatted": format_grade(review.overall_grade),
                    "total_issues": review.total_issues,
                    "issues_by_type": {
                        "security": review.security_issues,
                        "quality": review.quality_issues,
                        "linter": review.linter_issues
                    }
                },
                "statistics": {
                    "files_analyzed": review.files_analyzed,
                    "lines_analyzed": review.lines_analyzed,
                    "processing_time": format_duration(review.processing_time_seconds),
                    "inline_comments": review.inline_comments_count
                },
                "ai_usage": {
                    "model": review.ai_model_used,
                    "tokens": review.ai_tokens_used,
                    "cost": format_cost(review.ai_cost)
                },
                "summary": review.summary_comment
            }
    
    @staticmethod
    def generate_repository_report(repo_full_name: str, days: int = 30) -> Dict:
        """Generate a comprehensive repository report."""
        from datetime import timedelta
        
        with get_db_context() as db:
            repo = db.query(Repository).filter(
                Repository.full_name == repo_full_name
            ).first()
            
            if not repo:
                raise ValueError(f"Repository {repo_full_name} not found")
            
            # Get recent reviews
            start_date = datetime.utcnow() - timedelta(days=days)
            reviews = db.query(Review).filter(
                Review.repo_full_name == repo_full_name,
                Review.created_at >= start_date
            ).all()
            
            # Calculate statistics
            total_reviews = len(reviews)
            avg_grade = sum(r.overall_grade for r in reviews if r.overall_grade) / total_reviews if total_reviews > 0 else 0
            total_issues = sum(r.total_issues for r in reviews)
            
            # Grade distribution
            grade_distribution = {
                "excellent (9-10)": len([r for r in reviews if r.overall_grade and r.overall_grade >= 9]),
                "good (8-9)": len([r for r in reviews if r.overall_grade and 8 <= r.overall_grade < 9]),
                "fair (7-8)": len([r for r in reviews if r.overall_grade and 7 <= r.overall_grade < 8]),
                "needs_work (6-7)": len([r for r in reviews if r.overall_grade and 6 <= r.overall_grade < 7]),
                "poor (<6)": len([r for r in reviews if r.overall_grade and r.overall_grade < 6])
            }
            
            # Issue trends
            issues_by_type = {
                "security": sum(r.security_issues for r in reviews),
                "quality": sum(r.quality_issues for r in reviews),
                "linter": sum(r.linter_issues for r in reviews)
            }
            
            # Top contributors
            contributors = {}
            for review in reviews:
                author = review.pr_author
                if author not in contributors:
                    contributors[author] = {
                        "reviews": 0,
                        "avg_grade": 0,
                        "total_issues": 0
                    }
                contributors[author]["reviews"] += 1
                contributors[author]["total_issues"] += review.total_issues
                if review.overall_grade:
                    contributors[author]["avg_grade"] += review.overall_grade
            
            # Calculate averages
            for author, stats in contributors.items():
                if stats["reviews"] > 0:
                    stats["avg_grade"] /= stats["reviews"]
            
            return {
                "repository": repo_full_name,
                "period_days": days,
                "overview": {
                    "total_reviews": total_reviews,
                    "average_grade": round(avg_grade, 2),
                    "total_issues": total_issues,
                    "primary_language": repo.primary_language
                },
                "grade_distribution": grade_distribution,
                "issues_by_type": issues_by_type,
                "contributors": contributors,
                "recent_reviews": [
                    {
                        "id": r.id,
                        "pr_number": r.pr_number,
                        "title": r.pr_title,
                        "author": r.pr_author,
                        "grade": r.overall_grade,
                        "date": r.created_at.isoformat() if r.created_at else None
                    }
                    for r in reviews[:10]  # Last 10 reviews
                ]
            }
    
    @staticmethod
    def generate_team_report(team_slug: str, days: int = 30) -> Dict:
        """Generate a team performance report."""
        from models.user import Team, TeamMember
        
        with get_db_context() as db:
            team = db.query(Team).filter(Team.slug == team_slug).first()
            
            if not team:
                raise ValueError(f"Team {team_slug} not found")
            
            # Get team members
            members = db.query(TeamMember).filter(TeamMember.team_id == team.id).all()
            member_usernames = [m.user.github_username for m in members if m.user]
            
            # Get reviews by team members
            from datetime import timedelta
            start_date = datetime.utcnow() - timedelta(days=days)
            reviews = db.query(Review).filter(
                Review.pr_author.in_(member_usernames),
                Review.created_at >= start_date
            ).all()
            
            # Calculate team statistics
            total_reviews = len(reviews)
            avg_grade = sum(r.overall_grade for r in reviews if r.overall_grade) / total_reviews if total_reviews > 0 else 0
            
            # Member statistics
            member_stats = {}
            for member in members:
                if not member.user:
                    continue
                    
                username = member.user.github_username
                user_reviews = [r for r in reviews if r.pr_author == username]
                
                if user_reviews:
                    user_grades = [r.overall_grade for r in user_reviews if r.overall_grade]
                    member_stats[username] = {
                        "reviews": len(user_reviews),
                        "avg_grade": sum(user_grades) / len(user_grades) if user_grades else 0,
                        "total_issues": sum(r.total_issues for r in user_reviews)
                    }
            
            return {
                "team": team.name,
                "team_slug": team_slug,
                "period_days": days,
                "overview": {
                    "total_members": len(members),
                    "total_reviews": total_reviews,
                    "average_grade": round(avg_grade, 2),
                    "total_repositories": team.total_repositories
                },
                "member_statistics": member_stats,
                "recent_activity": [
                    {
                        "author": r.pr_author,
                        "repo": r.repo_full_name,
                        "pr": r.pr_number,
                        "grade": r.overall_grade,
                        "date": r.created_at.isoformat() if r.created_at else None
                    }
                    for r in reviews[:20]  # Last 20 reviews
                ]
            }

