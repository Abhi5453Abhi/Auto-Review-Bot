"""
Markdown generation utilities for reports and comments.
"""
from typing import List, Dict, Optional


def generate_markdown_table(headers: List[str], rows: List[List[str]], title: Optional[str] = None) -> str:
    """Generate a markdown table."""
    lines = []
    
    if title:
        lines.append(f"### {title}\n")
    
    # Header row
    lines.append("| " + " | ".join(headers) + " |")
    
    # Separator
    lines.append("| " + " | ".join(["---" for _ in headers]) + " |")
    
    # Data rows
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    
    return '\n'.join(lines)


def generate_issue_list(issues: List[Dict]) -> str:
    """Generate markdown list of issues."""
    if not issues:
        return "No issues found. ✅"
    
    lines = []
    
    # Group by severity
    high = [i for i in issues if i.get('severity') == 'high']
    medium = [i for i in issues if i.get('severity') == 'medium']
    low = [i for i in issues if i.get('severity') == 'low']
    
    if high:
        lines.append("#### 🚨 High Severity\n")
        for issue in high:
            lines.append(f"- **Line {issue.get('line', '?')}**: {issue.get('message', '')}")
            if issue.get('code'):
                lines.append(f"  ```\n  {issue['code']}\n  ```")
        lines.append("")
    
    if medium:
        lines.append("#### ⚠️ Medium Severity\n")
        for issue in medium:
            lines.append(f"- **Line {issue.get('line', '?')}**: {issue.get('message', '')}")
        lines.append("")
    
    if low:
        lines.append("#### ℹ️ Low Severity\n")
        for issue in low[:5]:  # Limit low severity
            lines.append(f"- **Line {issue.get('line', '?')}**: {issue.get('message', '')}")
        if len(low) > 5:
            lines.append(f"- *...and {len(low) - 5} more*")
        lines.append("")
    
    return '\n'.join(lines)


def generate_summary_badge(grade: float) -> str:
    """Generate a colored badge for grade."""
    if grade >= 9.0:
        color = "brightgreen"
        label = "Excellent"
    elif grade >= 8.0:
        color = "green"
        label = "Good"
    elif grade >= 7.0:
        color = "yellowgreen"
        label = "Fair"
    elif grade >= 6.0:
        color = "yellow"
        label = "Needs Work"
    else:
        color = "red"
        label = "Poor"
    
    return f"![Grade](https://img.shields.io/badge/Grade-{grade:.1f}__{label}-{color})"


def generate_progress_bar(value: int, total: int, width: int = 20) -> str:
    """Generate a text-based progress bar."""
    if total == 0:
        percentage = 0
    else:
        percentage = value / total
    
    filled = int(width * percentage)
    bar = "█" * filled + "░" * (width - filled)
    
    return f"[{bar}] {percentage*100:.0f}%"


def generate_collapsible_section(title: str, content: str) -> str:
    """Generate a collapsible section in markdown."""
    return f"""<details>
<summary>{title}</summary>

{content}

</details>"""


def generate_code_block(code: str, language: str = "") -> str:
    """Generate a markdown code block."""
    return f"```{language}\n{code}\n```"


def generate_quote(text: str) -> str:
    """Generate a markdown quote."""
    return '\n'.join(f"> {line}" for line in text.split('\n'))


def generate_link(text: str, url: str) -> str:
    """Generate a markdown link."""
    return f"[{text}]({url})"


def generate_emoji_list(items: Dict[str, str]) -> str:
    """Generate a list with emojis."""
    return '\n'.join(f"{emoji} {text}" for emoji, text in items.items())

