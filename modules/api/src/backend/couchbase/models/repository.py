"""
Model for working with 'repository' documents in Couchbase.
Stored in: content.metadata collection
"""

from typing import ClassVar, Optional
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import Field

from couchbase_client import CouchbaseModel


class RepositoryModel(CouchbaseModel):
    """
    Model for connected repository documents in the content.metadata collection.

    Usage:
        # Create repository connection
        repo = RepositoryModel(
            id=UUID(),
            owner_id="user::123...",
            provider="github",
            full_name="owner/repo",
            install_id="12345"
        )
        await RepositoryModel.upsert(client, repo)

        # Get repository by ID
        repo = await RepositoryModel.get(client, id=repo_id)

        # List user's repositories
        repos = await RepositoryModel.list(client, limit=50)
    """

    # Override to use the correct collection in content scope
    collection_name: ClassVar[str] = "metadata"
    scope_name: ClassVar[str] = "content"

    # Document fields
    id: UUID = Field(default_factory=uuid4)
    type: str = Field(default="repository")
    
    # Repository owner
    owner_id: str  # Reference to user::uuid
    
    # Git provider details
    provider: str = "github"  # github, gitlab, bitbucket
    provider_repo_id: Optional[str] = None  # External repository ID
    full_name: str  # e.g., "owner/repo"
    
    # Authentication
    oauth_token: Optional[str] = None  # Encrypted OAuth token
    install_id: Optional[str] = None  # GitHub App installation ID
    
    # Repository info
    url: Optional[str] = None
    default_branch: str = "main"
    is_private: bool = True
    
    # Webhook configuration
    webhook_id: Optional[str] = None
    webhook_secret: Optional[str] = None
    webhook_enabled: bool = False
    
    # Settings
    auto_review_enabled: bool = True
    review_on_pr_open: bool = True
    review_on_push: bool = False
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_sync: Optional[datetime] = None
