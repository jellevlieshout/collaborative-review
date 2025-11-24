"""
Model for working with 'review' documents in Couchbase.
Stored in: content.items collection
"""

from typing import ClassVar, Optional, Any
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import Field

from couchbase_client import CouchbaseModel


class ReviewModel(CouchbaseModel):
    """
    Model for code review documents in the content.items collection.

    Usage:
        # Create review
        review = ReviewModel(
            id=UUID(),
            repo_id=repo_id,
            pr_number=123,
            commit_sha="abc123...",
            status="pending",
            owner_id=user_id
        )
        await ReviewModel.upsert(client, review)

        # Get review by ID
        review = await ReviewModel.get(client, id=review_id)

        # Update review status
        review.status = "completed"
        await ReviewModel.upsert(client, review)
    """

    # Override to use the correct collection in content scope
    collection_name: ClassVar[str] = "items"
    scope_name: ClassVar[str] = "content"

    # Document fields
    id: UUID = Field(default_factory=uuid4, alias="item_id")  # item::uuid
    type: str = Field(default="review")
    
    # Repository information
    repo_id: str  # Reference to repository document
    pr_number: Optional[int] = None
    commit_sha: Optional[str] = None
    branch: Optional[str] = None
    
    # Review details
    title: str = ""
    description: str = ""
    status: str = "pending"  # pending, in_progress, completed, failed, cancelled
    
    # Reviewers
    owner_id: str  # User who requested the review
    ai_reviewers: list[str] = Field(default_factory=list)  # List of AI models used
    human_reviewers: list[str] = Field(default_factory=list)  # List of user IDs
    
    # Results
    ai_results_id: Optional[str] = None  # Reference to AI results in attachments
    overall_risk: Optional[str] = None  # low, medium, high, critical
    
    # Temporal workflow
    workflow_id: Optional[str] = None
    workflow_status: Optional[str] = None
    
    # Metadata
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
