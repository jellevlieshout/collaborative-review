"""
Code Review Service API Routes
Handles authentication, repositories, reviews, and human/AI collaboration
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException, Request, Header, Query, Body
from pydantic import BaseModel, EmailStr

from ..couchbase.models import (
    UserProfileModel, SessionModel, ReviewModel, 
    CommentModel, RepositoryModel
)
from ..couchbase.models.user_profile import UserName, UserPreferences
from .utils import CouchbaseDB
from ..utils import log

logger = log.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Request/Response Models
# ============================================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    token: str
    user: dict


class ConnectRepoRequest(BaseModel):
    provider: str = "github"
    full_name: str  # e.g., "owner/repo"
    oauth_token: Optional[str] = None
    install_id: Optional[str] = None


class WebhookEvent(BaseModel):
    event_type: str  # pr_opened, pr_updated, push, etc.
    repo_id: str
    pr_number: Optional[int] = None
    commit_sha: Optional[str] = None
    branch: Optional[str] = None
    data: dict = {}


class CreateReviewRequest(BaseModel):
    repo_id: str
    pr_number: Optional[int] = None
    commit_sha: Optional[str] = None
    branch: Optional[str] = None
    title: str = ""
    description: str = ""
    ai_reviewers: List[str] = ["gpt-4"]
    human_reviewers: List[str] = []


class UpdateReviewRequest(BaseModel):
    status: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None


class CreateCommentRequest(BaseModel):
    content: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    code_snippet: Optional[str] = None


class AIResultsCallback(BaseModel):
    workflow_token: str
    summary: str
    file_comments: List[dict] = []
    overall_risk: str = "medium"
    suggestions: List[str] = []


# ============================================================================
# Helper Functions
# ============================================================================

def hash_password(password: str) -> str:
    """Hash password using SHA256 (in production, use bcrypt or argon2)."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return hash_password(password) == hashed


async def get_user_from_session(db: CouchbaseDB, session_id: str) -> Optional[UserProfileModel]:
    """Get user from session ID."""
    try:
        session = await SessionModel.get(db, id=UUID(session_id))
        if not session:
            return None
        
        # Check if session is expired
        if session.expires_at < datetime.utcnow():
            return None
        
        # Get user profile
        user_id = session.user_id.replace("user::", "")
        user = await UserProfileModel.get(db, id=UUID(user_id))
        return user
    except Exception as e:
        logger.error(f"Error getting user from session: {e}")
        return None


# ============================================================================
# 1. Authentication & User Management
# ============================================================================

