"""
HTML report generator using Jinja2 templates.
"""
import logging
from typing import Dict
from jinja2 import Template

logger = logging.getLogger(__name__)


class HTMLReportGenerator:
    """Generate HTML reports from review data."""
    
    REPORT_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Review Report - {{ data.metadata.pr_title }}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }
        .header h1 {
            margin: 0 0 10px 0;
        }
        .grade-badge {
            display: inline-block;
            padding: 10px 20px;
            border-radius: 5px;
            font-size: 24px;
            font-weight: bold;
            margin: 20px 0;
        }
        .grade-excellent { background-color: #10b981; }
        .grade-good { background-color: #3b82f6; }
        .grade-fair { background-color: #f59e0b; }
        .grade-poor { background-color: #ef4444; }
        .card {
            background: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .card h2 {
            margin-top: 0;
            color: #667eea;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .stat-box {
            padding: 15px;
            background: #f9fafb;
            border-radius: 5px;
            border-left: 4px solid #667eea;
        }
        .stat-label {
            font-size: 12px;
            color: #6b7280;
            text-transform: uppercase;
            margin-bottom: 5px;
        }
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            color: #1f2937;
        }
        .issue-high { color: #ef4444; }
        .issue-medium { color: #f59e0b; }
        .issue-low { color: #3b82f6; }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }
        th {
            background-color: #f9fafb;
            font-weight: 600;
            color: #374151;
        }
        .footer {
            text-align: center;
            color: #6b7280;
            margin-top: 40px;
            padding: 20px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 Code Review Report</h1>
        <p><strong>Repository:</strong> {{ data.metadata.repository }}</p>
        <p><strong>PR #{{ data.metadata.pr_number }}:</strong> {{ data.metadata.pr_title }}</p>
        <p><strong>Author:</strong> {{ data.metadata.author }}</p>
        <p><strong>Date:</strong> {{ data.metadata.created_at }}</p>
    </div>

    <div class="card">
        <h2>📊 Overall Assessment</h2>
        <div class="grade-badge {% if data.results.grade >= 9 %}grade-excellent{% elif data.results.grade >= 7 %}grade-good{% elif data.results.grade >= 6 %}grade-fair{% else %}grade-poor{% endif %}">
            Grade: {{ "%.1f"|format(data.results.grade) }}/10
        </div>
        <div class="stats-grid">
            <div class="stat-box">
                <div class="stat-label">Total Issues</div>
                <div class="stat-value">{{ data.results.total_issues }}</div>
            </div>
            <div class="stat-box">
                <div class="stat-label">Security Issues</div>
                <div class="stat-value issue-high">{{ data.results.issues_by_type.security }}</div>
            </div>
            <div class="stat-box">
                <div class="stat-label">Quality Issues</div>
                <div class="stat-value issue-medium">{{ data.results.issues_by_type.quality }}</div>
            </div>
            <div class="stat-box">
                <div class="stat-label">Linter Issues</div>
                <div class="stat-value issue-low">{{ data.results.issues_by_type.linter }}</div>
            </div>
        </div>
    </div>

    <div class="card">
        <h2>📈 Statistics</h2>
        <table>
            <tr>
                <th>Metric</th>
                <th>Value</th>
            </tr>
            <tr>
                <td>Files Analyzed</td>
                <td>{{ data.statistics.files_analyzed }}</td>
            </tr>
            <tr>
                <td>Lines Analyzed</td>
                <td>{{ data.statistics.lines_analyzed }}</td>
            </tr>
            <tr>
                <td>Processing Time</td>
                <td>{{ data.statistics.processing_time }}</td>
            </tr>
            <tr>
                <td>Inline Comments</td>
                <td>{{ data.statistics.inline_comments }}</td>
            </tr>
        </table>
    </div>

    <div class="card">
        <h2>🧠 AI Analysis</h2>
        <p><strong>Model:</strong> {{ data.ai_usage.model }}</p>
        <p><strong>Tokens Used:</strong> {{ data.ai_usage.tokens }}</p>
        <p><strong>Cost:</strong> {{ data.ai_usage.cost }}</p>
    </div>

    <div class="card">
        <h2>📝 Summary</h2>
        <div style="white-space: pre-wrap;">{{ data.summary }}</div>
    </div>

    <div class="footer">
        <p>Generated by Auto-Review-Bot</p>
        <p>Powered by AI and Static Analysis</p>
    </div>
</body>
</html>
    """
    
    @staticmethod
    def generate(review_data: Dict) -> str:
        """Generate HTML report from review data."""
        try:
            template = Template(HTMLReportGenerator.REPORT_TEMPLATE)
            html = template.render(data=review_data)
            return html
        except Exception as e:
            logger.error(f"Error generating HTML report: {e}")
            raise
    
    @staticmethod
    def save_to_file(review_data: Dict, filename: str):
        """Generate and save HTML report to file."""
        html = HTMLReportGenerator.generate(review_data)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)
        
        logger.info(f"HTML report saved to {filename}")

