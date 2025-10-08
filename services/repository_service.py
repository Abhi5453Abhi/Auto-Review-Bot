"""
Repository service - manages repository configurations and settings.
"""
import logging
from typing import Dict, Optional
from sqlalchemy.orm import Session
from models.repository import Repository, RepositoryConfig
from database import get_db_context

logger = logging.getLogger(__name__)


class RepositoryService:
    """Service for repository management."""
    
    @staticmethod
    def get_or_create_repository(
        full_name: str,
        owner: str,
        name: str,
        primary_language: Optional[str] = None,
        db: Optional[Session] = None
    ) -> Repository:
        """Get existing repository or create new one."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            repo = db.query(Repository).filter(
                Repository.full_name == full_name
            ).first()
            
            if not repo:
                repo = Repository(
                    full_name=full_name,
                    owner=owner,
                    name=name,
                    primary_language=primary_language,
                    is_active=True,
                    auto_review_enabled=True
                )
                db.add(repo)
                db.commit()
                db.refresh(repo)
                
                # Create default config
                RepositoryService.create_default_config(repo.id, db)
                
                logger.info(f"Created new repository: {full_name}")
            
            return repo
            
        except Exception as e:
            logger.error(f"Error getting/creating repository: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def create_default_config(
        repository_id: int,
        db: Optional[Session] = None
    ) -> RepositoryConfig:
        """Create default configuration for a repository."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            config = RepositoryConfig(
                repository_id=repository_id,
                min_grade_to_pass=6.0,
                auto_approve_threshold=9.0,
                block_merge_on_high_severity=True,
                max_files_to_analyze=20,
                max_file_size_kb=500,
                analyze_test_files=False,
                python_linters=["flake8"],
                javascript_linters=["eslint"],
                enabled_languages=["python", "javascript", "typescript", "go"],
                enable_ai_review=True,
                enable_inline_comments=True,
                max_inline_comments=30,
                review_on_open=True,
                review_on_update=True,
                notify_on_high_severity=True
            )
            
            db.add(config)
            db.commit()
            db.refresh(config)
            
            logger.info(f"Created default config for repository {repository_id}")
            return config
            
        except Exception as e:
            logger.error(f"Error creating default config: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def get_config(
        repo_full_name: str,
        db: Optional[Session] = None
    ) -> Optional[RepositoryConfig]:
        """Get configuration for a repository."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            repo = db.query(Repository).filter(
                Repository.full_name == repo_full_name
            ).first()
            
            if not repo:
                return None
            
            return repo.configs
            
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def update_config(
        repo_full_name: str,
        config_updates: Dict,
        db: Optional[Session] = None
    ) -> RepositoryConfig:
        """Update repository configuration."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            repo = db.query(Repository).filter(
                Repository.full_name == repo_full_name
            ).first()
            
            if not repo:
                raise ValueError(f"Repository {repo_full_name} not found")
            
            config = repo.configs
            if not config:
                config = RepositoryService.create_default_config(repo.id, db)
            
            # Update fields
            for key, value in config_updates.items():
                if hasattr(config, key):
                    setattr(config, key, value)
            
            db.commit()
            db.refresh(config)
            
            logger.info(f"Updated config for {repo_full_name}")
            return config
            
        except Exception as e:
            logger.error(f"Error updating config: {e}")
            if context_manager:
                db.rollback()
            raise
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)
    
    @staticmethod
    def update_statistics(
        repo_full_name: str,
        review_data: Dict,
        db: Optional[Session] = None
    ):
        """Update repository statistics after a review."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            repo = db.query(Repository).filter(
                Repository.full_name == repo_full_name
            ).first()
            
            if not repo:
                return
            
            # Update statistics
            repo.total_reviews += 1
            repo.total_prs_reviewed += 1
            repo.total_issues_found += review_data.get('total_issues', 0)
            
            # Update average grade
            if review_data.get('overall_grade'):
                if repo.average_grade:
                    # Running average
                    repo.average_grade = (
                        (repo.average_grade * (repo.total_reviews - 1) + review_data['overall_grade'])
                        / repo.total_reviews
                    )
                else:
                    repo.average_grade = review_data['overall_grade']
            
            # Update last review time
            repo.last_review_at = datetime.utcnow()
            
            if not repo.first_review_at:
                repo.first_review_at = datetime.utcnow()
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Error updating repository statistics: {e}")
            if context_manager:
                db.rollback()
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)


from datetime import datetime

