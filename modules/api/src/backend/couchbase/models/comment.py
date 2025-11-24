"""
Model for working with 'comment' documents in Couchbase.
Stored in: content.attachments collection
"""

from typing import ClassVar, Optional
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import Field

from couchbase_client import CouchbaseModel


class CommentModel(CouchbaseModel):
    """
    Model for review comment documents in the content.attachments collection.

    Usage:
        # Create comment
        comment = CommentModel(
            id=UUID(),
            review_id="item::123...",
            author_id="user::456...",
            content="This looks good",
            comment_type="human"
        )
        await CommentModel.upsert(client, comment)

        # Get comment by ID
        comment = await CommentModel.get(client, id=comment_id)

        # List comments for a review
        comments = await CommentModel.list(client, limit=100)
    """

    # Override to use the correct collection in content scope
    collection_name: ClassVar[str] = "attachments"
    scope_name: ClassVar[str] = "content"

    # Document fields
    id: UUID = Field(default_factory=uuid4, alias="attachment_id")  # attach::uuid
    type: str = Field(default="comment")
    
    # References
    review_id: str  # Reference to review item::uuid
    author_id: str  # User who created the comment (user::uuid)
    
    # Comment details
    content: str
    comment_type: str = "human"  # human, ai, system
    
    # Code context (optional)
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    code_snippet: Optional[str] = None
    
    # Severity for AI comments
    severity: Optional[str] = None  # info, low, medium, high, critical
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    edited: bool = False
