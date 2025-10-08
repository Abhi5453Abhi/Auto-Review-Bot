"""
User and team management models.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class User(Base):
    """User/developer information."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # GitHub info
    github_username = Column(String(100), unique=True, nullable=False, index=True)
    github_id = Column(Integer, unique=True, index=True)
    email = Column(String(255), index=True)
    avatar_url = Column(String(500))
    
    # Profile
    full_name = Column(String(200))
    bio = Column(String(500))
    company = Column(String(200))
    location = Column(String(200))
    
    # Statistics
    total_prs_submitted = Column(Integer, default=0)
    total_reviews_received = Column(Integer, default=0)
    average_pr_grade = Column(Float)
    total_issues_fixed = Column(Integer, default=0)
    
    # Preferences
    notification_preferences = Column(JSON)
    preferred_languages = Column(JSON)
    
    # Access level
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    first_seen_at = Column(DateTime(timezone=True), server_default=func.now())
    last_active_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    team_memberships = relationship("TeamMember", back_populates="user")
    
    def __repr__(self):
        return f"<User {self.github_username} - {self.total_prs_submitted} PRs>"


class Team(Base):
    """Team/organization information."""
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Team info
    name = Column(String(200), unique=True, nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(1000))
    
    # GitHub organization
    github_org = Column(String(100), index=True)
    github_org_id = Column(Integer)
    
    # Settings
    is_active = Column(Boolean, default=True)
    default_review_config = Column(JSON)
    
    # Statistics
    total_members = Column(Integer, default=0)
    total_repositories = Column(Integer, default=0)
    total_reviews = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    members = relationship("TeamMember", back_populates="team")
    
    def __repr__(self):
        return f"<Team {self.name} - {self.total_members} members>"


class TeamMember(Base):
    """Team membership and roles."""
    __tablename__ = "team_members"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Relationships
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Role and permissions
    role = Column(String(50), default="member")  # admin, maintainer, member, viewer
    can_configure_reviews = Column(Boolean, default=False)
    can_view_analytics = Column(Boolean, default=True)
    can_manage_members = Column(Boolean, default=False)
    
    # Timestamps
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    team = relationship("Team", back_populates="members")
    user = relationship("User", back_populates="team_memberships")
    
    def __repr__(self):
        return f"<TeamMember {self.user.github_username if self.user else 'Unknown'} in {self.team.name if self.team else 'Unknown'}>"

