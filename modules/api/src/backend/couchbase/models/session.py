"""
Model for working with 'session' documents in Couchbase.
Stored in: users.sessions collection with TTL
"""

from typing import ClassVar
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import Field

from couchbase_client import CouchbaseModel


class SessionModel(CouchbaseModel):
    """
    Model for session documents in the users.sessions collection.
    Sessions have TTL configured at the collection level.

    Usage:
        # Create session
        session = SessionModel(
            id=UUID(),
            user_id=user_id,
            ip="192.168.1.1",
            user_agent="Mozilla/5.0..."
        )
        await SessionModel.upsert(client, session)

        # Get session by ID
        session = await SessionModel.get(client, id=session_id)

        # Delete session (logout)
        await SessionModel.delete(client, id=session_id)
    """

    # Override to use the correct collection in users scope
    collection_name: ClassVar[str] = "sessions"
    scope_name: ClassVar[str] = "users"

    # Document fields
    id: UUID = Field(default_factory=uuid4, alias="session_id")  # session::uuid
    type: str = Field(default="session")
    user_id: str  # Reference to user::uuid
    ip: str
    user_agent: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime  # Set based on session duration