@router.post("/auth/register", response_model=AuthResponse, status_code=201)
async def register(request: RegisterRequest, db: CouchbaseDB):
    """Create a new user account."""
    try:
        # Check if user already exists by email lookup
        email_lookup_key = f"email_lookup::{request.email.lower()}"
        
        # Direct KV operation - get cluster and access collection directly
        cluster = await db.get_cluster()
        bucket = cluster.bucket(db._config.bucket)
        collection = bucket.scope("_default").collection("user_profiles")
        
        try:
            existing_lookup = collection.get(email_lookup_key)
            if existing_lookup:
                raise HTTPException(status_code=400, detail="Email already registered")
        except Exception:
            # Document doesn't exist, which is what we want
            pass
        
        user_id = uuid4()
        
        # Parse name into first and last name
        name_parts = request.name.strip().split(maxsplit=1)
        first_name = name_parts[0] if len(name_parts) > 0 else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""
        
        # Create user profile
        user = UserProfileModel(
            id=user_id,
            email=request.email,
            hashed_password=hash_password(request.password),
            name=UserName(first=first_name, last=last_name),
            roles=["user"],
            status="active",
            preferences=UserPreferences()
        )
        await UserProfileModel.upsert(db, user)
        
        # Create email lookup entry for fast login
        collection.upsert(email_lookup_key, {
            "user_id": str(user_id),
            "email": request.email,
            "type": "email_lookup"
        })
        
        # Create session
        session_id = uuid4()
        session = SessionModel(
            id=session_id,
            user_id=f"user::{user_id}",
            ip="0.0.0.0",  # In production, get from request
            user_agent="API",
            expires_at=datetime.utcnow() + timedelta(hours=2)
        )
        await SessionModel.upsert(db, session)
        
        return AuthResponse(
            token=str(session_id),
            user={
                "id": str(user_id),
                "email": user.email,
                "name": f"{user.name.first} {user.name.last}".strip()
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/login", response_model=AuthResponse)
async def login(request: LoginRequest, db: CouchbaseDB):
    """Verify password and issue session/JWT."""
    try:
        # Look up user by email using direct KV operation
        email_lookup_key = f"email_lookup::{request.email.lower()}"
        
        # Direct KV operation - get cluster and access collection directly
        cluster = await db.get_cluster()
        bucket = cluster.bucket(db._config.bucket)
        collection = bucket.scope("_default").collection("user_profiles")
        
        try:
            lookup_result = collection.get(email_lookup_key)
            lookup_doc = lookup_result.content_as[dict]
        except Exception as e:
            logger.debug(f"Email lookup failed: {e}")
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Get the actual user document
        user_id = lookup_doc.get("user_id")
        user = await UserProfileModel.get(db, id=UUID(user_id))
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Verify password
        if not verify_password(request.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Check if user is active
        if user.status != "active":
            raise HTTPException(status_code=403, detail="Account is not active")
        
        # Create new session
        session_id = uuid4()
        session = SessionModel(
            id=session_id,
            user_id=f"user::{user.id}",
            ip="0.0.0.0",  # In production, get from request
            user_agent="API",
            expires_at=datetime.utcnow() + timedelta(hours=2)
        )
        await SessionModel.upsert(db, session)
        
        return AuthResponse(
            token=str(session_id),
            user={
                "id": str(user.id),
                "email": user.email,
                "name": f"{user.name.first} {user.name.last}".strip()
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auth/me")
async def get_current_user(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Return profile of current user."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    return {
        "id": str(user.id),
        "email": user.email,
        "name": f"{user.name.first} {user.name.last}".strip(),
        "settings": {
            "notifications": user.preferences.notifications,
            "darkMode": False  # Default to False for now
        }
    }


@router.post("/auth/logout")
async def logout(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Revoke the session/JWT."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    
    try:
        await SessionModel.delete(db, id=UUID(session_id))
        return {"message": "Logged out successfully"}
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 2. Repository Connections
# ============================================================================

@router.post("/repos/connect", status_code=201)
async def connect_repository(
    request: ConnectRepoRequest,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Store OAuth token or GitHub App installation ID."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        repo = RepositoryModel(
            owner_id=f"user::{user.id}",
            provider=request.provider,
            full_name=request.full_name,
            oauth_token=request.oauth_token,
            install_id=request.install_id,
            webhook_enabled=False
        )
        await RepositoryModel.upsert(db, repo)
        
        return {
            "repo_id": str(repo.id),
            "full_name": repo.full_name,
            "provider": repo.provider,
            "message": "Repository connected successfully"
        }
    except Exception as e:
        logger.error(f"Error connecting repository: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/repos")
async def list_repositories(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None),
    limit: int = Query(50, ge=1, le=100)
):
    """List connected repos."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        # In production, filter by owner_id
        repos = await RepositoryModel.list(db, limit=limit)
        return {
            "repositories": [
                {
                    "id": str(repo.id),
                    "full_name": repo.full_name,
                    "provider": repo.provider,
                    "webhook_enabled": repo.webhook_enabled,
                    "created_at": repo.created_at.isoformat()
                }
                for repo in repos
            ]
        }
    except Exception as e:
        logger.error(f"Error listing repositories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/repos/webhook")
async def handle_webhook(event: WebhookEvent, db: CouchbaseDB):
    """
    Endpoint GitHub calls for PR events.
    Stores webhook events and triggers Temporal workflow.
    """
    try:
        logger.info(f"Received webhook: {event.event_type} for repo {event.repo_id}")
        
        # TODO: Store event in transactions.events collection
        # TODO: Trigger Temporal workflow for automated code review
        
        return {
            "message": "Webhook received",
            "event_type": event.event_type,
            "status": "queued"
        }
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 3. Code Review Management
# ============================================================================

@router.post("/reviews", status_code=201)
async def create_review(
    request: CreateReviewRequest,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Start a review for a specific PR or commit."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = ReviewModel(
            repo_id=request.repo_id,
            pr_number=request.pr_number,
            commit_sha=request.commit_sha,
            branch=request.branch,
            title=request.title,
            description=request.description,
            owner_id=f"user::{user.id}",
            ai_reviewers=request.ai_reviewers,
            human_reviewers=request.human_reviewers,
            status="pending"
        )
        await ReviewModel.upsert(db, review)
        
        # TODO: Kick off Temporal workflow
        workflow_id = f"review-{review.id}"
        review.workflow_id = workflow_id
        review.workflow_status = "started"
        await ReviewModel.upsert(db, review)
        
        return {
            "review_id": str(review.id),
            "status": review.status,
            "workflow_id": workflow_id,
            "message": "Review created and workflow started"
        }
    except Exception as e:
        logger.error(f"Error creating review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews")
async def list_reviews(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None),
    limit: int = Query(50, ge=1, le=100)
):
    """List reviews for the authenticated user."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        reviews = await ReviewModel.list(db, limit=limit)
        return {
            "reviews": [
                {
                    "id": str(review.id),
                    "repo_id": review.repo_id,
                    "pr_number": review.pr_number,
                    "title": review.title,
                    "status": review.status,
                    "overall_risk": review.overall_risk,
                    "created_at": review.created_at.isoformat(),
                    "updated_at": review.updated_at.isoformat()
                }
                for review in reviews
            ]
        }
    except Exception as e:
        logger.error(f"Error listing reviews: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews/{review_id}")
async def get_review(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Retrieve full review info."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        return {
            "id": str(review.id),
            "repo_id": review.repo_id,
            "pr_number": review.pr_number,
            "commit_sha": review.commit_sha,
            "title": review.title,
            "description": review.description,
            "status": review.status,
            "owner_id": review.owner_id,
            "ai_reviewers": review.ai_reviewers,
            "human_reviewers": review.human_reviewers,
            "overall_risk": review.overall_risk,
            "workflow_id": review.workflow_id,
            "workflow_status": review.workflow_status,
            "created_at": review.created_at.isoformat(),
            "updated_at": review.updated_at.isoformat(),
            "completed_at": review.completed_at.isoformat() if review.completed_at else None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/reviews/{review_id}")
async def update_review(
    review_id: UUID,
    update: UpdateReviewRequest,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Update review state (admin or workflow callback)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # Update fields
        if update.status:
            review.status = update.status
        if update.title:
            review.title = update.title
        if update.description:
            review.description = update.description
        
        review.updated_at = datetime.utcnow()
        
        if update.status == "completed":
            review.completed_at = datetime.utcnow()
        
        await ReviewModel.upsert(db, review)
        
        return {"message": "Review updated successfully", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/reviews/{review_id}")
async def delete_review(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Delete review (only if not started or user has permission)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # Check if review can be deleted
        if review.status in ["in_progress", "completed"]:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete review that is in progress or completed"
            )
        
        await ReviewModel.delete(db, id=review_id)
        return {"message": "Review deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 4. AI Review Results
# ============================================================================

@router.post("/reviews/{review_id}/ai-callback")
async def ai_results_callback(
    review_id: UUID,
    results: AIResultsCallback,
    db: CouchbaseDB
):
    """Called by Temporal activity worker when AI analysis is finished."""
    try:
        # TODO: Verify workflow_token for security
        
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # Store AI results
        review.overall_risk = results.overall_risk
        review.status = "completed"
        review.completed_at = datetime.utcnow()
        review.updated_at = datetime.utcnow()
        
        await ReviewModel.upsert(db, review)
        
        # Store comments from AI
        for file_comment in results.file_comments:
            comment = CommentModel(
                review_id=f"item::{review_id}",
                author_id="system::ai",
                content=file_comment.get("content", ""),
                comment_type="ai",
                file_path=file_comment.get("file_path"),
                line_number=file_comment.get("line_number"),
                severity=file_comment.get("severity", "info")
            )
            await CommentModel.upsert(db, comment)
        
        return {"message": "AI results stored successfully", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing AI callback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews/{review_id}/ai-results")
async def get_ai_results(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Get structured AI analysis results."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # Get AI comments
        # In production, filter comments by review_id and comment_type="ai"
        comments = await CommentModel.list(db, limit=100)
        ai_comments = [
            c for c in comments 
            if c.review_id == f"item::{review_id}" and c.comment_type == "ai"
        ]
        
        return {
            "review_id": str(review_id),
            "overall_risk": review.overall_risk,
            "status": review.status,
            "summary": f"Found {len(ai_comments)} potential issues",
            "file_comments": [
                {
                    "content": c.content,
                    "file_path": c.file_path,
                    "line_number": c.line_number,
                    "severity": c.severity
                }
                for c in ai_comments
            ],
            "suggestions": []  # TODO: Extract from AI analysis
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting AI results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 5. Human Reviewer Workflow
# ============================================================================

@router.post("/reviews/{review_id}/comments", status_code=201)
async def add_comment(
    review_id: UUID,
    comment_data: CreateCommentRequest,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Add human review comments."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        comment = CommentModel(
            review_id=f"item::{review_id}",
            author_id=f"user::{user.id}",
            content=comment_data.content,
            comment_type="human",
            file_path=comment_data.file_path,
            line_number=comment_data.line_number,
            code_snippet=comment_data.code_snippet
        )
        await CommentModel.upsert(db, comment)
        
        return {
            "comment_id": str(comment.id),
            "review_id": str(review_id),
            "message": "Comment added successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding comment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews/{review_id}/comments")
async def get_comments(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Get all human comments."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        # In production, filter by review_id
        comments = await CommentModel.list(db, limit=200)
        review_comments = [
            c for c in comments 
            if c.review_id == f"item::{review_id}"
        ]
        
        return {
            "review_id": str(review_id),
            "comments": [
                {
                    "id": str(c.id),
                    "author_id": c.author_id,
                    "content": c.content,
                    "comment_type": c.comment_type,
                    "file_path": c.file_path,
                    "line_number": c.line_number,
                    "severity": c.severity,
                    "created_at": c.created_at.isoformat()
                }
                for c in review_comments
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting comments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reviews/{review_id}/approve")
async def approve_review(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Human marks review as approved."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        review.status = "approved"
        review.updated_at = datetime.utcnow()
        await ReviewModel.upsert(db, review)
        
        # TODO: Send signal to Temporal workflow
        
        return {"message": "Review approved", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reviews/{review_id}/request-changes")
async def request_changes(
    review_id: UUID,
    db: CouchbaseDB,
    reason: str = Body(..., embed=True),
    authorization: Optional[str] = Header(None)
):
    """Human rejects or requests changes."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        review.status = "changes_requested"
        review.updated_at = datetime.utcnow()
        await ReviewModel.upsert(db, review)
        
        # Add system comment with reason
        comment = CommentModel(
            review_id=f"item::{review_id}",
            author_id=f"user::{user.id}",
            content=f"Changes requested: {reason}",
            comment_type="system"
        )
        await CommentModel.upsert(db, comment)
        
        return {"message": "Changes requested", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting changes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 6. Workflow Control Endpoints (Placeholders)
# ============================================================================

@router.get("/workflows/{review_id}")
async def get_workflow_status(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Return Temporal workflow status."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        # TODO: Query Temporal for actual workflow status
        return {
            "review_id": str(review_id),
            "workflow_id": review.workflow_id,
            "workflow_status": review.workflow_status or "unknown",
            "status": review.status,
            "message": "Temporal integration pending"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting workflow status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflows/{review_id}/signal")
async def send_workflow_signal(
    review_id: UUID,
    db: CouchbaseDB,
    signal_name: str = Body(..., embed=True),
    signal_data: dict = Body({}, embed=True),
    authorization: Optional[str] = Header(None)
):
    """Send workflow signal (e.g., 'human approved')."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    # TODO: Implement Temporal signal sending
    return {
        "message": "Workflow signal placeholder",
        "review_id": str(review_id),
        "signal_name": signal_name,
        "note": "Temporal integration pending"
    }


@router.post("/workflows/{review_id}/cancel")
async def cancel_workflow(
    review_id: UUID,
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None)
):
    """Cancel a review workflow."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    try:
        review = await ReviewModel.get(db, id=review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        
        review.status = "cancelled"
        review.updated_at = datetime.utcnow()
        await ReviewModel.upsert(db, review)
        
        # TODO: Cancel Temporal workflow
        
        return {
            "message": "Review cancelled",
            "review_id": str(review_id),
            "note": "Temporal workflow cancellation pending"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 7. System / Admin Endpoints
# ============================================================================

@router.get("/admin/users")
async def list_users(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None),
    limit: int = Query(50, ge=1, le=100)
):
    """List users (admins only)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    if "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        users = await UserProfileModel.list(db, limit=limit)
        return {
            "users": [
                {
                    "id": str(u.id),
                    "email": u.email,
                    "name": {"first": u.name.first, "last": u.name.last},
                    "roles": u.roles,
                    "status": u.status,
                    "created_at": u.created_at.isoformat()
                }
                for u in users
            ]
        }
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/logs")
async def get_logs(
    db: CouchbaseDB,
    authorization: Optional[str] = Header(None),
    limit: int = Query(100, ge=1, le=1000)
):
    """Read logs (if stored in Couchbase) - admins only."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    session_id = authorization.replace("Bearer ", "")
    user = await get_user_from_session(db, session_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    if "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Placeholder - logs would be in system.logs collection
    return {
        "message": "System logs endpoint",
        "note": "Logs collection not yet implemented",
        "limit": limit
    }
