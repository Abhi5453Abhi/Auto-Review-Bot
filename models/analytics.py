"""
Analytics and metrics tracking models.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON, Date
from sqlalchemy.sql import func
from database import Base


class ReviewMetric(Base):
    """Aggregated metrics for reviews."""
    __tablename__ = "review_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Time period
    date = Column(Date, nullable=False, index=True)
    period_type = Column(String(20), default="daily")  # daily, weekly, monthly
    
    # Scope
    repo_full_name = Column(String(255), index=True)
    user_github_username = Column(String(100), index=True)
    team_slug = Column(String(100), index=True)
    
    # Review statistics
    total_reviews = Column(Integer, default=0)
    total_prs = Column(Integer, default=0)
    average_grade = Column(Float)
    median_grade = Column(Float)
    
    # Issue statistics
    total_issues = Column(Integer, default=0)
    security_issues = Column(Integer, default=0)
    quality_issues = Column(Integer, default=0)
    linter_issues = Column(Integer, default=0)
    
    # Performance statistics
    average_processing_time = Column(Float)
    total_files_analyzed = Column(Integer, default=0)
    total_lines_analyzed = Column(Integer, default=0)
    
    # Cost tracking
    total_ai_cost = Column(Float, default=0.0)
    total_tokens_used = Column(Integer, default=0)
    
    # Language breakdown
    language_distribution = Column(JSON)  # {"python": 50, "javascript": 30, ...}
    
    # Trends
    grade_trend = Column(String(20))  # improving, declining, stable
    issue_trend = Column(String(20))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<ReviewMetric {self.date} - {self.total_reviews} reviews>"


class CostTracking(Base):
    """Detailed cost tracking for AI and infrastructure."""
    __tablename__ = "cost_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Time and scope
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    date = Column(Date, index=True)
    repo_full_name = Column(String(255), index=True)
    
    # Cost details
    service = Column(String(50), nullable=False)  # anthropic, openai, github_api, etc.
    operation = Column(String(100))  # review_generation, file_analysis, etc.
    
    # Usage metrics
    tokens_used = Column(Integer)
    api_calls = Column(Integer, default=1)
    processing_time_seconds = Column(Float)
    
    # Cost calculation
    unit_cost = Column(Float)
    total_cost = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    
    # Context
    model_used = Column(String(100))
    pr_number = Column(Integer)
    review_id = Column(Integer)
    
    # Additional metadata
    metadata = Column(JSON)
    
    def __repr__(self):
        return f"<CostTracking {self.service} - ${self.total_cost:.4f}>"


class PerformanceLog(Base):
    """Performance monitoring and optimization tracking."""
    __tablename__ = "performance_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Operation details
    operation = Column(String(100), nullable=False, index=True)
    component = Column(String(50))  # static_analyzer, ai_reviewer, github_handler, etc.
    
    # Performance metrics
    duration_seconds = Column(Float, nullable=False)
    memory_usage_mb = Column(Float)
    cpu_usage_percent = Column(Float)
    
    # Context
    repo_full_name = Column(String(255), index=True)
    pr_number = Column(Integer)
    files_processed = Column(Integer)
    lines_processed = Column(Integer)
    
    # Result
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    
    # Bottlenecks
    github_api_time = Column(Float)
    static_analysis_time = Column(Float)
    ai_analysis_time = Column(Float)
    database_time = Column(Float)
    
    # Additional data
    metadata = Column(JSON)
    
    def __repr__(self):
        return f"<PerformanceLog {self.operation} - {self.duration_seconds:.2f}s>"

