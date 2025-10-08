"""
Repository and configuration models.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Repository(Base):
    """Repository tracking and statistics."""
    __tablename__ = "repositories"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Repository info
    full_name = Column(String(255), unique=True, nullable=False, index=True)
    owner = Column(String(100), nullable=False, index=True)
    name = Column(String(155), nullable=False)
    
    # Settings
    is_active = Column(Boolean, default=True)
    auto_review_enabled = Column(Boolean, default=True)
    
    # Statistics
    total_reviews = Column(Integer, default=0)
    average_grade = Column(Float)
    total_issues_found = Column(Integer, default=0)
    total_prs_reviewed = Column(Integer, default=0)
    
    # Language detection
    primary_language = Column(String(50))
    detected_languages = Column(JSON)  # List of languages found
    
    # Timestamps
    first_review_at = Column(DateTime(timezone=True))
    last_review_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    configs = relationship("RepositoryConfig", back_populates="repository", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Repository {self.full_name} - {self.total_reviews} reviews>"


class RepositoryConfig(Base):
    """Per-repository configuration and custom rules."""
    __tablename__ = "repository_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Review settings
    min_grade_to_pass = Column(Float, default=6.0)
    auto_approve_threshold = Column(Float, default=9.0)
    block_merge_on_high_severity = Column(Boolean, default=True)
    
    # Analysis settings
    max_files_to_analyze = Column(Integer, default=20)
    max_file_size_kb = Column(Integer, default=500)
    analyze_test_files = Column(Boolean, default=False)
    
    # Language-specific settings
    python_linters = Column(JSON)  # ["flake8", "pylint", "black"]
    javascript_linters = Column(JSON)  # ["eslint", "prettier"]
    enabled_languages = Column(JSON)  # ["python", "javascript", "go"]
    
    # Custom rules
    custom_security_patterns = Column(JSON)  # List of regex patterns
    custom_quality_patterns = Column(JSON)
    ignored_patterns = Column(JSON)  # Patterns to ignore
    ignored_files = Column(JSON)  # File patterns to skip
    
    # AI settings
    ai_model = Column(String(100), default="claude-3-5-sonnet-20241022")
    ai_temperature = Column(Float, default=0.3)
    ai_max_tokens = Column(Integer, default=2000)
    enable_ai_review = Column(Boolean, default=True)
    
    # Notification settings
    notify_on_high_severity = Column(Boolean, default=True)
    notification_channels = Column(JSON)  # ["slack", "email"]
    slack_webhook_url = Column(String(500))
    email_recipients = Column(JSON)
    
    # Advanced features
    enable_inline_comments = Column(Boolean, default=True)
    max_inline_comments = Column(Integer, default=30)
    enable_auto_fix_suggestions = Column(Boolean, default=False)
    
    # Review schedule
    review_on_open = Column(Boolean, default=True)
    review_on_update = Column(Boolean, default=True)
    review_on_request = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    repository = relationship("Repository", back_populates="configs")
    
    def __repr__(self):
        return f"<RepositoryConfig for {self.repository.full_name if self.repository else 'Unknown'}>"

