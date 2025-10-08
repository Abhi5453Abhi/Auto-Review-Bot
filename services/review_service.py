"""
Review service - handles review lifecycle and database operations.
"""
import logging
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from models.review import Review, ReviewComment, ReviewIssue
from models.repository import Repository
from database import get_db_context

logger = logging.getLogger(__name__)


class ReviewService:
    """Service for managing review lifecycle and persistence."""
    
    @staticmethod
    def create_review(
        repo_full_name: str,
        pr_number: int,
        pr_info: Dict,
        db: Optional[Session] = None
    ) -> Review:
        """Create a new review record."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            review = Review(
                repo_full_name=repo_full_name,
                pr_number=pr_number,
                pr_title=pr_info.get('title'),
                pr_author=pr_info.get('author'),
                pr_url=pr_info.get('url'),
                commit_sha=pr_info.get('head_sha'),
                review_status='pending'
            )
            
            db.add(review)
            db.commit()
            db.refresh(review)
            
            logger.info(f"Created review record {review.id} for PR #{pr_number}")
            return review
            
        except Exception as e:
            logger.error(f"Error creating review: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def update_review_results(
        review_id: int,
        results: Dict,
        db: Optional[Session] = None
    ) -> Review:
        """Update review with analysis results."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            review = db.query(Review).filter(Review.id == review_id).first()
            if not review:
                raise ValueError(f"Review {review_id} not found")
            
            # Update review fields
            review.review_status = 'completed'
            review.overall_grade = results.get('overall_grade')
            review.total_issues = results.get('total_issues', 0)
            review.security_issues = results.get('security_issues', 0)
            review.quality_issues = results.get('quality_issues', 0)
            review.linter_issues = results.get('linter_issues', 0)
            review.files_analyzed = results.get('files_analyzed', 0)
            review.lines_analyzed = results.get('lines_analyzed', 0)
            review.processing_time_seconds = results.get('processing_time')
            review.ai_model_used = results.get('ai_model')
            review.ai_tokens_used = results.get('ai_tokens')
            review.ai_cost = results.get('ai_cost')
            review.summary_comment = results.get('summary_comment')
            review.inline_comments_count = len(results.get('inline_comments', []))
            review.full_analysis = results.get('full_analysis')
            review.completed_at = datetime.utcnow()
            
            db.commit()
            db.refresh(review)
            
            logger.info(f"Updated review {review_id} with results")
            return review
            
        except Exception as e:
            logger.error(f"Error updating review: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def save_review_issues(
        review_id: int,
        issues: List[Dict],
        db: Optional[Session] = None
    ):
        """Save individual issues from review."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            for issue_data in issues:
                issue = ReviewIssue(
                    review_id=review_id,
                    file_path=issue_data.get('filename'),
                    line_number=issue_data.get('line'),
                    issue_type=issue_data.get('type'),
                    severity=issue_data.get('severity'),
                    category=issue_data.get('category'),
                    message=issue_data.get('message'),
                    code_snippet=issue_data.get('code'),
                    recommendation=issue_data.get('recommendation')
                )
                db.add(issue)
            
            db.commit()
            logger.info(f"Saved {len(issues)} issues for review {review_id}")
            
        except Exception as e:
            logger.error(f"Error saving issues: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_review_history(
        repo_full_name: str,
        limit: int = 10,
        db: Optional[Session] = None
    ) -> List[Review]:
        """Get recent reviews for a repository."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            reviews = db.query(Review).filter(
                Review.repo_full_name == repo_full_name
            ).order_by(Review.created_at.desc()).limit(limit).all()
            
            return reviews
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_pr_previous_reviews(
        repo_full_name: str,
        pr_number: int,
        db: Optional[Session] = None
    ) -> List[Review]:
        """Get all reviews for a specific PR."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            reviews = db.query(Review).filter(
                Review.repo_full_name == repo_full_name,
                Review.pr_number == pr_number
            ).order_by(Review.created_at.desc()).all()
            
            return reviews
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_review_statistics(
        repo_full_name: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict:
        """Get aggregated review statistics."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            query = db.query(Review)
            if repo_full_name:
                query = query.filter(Review.repo_full_name == repo_full_name)
            
            reviews = query.all()
            
            if not reviews:
                return {
                    'total_reviews': 0,
                    'average_grade': 0,
                    'total_issues': 0
                }
            
            return {
                'total_reviews': len(reviews),
                'average_grade': sum(r.overall_grade or 0 for r in reviews) / len(reviews),
                'total_issues': sum(r.total_issues for r in reviews),
                'security_issues': sum(r.security_issues for r in reviews),
                'quality_issues': sum(r.quality_issues for r in reviews),
                'linter_issues': sum(r.linter_issues for r in reviews),
            }
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)

