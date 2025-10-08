"""
API endpoints for review management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from database import get_db
from models.review import Review, ReviewComment, ReviewIssue
from services.review_service import ReviewService
from services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("/")
async def list_reviews(
    repo: Optional[str] = Query(None, description="Filter by repository"),
    author: Optional[str] = Query(None, description="Filter by PR author"),
    min_grade: Optional[float] = Query(None, description="Minimum grade"),
    max_grade: Optional[float] = Query(None, description="Maximum grade"),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    db: Session = Depends(get_db)
):
    """List reviews with optional filters."""
    query = db.query(Review)
    
    if repo:
        query = query.filter(Review.repo_full_name == repo)
    if author:
        query = query.filter(Review.pr_author == author)
    if min_grade is not None:
        query = query.filter(Review.overall_grade >= min_grade)
    if max_grade is not None:
        query = query.filter(Review.overall_grade <= max_grade)
    
    total = query.count()
    reviews = query.order_by(Review.created_at.desc()).offset(offset).limit(limit).all()
    
    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "reviews": [
            {
                "id": r.id,
                "repo": r.repo_full_name,
                "pr_number": r.pr_number,
                "pr_title": r.pr_title,
                "author": r.pr_author,
                "grade": r.overall_grade,
                "total_issues": r.total_issues,
                "status": r.review_status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "url": r.pr_url
            }
            for r in reviews
        ]
    }


@router.get("/{review_id}")
async def get_review(review_id: int, db: Session = Depends(get_db)):
    """Get detailed review information."""
    review = db.query(Review).filter(Review.id == review_id).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    return {
        "id": review.id,
        "repo": review.repo_full_name,
        "pr_number": review.pr_number,
        "pr_title": review.pr_title,
        "pr_author": review.pr_author,
        "pr_url": review.pr_url,
        "commit_sha": review.commit_sha,
        "status": review.review_status,
        "grade": review.overall_grade,
        "issues": {
            "total": review.total_issues,
            "security": review.security_issues,
            "quality": review.quality_issues,
            "linter": review.linter_issues
        },
        "statistics": {
            "files_analyzed": review.files_analyzed,
            "lines_analyzed": review.lines_analyzed,
            "processing_time": review.processing_time_seconds,
            "inline_comments": review.inline_comments_count
        },
        "ai": {
            "model": review.ai_model_used,
            "tokens": review.ai_tokens_used,
            "cost": review.ai_cost
        },
        "summary": review.summary_comment,
        "full_analysis": review.full_analysis,
        "created_at": review.created_at.isoformat() if review.created_at else None,
        "completed_at": review.completed_at.isoformat() if review.completed_at else None
    }


@router.get("/{review_id}/issues")
async def get_review_issues(
    review_id: int,
    severity: Optional[str] = Query(None),
    issue_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get all issues from a review."""
    query = db.query(ReviewIssue).filter(ReviewIssue.review_id == review_id)
    
    if severity:
        query = query.filter(ReviewIssue.severity == severity)
    if issue_type:
        query = query.filter(ReviewIssue.issue_type == issue_type)
    
    issues = query.all()
    
    return {
        "review_id": review_id,
        "total": len(issues),
        "issues": [
            {
                "id": i.id,
                "file": i.file_path,
                "line": i.line_number,
                "type": i.issue_type,
                "severity": i.severity,
                "category": i.category,
                "message": i.message,
                "code": i.code_snippet,
                "recommendation": i.recommendation,
                "resolved": i.is_resolved
            }
            for i in issues
        ]
    }


@router.get("/{review_id}/comments")
async def get_review_comments(review_id: int, db: Session = Depends(get_db)):
    """Get all inline comments from a review."""
    comments = db.query(ReviewComment).filter(
        ReviewComment.review_id == review_id
    ).all()
    
    return {
        "review_id": review_id,
        "total": len(comments),
        "comments": [
            {
                "id": c.id,
                "file": c.file_path,
                "line": c.line_number,
                "body": c.comment_body,
                "severity": c.severity,
                "type": c.issue_type,
                "github_id": c.github_comment_id,
                "posted_at": c.posted_at.isoformat() if c.posted_at else None
            }
            for c in comments
        ]
    }


@router.get("/repo/{repo_owner}/{repo_name}/history")
async def get_repo_review_history(
    repo_owner: str,
    repo_name: str,
    days: int = Query(30, le=365),
    db: Session = Depends(get_db)
):
    """Get review history for a repository."""
    repo_full_name = f"{repo_owner}/{repo_name}"
    start_date = datetime.utcnow() - timedelta(days=days)
    
    reviews = db.query(Review).filter(
        Review.repo_full_name == repo_full_name,
        Review.created_at >= start_date
    ).order_by(Review.created_at.desc()).all()
    
    if not reviews:
        return {
            "repo": repo_full_name,
            "period_days": days,
            "total_reviews": 0,
            "reviews": []
        }
    
    # Calculate statistics
    grades = [r.overall_grade for r in reviews if r.overall_grade]
    avg_grade = sum(grades) / len(grades) if grades else 0
    
    return {
        "repo": repo_full_name,
        "period_days": days,
        "total_reviews": len(reviews),
        "statistics": {
            "average_grade": round(avg_grade, 2),
            "total_issues": sum(r.total_issues for r in reviews),
            "security_issues": sum(r.security_issues for r in reviews),
            "quality_issues": sum(r.quality_issues for r in reviews)
        },
        "reviews": [
            {
                "id": r.id,
                "pr_number": r.pr_number,
                "pr_title": r.pr_title,
                "author": r.pr_author,
                "grade": r.overall_grade,
                "issues": r.total_issues,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in reviews
        ]
    }


@router.delete("/{review_id}")
async def delete_review(review_id: int, db: Session = Depends(get_db)):
    """Delete a review and all associated data."""
    review = db.query(Review).filter(Review.id == review_id).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    db.delete(review)
    db.commit()
    
    return {"message": "Review deleted successfully", "id": review_id}

