import logging
from typing import Dict, List, Optional
from github import Github, GithubException
import requests

logger = logging.getLogger(__name__)


class GitHubHandler:
    """Handle GitHub API interactions."""
    
    def __init__(self, token: str):
        self.token = token
        self.github = Github(token)
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json"
        })
    
    def get_pr_info(self, repo_full_name: str, pr_number: int) -> Dict:
        """Get basic PR information."""
        try:
            repo = self.github.get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            
            return {
                "number": pr.number,
                "title": pr.title,
                "body": pr.body or "",
                "head_sha": pr.head.sha,
                "base_sha": pr.base.sha,
                "head_ref": pr.head.ref,
                "base_ref": pr.base.ref,
                "author": pr.user.login,
                "url": pr.html_url,
                "state": pr.state,
                "additions": pr.additions,
                "deletions": pr.deletions,
                "changed_files": pr.changed_files
            }
        except GithubException as e:
            logger.error(f"Error fetching PR info: {e}")
            raise
    
    def get_pr_files(self, repo_full_name: str, pr_number: int) -> List[Dict]:
        """Get list of files changed in the PR."""
        try:
            repo = self.github.get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            
            files = []
            for file in pr.get_files():
                files.append({
                    "filename": file.filename,
                    "status": file.status,
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "changes": file.changes,
                    "patch": file.patch if hasattr(file, 'patch') and file.patch else "",
                    "blob_url": file.blob_url,
                    "raw_url": file.raw_url
                })
            
            return files
        except GithubException as e:
            logger.error(f"Error fetching PR files: {e}")
            raise
    
    def get_file_content(self, repo_full_name: str, file_path: str, ref: str) -> Optional[str]:
        """Get file content at a specific commit."""
        try:
            repo = self.github.get_repo(repo_full_name)
            file_content = repo.get_contents(file_path, ref=ref)
            
            # Handle if it's a file (not a directory)
            if hasattr(file_content, 'decoded_content'):
                return file_content.decoded_content.decode('utf-8')
            return None
        except GithubException as e:
            logger.warning(f"Could not fetch content for {file_path}: {e}")
            return None
        except Exception as e:
            logger.warning(f"Error decoding file {file_path}: {e}")
            return None
    
    def post_review_comment(self, repo_full_name: str, pr_number: int, body: str):
        """Post a review comment on the PR."""
        try:
            repo = self.github.get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            
            # Post as a regular issue comment
            pr.create_issue_comment(body)
            logger.info(f"Posted review comment to PR #{pr_number}")
        except GithubException as e:
            logger.error(f"Error posting review comment: {e}")
            raise
    
    def post_review_with_inline_comments(
        self,
        repo_full_name: str,
        pr_number: int,
        commit_sha: str,
        body: str,
        inline_comments: List[Dict]
    ):
        """
        Post a review with inline line comments.
        
        inline_comments format:
        [
            {
                "path": "file.py",
                "line": 10,
                "body": "Comment text"
            }
        ]
        """
        try:
            repo = self.github.get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            
            # Format comments for GitHub API
            # GitHub expects: path, position (in diff), or line + side
            formatted_comments = []
            for comment in inline_comments:
                # Using line-based commenting (requires line number)
                formatted_comment = {
                    "path": comment["path"],
                    "body": comment["body"],
                    "line": comment["line"]
                }
                
                # Add side if specified (for multi-line comments)
                if "side" in comment:
                    formatted_comment["side"] = comment["side"]
                
                formatted_comments.append(formatted_comment)
            
            # Create a review with inline comments
            pr.create_review(
                body=body,
                commit_id=commit_sha,
                event="COMMENT",
                comments=formatted_comments
            )
            logger.info(f"Posted review with {len(formatted_comments)} inline comments to PR #{pr_number}")
        except GithubException as e:
            logger.error(f"Error posting review with inline comments: {e}")
            raise
    
    def post_review_with_line_comments(
        self,
        repo_full_name: str,
        pr_number: int,
        body: str,
        comments: List[Dict]
    ):
        """
        Legacy method - redirects to post_review_with_inline_comments.
        Kept for backward compatibility.
        """
        # Get PR info to get commit SHA
        pr_info = self.get_pr_info(repo_full_name, pr_number)
        self.post_review_with_inline_comments(
            repo_full_name,
            pr_number,
            pr_info["head_sha"],
            body,
            comments
        )

