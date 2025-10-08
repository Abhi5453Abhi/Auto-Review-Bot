"""
Command-line interface for Auto-Review-Bot management.
"""
import click
import sys
from rich.console import Console
from rich.table import Table
from rich import print as rprint
from database import init_db, reset_db, get_db_context
from models.repository import Repository
from models.review import Review
from services.review_service import ReviewService
from services.analytics_service import AnalyticsService

console = Console()


@click.group()
def cli():
    """Auto-Review-Bot CLI - Manage your code review bot."""
    pass


@cli.group()
def db():
    """Database management commands."""
    pass


@db.command()
def init():
    """Initialize the database."""
    try:
        init_db()
        console.print("[green]✓[/green] Database initialized successfully!")
    except Exception as e:
        console.print(f"[red]✗[/red] Error initializing database: {e}")
        sys.exit(1)


@db.command()
@click.option('--yes', is_flag=True, help='Skip confirmation')
def reset(yes):
    """Reset the database (WARNING: Deletes all data)."""
    if not yes:
        if not click.confirm('This will delete ALL data. Are you sure?'):
            console.print("Operation cancelled.")
            return
    
    try:
        reset_db()
        console.print("[green]✓[/green] Database reset successfully!")
    except Exception as e:
        console.print(f"[red]✗[/red] Error resetting database: {e}")
        sys.exit(1)


@cli.group()
def reviews():
    """Review management commands."""
    pass


@reviews.command()
@click.option('--repo', help='Filter by repository')
@click.option('--limit', default=10, help='Number of reviews to show')
def list(repo, limit):
    """List recent reviews."""
    with get_db_context() as db:
        query = db.query(Review)
        if repo:
            query = query.filter(Review.repo_full_name == repo)
        
        reviews_list = query.order_by(Review.created_at.desc()).limit(limit).all()
        
        if not reviews_list:
            console.print("[yellow]No reviews found.[/yellow]")
            return
        
        table = Table(title=f"Recent Reviews{' for ' + repo if repo else ''}")
        table.add_column("ID", style="cyan")
        table.add_column("Repository", style="green")
        table.add_column("PR", style="magenta")
        table.add_column("Author", style="blue")
        table.add_column("Grade", style="yellow")
        table.add_column("Issues", style="red")
        table.add_column("Status")
        
        for r in reviews_list:
            table.add_row(
                str(r.id),
                r.repo_full_name,
                f"#{r.pr_number}",
                r.pr_author,
                f"{r.overall_grade:.1f}/10" if r.overall_grade else "N/A",
                str(r.total_issues),
                r.review_status
            )
        
        console.print(table)


@reviews.command()
@click.argument('review_id', type=int)
def show(review_id):
    """Show detailed information about a review."""
    with get_db_context() as db:
        review = db.query(Review).filter(Review.id == review_id).first()
        
        if not review:
            console.print(f"[red]✗[/red] Review {review_id} not found.")
            sys.exit(1)
        
        console.print("\n[bold]Review Details[/bold]\n")
        console.print(f"ID: {review.id}")
        console.print(f"Repository: {review.repo_full_name}")
        console.print(f"PR: #{review.pr_number} - {review.pr_title}")
        console.print(f"Author: {review.pr_author}")
        console.print(f"Status: {review.review_status}")
        console.print(f"\n[bold]Results:[/bold]")
        console.print(f"  Grade: {review.overall_grade:.1f}/10" if review.overall_grade else "  Grade: N/A")
        console.print(f"  Total Issues: {review.total_issues}")
        console.print(f"  - Security: {review.security_issues}")
        console.print(f"  - Quality: {review.quality_issues}")
        console.print(f"  - Linter: {review.linter_issues}")
        console.print(f"\n[bold]Statistics:[/bold]")
        console.print(f"  Files Analyzed: {review.files_analyzed}")
        console.print(f"  Lines Analyzed: {review.lines_analyzed}")
        console.print(f"  Processing Time: {review.processing_time_seconds:.2f}s" if review.processing_time_seconds else "  Processing Time: N/A")
        console.print(f"  AI Tokens: {review.ai_tokens_used}" if review.ai_tokens_used else "  AI Tokens: N/A")


