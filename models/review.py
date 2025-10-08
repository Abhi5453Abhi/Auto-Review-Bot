"""
Review-related database models.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Review(Base):
    """Main review record for each PR review."""
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # PR Information
    repo_full_name = Column(String(255), nullable=False, index=True)
    pr_number = Column(Integer, nullable=False, index=True)
    pr_title = Column(String(500))
    pr_author = Column(String(100), index=True)
    pr_url = Column(String(500))
    
    # Review metadata
    commit_sha = Column(String(40), index=True)
    review_status = Column(String(50), default="pending")  # pending, completed, failed, error
    
    # Review results
    overall_grade = Column(Float)
    total_issues = Column(Integer, default=0)
    security_issues = Column(Integer, default=0)
    quality_issues = Column(Integer, default=0)
    linter_issues = Column(Integer, default=0)
    
    # Statistics
    files_analyzed = Column(Integer, default=0)
    lines_analyzed = Column(Integer, default=0)
    processing_time_seconds = Column(Float)
    
    # AI usage
    ai_model_used = Column(String(100))
    ai_tokens_used = Column(Integer)
    ai_cost = Column(Float)
    
    # Results storage
    summary_comment = Column(Text)
    inline_comments_count = Column(Integer, default=0)
    full_analysis = Column(JSON)  # Complete analysis results
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    completed_at = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    comments = relationship("ReviewComment", back_populates="review", cascade="all, delete-orphan")
    issues = relationship("ReviewIssue", back_populates="review", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Review {self.repo_full_name}#{self.pr_number} - Grade: {self.overall_grade}>"


class ReviewComment(Base):
    """Individual inline comments posted on the PR."""
    __tablename__ = "review_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Comment details
    file_path = Column(String(500), nullable=False)
    line_number = Column(Integer, nullable=False)
    comment_body = Column(Text, nullable=False)
    severity = Column(String(20))  # high, medium, low
    issue_type = Column(String(50))  # security, quality, linter, ai
    
    # GitHub metadata
    github_comment_id = Column(Integer)
    posted_at = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    review = relationship("Review", back_populates="comments")
    
    def __repr__(self):
        return f"<ReviewComment {self.file_path}:{self.line_number} - {self.severity}>"


class ReviewIssue(Base):
    """Detailed issue records for analysis and trends."""
    __tablename__ = "review_issues"
    
    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Issue details
    file_path = Column(String(500), nullable=False, index=True)
    line_number = Column(Integer)
    issue_type = Column(String(50), nullable=False, index=True)  # security, quality, linter
    severity = Column(String(20), nullable=False, index=True)  # high, medium, low
    category = Column(String(100), index=True)  # eval_usage, hardcoded_secret, long_function, etc.
    
    # Issue content
    message = Column(Text, nullable=False)
    code_snippet = Column(Text)
    recommendation = Column(Text)
    
    # Resolution tracking
    is_resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime(timezone=True))
    resolution_comment = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    review = relationship("Review", back_populates="issues")
    
    def __repr__(self):
        return f"<ReviewIssue {self.category} - {self.severity} - {self.file_path}:{self.line_number}>"

