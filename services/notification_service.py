"""
Notification service - send alerts via Slack, Discord, Email, and webhooks.
"""
import logging
import requests
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models.notification import NotificationConfig, NotificationLog
from models.review import Review
from database import get_db_context

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for sending notifications across multiple channels."""
    
    @staticmethod
    def should_notify(
        review: Review,
        config: NotificationConfig
    ) -> tuple[bool, str]:
        """Determine if notification should be sent based on config and review."""
        # Check cooldown
        if config.last_notification_at:
            cooldown_end = config.last_notification_at + timedelta(minutes=config.cooldown_minutes)
            if datetime.utcnow() < cooldown_end:
                return False, "cooldown_active"
        
        # Check severity thresholds
        if review.security_issues > 0 and config.notify_on_high_severity:
            return True, "high_security_issues"
        
        if review.overall_grade and review.overall_grade < config.min_grade_threshold:
            return True, "low_grade"
        
        # Check medium severity
        if review.quality_issues > 5 and config.notify_on_medium_severity:
            return True, "quality_concerns"
        
        return False, "no_trigger"
    
    @staticmethod
    def send_slack_notification(
        webhook_url: str,
        review: Review,
        summary: str,
        db: Optional[Session] = None
    ) -> bool:
        """Send notification to Slack."""
        try:
            # Build Slack message
            color = "danger" if review.overall_grade and review.overall_grade < 6.0 else "warning"
            if review.overall_grade and review.overall_grade >= 8.0:
                color = "good"
            
            emoji = "🚨" if review.overall_grade and review.overall_grade < 6.0 else "⚠️"
            if review.overall_grade and review.overall_grade >= 8.0:
                emoji = "✅"
            
            payload = {
                "text": f"{emoji} Code Review Alert",
                "attachments": [
                    {
                        "color": color,
                        "title": f"PR #{review.pr_number}: {review.pr_title}",
                        "title_link": review.pr_url,
                        "fields": [
                            {
                                "title": "Repository",
                                "value": review.repo_full_name,
                                "short": True
                            },
                            {
                                "title": "Author",
                                "value": review.pr_author,
                                "short": True
                            },
                            {
                                "title": "Grade",
                                "value": f"{review.overall_grade:.1f}/10" if review.overall_grade else "N/A",
                                "short": True
                            },
                            {
                                "title": "Issues Found",
                                "value": str(review.total_issues),
                                "short": True
                            },
                            {
                                "title": "🔒 Security Issues",
                                "value": str(review.security_issues),
                                "short": True
                            },
                            {
                                "title": "✨ Quality Issues",
                                "value": str(review.quality_issues),
                                "short": True
                            }
                        ],
                        "text": summary[:500] if len(summary) > 500 else summary,
                        "footer": "Auto-Review-Bot",
                        "ts": int(datetime.utcnow().timestamp())
                    }
                ]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Sent Slack notification for review {review.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")
            return False
    
    @staticmethod
    def send_discord_notification(
        webhook_url: str,
        review: Review,
        summary: str,
        db: Optional[Session] = None
    ) -> bool:
        """Send notification to Discord."""
        try:
            # Build Discord embed
            color = 0xFF0000 if review.overall_grade and review.overall_grade < 6.0 else 0xFFA500
            if review.overall_grade and review.overall_grade >= 8.0:
                color = 0x00FF00
            
            embed = {
                "title": f"PR #{review.pr_number}: {review.pr_title}",
                "url": review.pr_url,
                "color": color,
                "fields": [
                    {"name": "Repository", "value": review.repo_full_name, "inline": True},
                    {"name": "Author", "value": review.pr_author, "inline": True},
                    {"name": "Grade", "value": f"{review.overall_grade:.1f}/10" if review.overall_grade else "N/A", "inline": True},
                    {"name": "Issues", "value": str(review.total_issues), "inline": True},
                    {"name": "🔒 Security", "value": str(review.security_issues), "inline": True},
                    {"name": "✨ Quality", "value": str(review.quality_issues), "inline": True},
                ],
                "description": summary[:500] if len(summary) > 500 else summary,
                "footer": {"text": "Auto-Review-Bot"},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            payload = {"embeds": [embed]}
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Sent Discord notification for review {review.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Discord notification: {e}")
            return False
    
    @staticmethod
    def send_email_notification(
        recipients: List[str],
        review: Review,
        summary: str,
        db: Optional[Session] = None
    ) -> bool:
        """Send email notification (placeholder - requires email service setup)."""
        # This would integrate with services like SendGrid, AWS SES, etc.
        logger.info(f"Email notification would be sent to {recipients} for review {review.id}")
        logger.warning("Email notification not implemented - requires email service configuration")
        return False
    
    @staticmethod
    def send_webhook_notification(
        webhook_url: str,
        review: Review,
        summary: str,
        db: Optional[Session] = None
    ) -> bool:
        """Send generic webhook notification."""
        try:
            payload = {
                "event": "review_completed",
                "review_id": review.id,
                "repo": review.repo_full_name,
                "pr_number": review.pr_number,
                "pr_title": review.pr_title,
                "pr_author": review.pr_author,
                "pr_url": review.pr_url,
                "grade": review.overall_grade,
                "total_issues": review.total_issues,
                "security_issues": review.security_issues,
                "quality_issues": review.quality_issues,
                "linter_issues": review.linter_issues,
                "summary": summary,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Sent webhook notification for review {review.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {e}")
            return False
    
    @staticmethod
    def notify_review_completed(
        review: Review,
        summary: str,
        db: Optional[Session] = None
    ):
        """Send notifications for completed review based on configured channels."""
        context_manager = None
        if db is None:
            context_manager = get_db_context()
            db = context_manager.__enter__()
        
        try:
            # Get notification configs for this repo
            configs = db.query(NotificationConfig).filter(
                NotificationConfig.repo_full_name == review.repo_full_name,
                NotificationConfig.is_active == True
            ).all()
            
            for config in configs:
                should_send, reason = NotificationService.should_notify(review, config)
                
                if not should_send:
                    logger.debug(f"Skipping notification for config {config.id}: {reason}")
                    continue
                
                success = False
                error_msg = None
                
                try:
                    if config.channel_type == 'slack' and config.webhook_url:
                        success = NotificationService.send_slack_notification(
                            config.webhook_url, review, summary, db
                        )
                    elif config.channel_type == 'discord' and config.webhook_url:
                        success = NotificationService.send_discord_notification(
                            config.webhook_url, review, summary, db
                        )
                    elif config.channel_type == 'email' and config.email_recipients:
                        success = NotificationService.send_email_notification(
                            config.email_recipients, review, summary, db
                        )
                    elif config.channel_type == 'webhook' and config.webhook_url:
                        success = NotificationService.send_webhook_notification(
                            config.webhook_url, review, summary, db
                        )
                    
                except Exception as e:
                    error_msg = str(e)
                    logger.error(f"Notification failed: {e}")
                
                # Log notification attempt
                notif_log = NotificationLog(
                    config_id=config.id,
                    channel_type=config.channel_type,
                    repo_full_name=review.repo_full_name,
                    pr_number=review.pr_number,
                    review_id=review.id,
                    trigger_reason=reason,
                    severity_level="high" if review.security_issues > 0 else "medium",
                    grade=review.overall_grade,
                    status="sent" if success else "failed",
                    success=success,
                    error_message=error_msg,
                    sent_at=datetime.utcnow() if success else None
                )
                db.add(notif_log)
                
                # Update config last notification time
                if success:
                    config.last_notification_at = datetime.utcnow()
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Error in notification process: {e}")
            if context_manager:
                db.rollback()
        finally:
            if context_manager:
                context_manager.__exit__(None, None, None)

