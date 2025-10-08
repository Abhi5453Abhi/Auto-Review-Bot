"""
Analytics service - tracks metrics, trends, and generates insights.
"""
import logging
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from models.analytics import ReviewMetric, CostTracking, PerformanceLog
from models.review import Review
from database import get_db_context

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analytics and metrics tracking."""
    
    @staticmethod
    def record_review_metrics(
        review_id: int,
        db: Optional[Session] = None
    ):
        """Record daily metrics from a completed review."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            review = db.query(Review).filter(Review.id == review_id).first()
            if not review:
                return
            
            today = date.today()
            
            # Get or create metric record for today
            metric = db.query(ReviewMetric).filter(
                ReviewMetric.date == today,
                ReviewMetric.repo_full_name == review.repo_full_name,
                ReviewMetric.period_type == 'daily'
            ).first()
            
            if not metric:
                metric = ReviewMetric(
                    date=today,
                    period_type='daily',
                    repo_full_name=review.repo_full_name,
                    total_reviews=0,
                    total_prs=0,
                    total_issues=0
                )
                db.add(metric)
            
            # Update metrics
            metric.total_reviews += 1
            metric.total_prs += 1
            metric.total_issues += review.total_issues
            metric.security_issues += review.security_issues
            metric.quality_issues += review.quality_issues
            metric.linter_issues += review.linter_issues
            metric.total_files_analyzed += review.files_analyzed or 0
            metric.total_lines_analyzed += review.lines_analyzed or 0
            metric.total_ai_cost += review.ai_cost or 0
            metric.total_tokens_used += review.ai_tokens_used or 0
            
            # Recalculate averages
            all_today_reviews = db.query(Review).filter(
                Review.repo_full_name == review.repo_full_name,
                func.date(Review.created_at) == today
            ).all()
            
            grades = [r.overall_grade for r in all_today_reviews if r.overall_grade]
            if grades:
                metric.average_grade = sum(grades) / len(grades)
                metric.median_grade = sorted(grades)[len(grades) // 2]
            
            times = [r.processing_time_seconds for r in all_today_reviews if r.processing_time_seconds]
            if times:
                metric.average_processing_time = sum(times) / len(times)
            
            db.commit()
            logger.info(f"Updated metrics for {today}")
            
        except Exception as e:
            logger.error(f"Error recording metrics: {e}")
            if context_manager:
                db.rollback()
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def track_cost(
        service: str,
        operation: str,
        cost: float,
        repo_full_name: Optional[str] = None,
        pr_number: Optional[int] = None,
        review_id: Optional[int] = None,
        tokens_used: Optional[int] = None,
        model_used: Optional[str] = None,
        metadata: Optional[Dict] = None,
        db: Optional[Session] = None
    ):
        """Track API and service costs."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            cost_record = CostTracking(
                date=date.today(),
                service=service,
                operation=operation,
                total_cost=cost,
                repo_full_name=repo_full_name,
                pr_number=pr_number,
                review_id=review_id,
                tokens_used=tokens_used,
                model_used=model_used,
                metadata=metadata
            )
            
            db.add(cost_record)
            db.commit()
            
            logger.debug(f"Tracked cost: {service}/{operation} - ${cost:.4f}")
            
        except Exception as e:
            logger.error(f"Error tracking cost: {e}")
            if context_manager:
                db.rollback()
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def log_performance(
        operation: str,
        duration_seconds: float,
        component: Optional[str] = None,
        repo_full_name: Optional[str] = None,
        pr_number: Optional[int] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        metadata: Optional[Dict] = None,
        db: Optional[Session] = None
    ):
        """Log performance metrics for operations."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            perf_log = PerformanceLog(
                operation=operation,
                component=component,
                duration_seconds=duration_seconds,
                repo_full_name=repo_full_name,
                pr_number=pr_number,
                success=success,
                error_message=error_message,
                metadata=metadata
            )
            
            db.add(perf_log)
            db.commit()
            
        except Exception as e:
            logger.error(f"Error logging performance: {e}")
            if context_manager:
                db.rollback()
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_cost_summary(
        days: int = 30,
        repo_full_name: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Dict:
        """Get cost summary for specified period."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            start_date = date.today() - timedelta(days=days)
            
            query = db.query(CostTracking).filter(
                CostTracking.date >= start_date
            )
            
            if repo_full_name:
                query = query.filter(CostTracking.repo_full_name == repo_full_name)
            
            costs = query.all()
            
            total_cost = sum(c.total_cost for c in costs)
            total_tokens = sum(c.tokens_used or 0 for c in costs)
            
            # Group by service
            by_service = {}
            for cost in costs:
                if cost.service not in by_service:
                    by_service[cost.service] = 0
                by_service[cost.service] += cost.total_cost
            
            return {
                'period_days': days,
                'total_cost': total_cost,
                'total_tokens': total_tokens,
                'by_service': by_service,
                'average_per_day': total_cost / days if days > 0 else 0,
                'records': len(costs)
            }
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_performance_summary(
        operation: Optional[str] = None,
        hours: int = 24,
        db: Optional[Session] = None
    ) -> Dict:
        """Get performance summary for operations."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            start_time = datetime.utcnow() - timedelta(hours=hours)
            
            query = db.query(PerformanceLog).filter(
                PerformanceLog.timestamp >= start_time
            )
            
            if operation:
                query = query.filter(PerformanceLog.operation == operation)
            
            logs = query.all()
            
            if not logs:
                return {
                    'operation': operation,
                    'total_operations': 0,
                    'average_duration': 0,
                    'success_rate': 0
                }
            
            durations = [l.duration_seconds for l in logs]
            successes = [l for l in logs if l.success]
            
            return {
                'operation': operation or 'all',
                'period_hours': hours,
                'total_operations': len(logs),
                'successful': len(successes),
                'failed': len(logs) - len(successes),
                'success_rate': len(successes) / len(logs) * 100,
                'average_duration': sum(durations) / len(durations),
                'min_duration': min(durations),
                'max_duration': max(durations),
                'median_duration': sorted(durations)[len(durations) // 2]
            }
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_trend_analysis(
        repo_full_name: str,
        days: int = 30,
        db: Optional[Session] = None
    ) -> Dict:
        """Analyze trends for a repository."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            start_date = date.today() - timedelta(days=days)
            
            metrics = db.query(ReviewMetric).filter(
                ReviewMetric.repo_full_name == repo_full_name,
                ReviewMetric.date >= start_date,
                ReviewMetric.period_type == 'daily'
            ).order_by(ReviewMetric.date.asc()).all()
            
            if len(metrics) < 2:
                return {'trend': 'insufficient_data'}
            
            # Calculate trends
            grades = [m.average_grade for m in metrics if m.average_grade]
            issues = [m.total_issues for m in metrics]
            
            grade_trend = 'stable'
            if len(grades) >= 2:
                first_half_avg = sum(grades[:len(grades)//2]) / (len(grades)//2)
                second_half_avg = sum(grades[len(grades)//2:]) / (len(grades) - len(grades)//2)
                
                if second_half_avg > first_half_avg + 0.5:
                    grade_trend = 'improving'
                elif second_half_avg < first_half_avg - 0.5:
                    grade_trend = 'declining'
            
            issue_trend = 'stable'
            if len(issues) >= 2:
                first_half_avg = sum(issues[:len(issues)//2]) / (len(issues)//2)
                second_half_avg = sum(issues[len(issues)//2:]) / (len(issues) - len(issues)//2)
                
                if second_half_avg < first_half_avg * 0.8:
                    issue_trend = 'improving'
                elif second_half_avg > first_half_avg * 1.2:
                    issue_trend = 'worsening'
            
            return {
                'period_days': days,
                'data_points': len(metrics),
                'grade_trend': grade_trend,
                'issue_trend': issue_trend,
                'average_grade': sum(grades) / len(grades) if grades else 0,
                'total_reviews': sum(m.total_reviews for m in metrics),
                'total_issues': sum(m.total_issues for m in metrics)
            }
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)

