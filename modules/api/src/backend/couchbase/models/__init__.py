"""
Couchbase models registry.

All models are automatically registered here.
"""

# Import models here
# Example:
# from .users import UserModel

# Registry of all models

from .user_profile import UserProfileModel
from .repository import RepositoryModel
from .comment import CommentModel
from .review import ReviewModel
from .session import SessionModel
MODELS = [
    # Add model classes here
    # Example: UserModel
    UserProfileModel,
    SessionModel,
    ReviewModel,
    CommentModel,
    RepositoryModel,
]
