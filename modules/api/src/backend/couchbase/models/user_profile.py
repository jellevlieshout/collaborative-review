"""
Model for working with 'user_profile' documents in Couchbase.
Stored in: users.profiles collection
"""

from typing import ClassVar, Optional
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import EmailStr, Field

from couchbase_client import CouchbaseModel
from pydantic import BaseModel


class UserName(BaseModel):
    """User's name information."""
    first: str
    last: str


class UserPreferences(BaseModel):
    """User preferences."""
    language: str = "en"
    notifications: bool = True


class UserProfileModel(CouchbaseModel):
    """
    Model for user profile documents in the users.profiles collection.

    Usage:
        # Get document by ID
        doc = await UserProfileModel.get(client, id=user_id)

        # List documents with pagination
        docs = await UserProfileModel.list(client, limit=10, offset=0)

        # Create or update document
        new_user = UserProfileModel(
            id=UUID(),
            email="user@example.com",
            hashed_password="$2b$12$...",
            name=UserName(first="John", last="Doe"),
            roles=["user"],
            status="active"
        )
        await UserProfileModel.upsert(client, new_user)

        # Delete document
        await UserProfileModel.delete(client, id=user_id)
    """

    # Override to use the correct collection in users scope
    collection_name: ClassVar[str] = "profiles"
    scope_name: ClassVar[str] = "users"

    # Document fields
    id: UUID = Field(default_factory=uuid4, alias="user_id")  # user::uuid
    type: str = Field(default="user_profile")
    email: EmailStr
    hashed_password: str
    name: UserName
    roles: list[str] = Field(default_factory=lambda: ["user"])
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "active"  # active, inactive, suspended
    preferences: UserPreferences = Field(default_factory=UserPreferences)