@cli.group()
def repos():
    """Repository management commands."""
    pass


@repos.command()
def list():
    """List all repositories."""
    with get_db_context() as db:
        repositories = db.query(Repository).order_by(Repository.total_reviews.desc()).all()
        
        if not repositories:
            console.print("[yellow]No repositories found.[/yellow]")
            return
        
        table = Table(title="Repositories")
        table.add_column("Name", style="green")
        table.add_column("Reviews", style="cyan")
        table.add_column("Avg Grade", style="yellow")
        table.add_column("Issues", style="red")
        table.add_column("Language", style="blue")
        table.add_column("Status")
        
        for repo in repositories:
            status = "✓ Active" if repo.is_active else "✗ Inactive"
            table.add_row(
                repo.full_name,
                str(repo.total_reviews),
                f"{repo.average_grade:.1f}" if repo.average_grade else "N/A",
                str(repo.total_issues_found),
                repo.primary_language or "Unknown",
                status
            )
        
        console.print(table)


@repos.command()
@click.argument('repo_name')
def stats(repo_name):
    """Show statistics for a repository."""
    with get_db_context() as db:
        repo = db.query(Repository).filter(Repository.full_name == repo_name).first()
        
        if not repo:
            console.print(f"[red]✗[/red] Repository {repo_name} not found.")
            sys.exit(1)
        
        console.print(f"\n[bold]Repository: {repo.full_name}[/bold]\n")
        console.print(f"Total Reviews: {repo.total_reviews}")
        console.print(f"Average Grade: {repo.average_grade:.1f}/10" if repo.average_grade else "Average Grade: N/A")
        console.print(f"Total Issues Found: {repo.total_issues_found}")
        console.print(f"Total PRs Reviewed: {repo.total_prs_reviewed}")
        console.print(f"Primary Language: {repo.primary_language or 'Unknown'}")
        console.print(f"Status: {'Active' if repo.is_active else 'Inactive'}")
        console.print(f"First Review: {repo.first_review_at}" if repo.first_review_at else "First Review: Never")
        console.print(f"Last Review: {repo.last_review_at}" if repo.last_review_at else "Last Review: Never")


@cli.group()
def analytics():
    """Analytics and metrics commands."""
    pass


@analytics.command()
@click.option('--repo', help='Repository name')
@click.option('--days', default=30, help='Number of days')
def summary(repo, days):
    """Show analytics summary."""
    with get_db_context() as db:
        if repo:
            stats = ReviewService.get_review_statistics(repo, db)
            console.print(f"\n[bold]Analytics for {repo} (Last {days} days)[/bold]\n")
        else:
            stats = ReviewService.get_review_statistics(None, db)
            console.print(f"\n[bold]Global Analytics (Last {days} days)[/bold]\n")
        
        console.print(f"Total Reviews: {stats['total_reviews']}")
        console.print(f"Average Grade: {stats['average_grade']:.1f}/10" if stats['average_grade'] else "Average Grade: N/A")
        console.print(f"Total Issues: {stats['total_issues']}")
        console.print(f"  - Security: {stats.get('security_issues', 0)}")
        console.print(f"  - Quality: {stats.get('quality_issues', 0)}")
        console.print(f"  - Linter: {stats.get('linter_issues', 0)}")


@analytics.command()
@click.option('--days', default=30, help='Number of days')
def costs(days):
    """Show cost analysis."""
    with get_db_context() as db:
        cost_summary = AnalyticsService.get_cost_summary(days=days, db=db)
        
        console.print(f"\n[bold]Cost Analysis (Last {days} days)[/bold]\n")
        console.print(f"Total Cost: ${cost_summary['total_cost']:.2f}")
        console.print(f"Average per Day: ${cost_summary['average_per_day']:.2f}")
        console.print(f"Total Tokens: {cost_summary['total_tokens']:,}")
        console.print(f"\n[bold]By Service:[/bold]")
        for service, cost in cost_summary['by_service'].items():
            console.print(f"  {service}: ${cost:.2f}")


@cli.command()
def version():
    """Show version information."""
    console.print("[bold]Auto-Review-Bot[/bold]")
    console.print("Version: 1.0.0")
    console.print("Python-based automated code review system")


if __name__ == '__main__':
    cli()

