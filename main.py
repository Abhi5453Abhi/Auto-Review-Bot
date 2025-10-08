from fastapi import FastAPI, Request, HTTPException, Header, BackgroundTasks
from fastapi.responses import JSONResponse
import hmac
import hashlib
import logging
from typing import Optional
from config import settings
from github_handler import GitHubHandler
from review_engine import ReviewEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Auto-Review-Bot",
    description="Automated code review bot for GitHub Pull Requests",
    version="1.0.0"
)

github_handler = GitHubHandler(settings.github_token)
review_engine = ReviewEngine(settings.anthropic_api_key)


def verify_github_signature(payload: bytes, signature: Optional[str]) -> bool:
    """Verify GitHub webhook signature for security."""
    if not settings.github_webhook_secret:
        logger.warning("GitHub webhook secret not configured - skipping signature verification")
        return True
    
    if not signature:
        return False
    
    expected_signature = "sha256=" + hmac.new(
        settings.github_webhook_secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "running",
        "service": "Auto-Review-Bot",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "github_configured": bool(settings.github_token),
        "ai_configured": bool(settings.anthropic_api_key)
    }


@app.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_github_event: Optional[str] = Header(None),
    x_hub_signature_256: Optional[str] = Header(None)
):
    """Handle GitHub webhook events."""
    try:
        # Get raw payload for signature verification
        payload = await request.body()
        
        # Verify signature
        if not verify_github_signature(payload, x_hub_signature_256):
            logger.error("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Parse JSON payload
        event_data = await request.json()
        
        logger.info(f"Received GitHub event: {x_github_event}")
        
        # Handle pull request events
        if x_github_event == "pull_request":
            action = event_data.get("action")
            
            # Trigger review on opened or synchronize (updated) events
            if action in ["opened", "synchronize"]:
                pr_data = event_data.get("pull_request", {})
                repo_full_name = event_data.get("repository", {}).get("full_name")
                pr_number = pr_data.get("number")
                
                logger.info(f"Triggering background review for PR #{pr_number} in {repo_full_name} (action: {action})")
                
                # Process the PR review in background task
                background_tasks.add_task(process_pr_review, repo_full_name, pr_number)
                
                return JSONResponse(content={
                    "status": "review_queued",
                    "pr_number": pr_number,
                    "repo": repo_full_name
                })
        
        return JSONResponse(content={"status": "event_received"})
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


async def process_pr_review(repo_full_name: str, pr_number: int):
    """Process a pull request and post review (runs in background)."""
    try:
        logger.info(f"[Background Task] Starting review for {repo_full_name} PR #{pr_number}")
        
        # Fetch PR diff and files
        pr_info = github_handler.get_pr_info(repo_full_name, pr_number)
        changed_files = github_handler.get_pr_files(repo_full_name, pr_number)
        
        logger.info(f"Found {len(changed_files)} changed files")
        
        # Filter files (limit size and count)
        filtered_files = []
        for file in changed_files[:settings.max_files_to_analyze]:
            if file.get("status") == "removed":
                continue
            
            # Check file size
            file_size_kb = file.get("changes", 0)
            if file_size_kb > settings.max_file_size_kb:
                logger.warning(f"Skipping large file: {file.get('filename')} ({file_size_kb} KB)")
                continue
            
            # Fetch file content
            file_content = github_handler.get_file_content(
                repo_full_name,
                file.get("filename"),
                pr_info.get("head_sha")
            )
            
            filtered_files.append({
                "filename": file.get("filename"),
                "patch": file.get("patch", ""),
                "content": file_content,
                "additions": file.get("additions", 0),
                "deletions": file.get("deletions", 0)
            })
        
        logger.info(f"Analyzing {len(filtered_files)} files")
        
        # Perform review
        review_result = await review_engine.review_changes(
            pr_info=pr_info,
            changed_files=filtered_files
        )
        
        # Post review with inline comments if available
        inline_comments = review_result.get("inline_comments", [])
        
        if inline_comments:
            logger.info(f"Posting review with {len(inline_comments)} inline comments")
            try:
                github_handler.post_review_with_inline_comments(
                    repo_full_name,
                    pr_number,
                    pr_info.get("head_sha"),
                    review_result["comment"],
                    inline_comments
                )
            except Exception as e:
                logger.error(f"Failed to post inline comments: {e}")
                # Fallback to regular comment
                github_handler.post_review_comment(
                    repo_full_name,
                    pr_number,
                    review_result["comment"]
                )
        else:
            # Post regular comment if no inline comments
            github_handler.post_review_comment(
                repo_full_name,
                pr_number,
                review_result["comment"]
            )
        
        logger.info(f"[Background Task] Review completed and posted for PR #{pr_number}")
        
    except Exception as e:
        logger.error(f"Error in PR review process: {str(e)}", exc_info=True)
        # Try to post error comment
        try:
            error_comment = f"🤖 **Auto-Review-Bot Error**\n\nSorry, I encountered an error while reviewing this PR:\n```\n{str(e)}\n```"
            github_handler.post_review_comment(repo_full_name, pr_number, error_comment)
        except:
            pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

