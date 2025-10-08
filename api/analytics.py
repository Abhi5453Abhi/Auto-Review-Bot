"""
API endpoints for analytics and metrics.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta, date
from database import get_db
from models.analytics import ReviewMetric, CostTracking, PerformanceLog
from services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/metrics")
async def get_metrics(
    repo: Optional[str] = Query(None),
    days: int = Query(30, le=365),
    db: Session = Depends(get_db)
):
    """Get aggregated metrics for a time period."""
    start_date = date.today() - timedelta(days=days)
    
    query = db.query(ReviewMetric).filter(
        ReviewMetric.date >= start_date,
        ReviewMetric.period_type == 'daily'
    )
    
    if repo:
        query = query.filter(ReviewMetric.repo_full_name == repo)
    
    metrics = query.order_by(ReviewMetric.date.asc()).all()
    
    if not metrics:
        return {
            "period_days": days,
            "repo": repo,
            "data_points": 0,
            "metrics": []
        }
    
    return {
        "period_days": days,
        "repo": repo,
        "data_points": len(metrics),
        "summary": {
            "total_reviews": sum(m.total_reviews for m in metrics),
            "average_grade": sum(m.average_grade or 0 for m in metrics) / len(metrics),
            "total_issues": sum(m.total_issues for m in metrics),
            "total_cost": sum(m.total_ai_cost for m in metrics)
        },
        "metrics": [
            {
                "date": m.date.isoformat(),
                "reviews": m.total_reviews,
                "average_grade": m.average_grade,
                "issues": m.total_issues,
                "security_issues": m.security_issues,
                "quality_issues": m.quality_issues,
                "ai_cost": m.total_ai_cost
            }
            for m in metrics
        ]
    }


@router.get("/costs")
async def get_costs(
    days: int = Query(30, le=365),
    service: Optional[str] = Query(None),
    repo: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get cost breakdown and analysis."""
    cost_summary = AnalyticsService.get_cost_summary(
        days=days,
        repo_full_name=repo,
        db=db
    )
    
    return cost_summary


@router.get("/performance")
async def get_performance(
    hours: int = Query(24, le=168),
    operation: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get performance metrics."""
    perf_summary = AnalyticsService.get_performance_summary(
        operation=operation,
        hours=hours,
        db=db
    )
    
    return perf_summary


@router.get("/trends/{repo_owner}/{repo_name}")
async def get_trends(
    repo_owner: str,
    repo_name: str,
    days: int = Query(30, le=365),
    db: Session = Depends(get_db)
):
    """Get trend analysis for a repository."""
    repo_full_name = f"{repo_owner}/{repo_name}"
    
    trend_analysis = AnalyticsService.get_trend_analysis(
        repo_full_name=repo_full_name,
        days=days,
        db=db
    )
    
    return trend_analysis


@router.get("/dashboard")
async def get_dashboard(
    repo: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get dashboard summary with key metrics."""
    # Last 30 days metrics
    start_date = date.today() - timedelta(days=30)
    
    query = db.query(ReviewMetric).filter(
        ReviewMetric.date >= start_date,
        ReviewMetric.period_type == 'daily'
    )
    
    if repo:
        query = query.filter(ReviewMetric.repo_full_name == repo)
    
    metrics = query.all()
    
    # Cost data
    cost_summary = AnalyticsService.get_cost_summary(days=30, repo_full_name=repo, db=db)
    
    # Performance data
    perf_summary = AnalyticsService.get_performance_summary(hours=24, db=db)
    
    return {
        "period": "last_30_days",
        "repo": repo,
        "metrics": {
            "total_reviews": sum(m.total_reviews for m in metrics),
            "average_grade": sum(m.average_grade or 0 for m in metrics) / len(metrics) if metrics else 0,
            "total_issues": sum(m.total_issues for m in metrics),
            "security_issues": sum(m.security_issues for m in metrics),
            "files_analyzed": sum(m.total_files_analyzed for m in metrics)
        },
        "costs": cost_summary,
        "performance": perf_summary
    }


@router.get("/repositories")
async def get_repository_stats(db: Session = Depends(get_db)):
    """Get statistics for all repositories."""
    from models.repository import Repository
    
    repos = db.query(Repository).filter(Repository.is_active == True).all()
    
    return {
        "total_repositories": len(repos),
        "repositories": [
            {
                "name": r.full_name,
                "total_reviews": r.total_reviews,
                "average_grade": r.average_grade,
                "total_issues": r.total_issues_found,
                "primary_language": r.primary_language,
                "last_review": r.last_review_at.isoformat() if r.last_review_at else None
            }
            for r in repos
        ]
    }


@router.get("/leaderboard")
async def get_leaderboard(
    metric: str = Query("grade", regex="^(grade|issues|reviews)$"),
    limit: int = Query(10, le=50),
    db: Session = Depends(get_db)
):
    """Get leaderboard of repositories or developers."""
    from models.repository import Repository
    from sqlalchemy import desc
    
    if metric == "grade":
        repos = db.query(Repository).filter(
            Repository.average_grade.isnot(None)
        ).order_by(desc(Repository.average_grade)).limit(limit).all()
        
        return {
            "metric": "average_grade",
            "leaderboard": [
                {"rank": i+1, "name": r.full_name, "value": r.average_grade}
                for i, r in enumerate(repos)
            ]
        }
    
    elif metric == "reviews":
        repos = db.query(Repository).order_by(
            desc(Repository.total_reviews)
        ).limit(limit).all()
        
        return {
            "metric": "total_reviews",
            "leaderboard": [
                {"rank": i+1, "name": r.full_name, "value": r.total_reviews}
                for i, r in enumerate(repos)
            ]
        }
    
    elif metric == "issues":
        repos = db.query(Repository).order_by(
            Repository.total_issues_found
        ).limit(limit).all()
        
        return {
            "metric": "fewest_issues",
            "leaderboard": [
                {"rank": i+1, "name": r.full_name, "value": r.total_issues_found}
                for i, r in enumerate(repos)
            ]
        }

