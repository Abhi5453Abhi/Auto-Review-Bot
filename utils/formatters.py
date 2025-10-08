"""
Formatting utilities for displaying data.
"""
from typing import Optional


def format_grade(grade: Optional[float]) -> str:
    """Format a grade with emoji indicator."""
    if grade is None:
        return "N/A"
    
    emoji = ""
    if grade >= 9.0:
        emoji = "🌟"
    elif grade >= 8.0:
        emoji = "👍"
    elif grade >= 7.0:
        emoji = "✅"
    elif grade >= 6.0:
        emoji = "⚠️"
    else:
        emoji = "❌"
    
    return f"{emoji} {grade:.1f}/10"


def format_duration(seconds: Optional[float]) -> str:
    """Format duration in human-readable format."""
    if seconds is None:
        return "N/A"
    
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def format_file_size(bytes_size: Optional[int]) -> str:
    """Format file size in human-readable format."""
    if bytes_size is None:
        return "N/A"
    
    if bytes_size < 1024:
        return f"{bytes_size}B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f}KB"
    elif bytes_size < 1024 * 1024 * 1024:
        return f"{bytes_size / (1024 * 1024):.1f}MB"
    else:
        return f"{bytes_size / (1024 * 1024 * 1024):.1f}GB"


def format_number(num: Optional[int]) -> str:
    """Format large numbers with commas."""
    if num is None:
        return "N/A"
    return f"{num:,}"


def format_percentage(value: float, total: float) -> str:
    """Format as percentage."""
    if total == 0:
        return "0%"
    return f"{(value / total * 100):.1f}%"


def format_cost(amount: Optional[float], currency: str = "USD") -> str:
    """Format cost with currency symbol."""
    if amount is None:
        return "N/A"
    
    symbols = {"USD": "$", "EUR": "€", "GBP": "£"}
    symbol = symbols.get(currency, currency)
    
    return f"{symbol}{amount:.2f}"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_severity_emoji(severity: str) -> str:
    """Get emoji for severity level."""
    emojis = {
        "high": "🚨",
        "medium": "⚠️",
        "low": "ℹ️",
        "critical": "🔴",
        "info": "💡"
    }
    return emojis.get(severity.lower(), "•")


def format_issue_type_emoji(issue_type: str) -> str:
    """Get emoji for issue type."""
    emojis = {
        "security": "🔒",
        "quality": "✨",
        "linter": "📝",
        "performance": "⚡",
        "bug": "🐛",
        "style": "🎨"
    }
    return emojis.get(issue_type.lower(), "•")

