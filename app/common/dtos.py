"""Base DTOs and mixins for reducing duplication across modules."""
from pydantic import BaseModel, Field, ConfigDict
from app.common.types import PyObjectId


class MongoDTO(BaseModel):
    """Base DTO with MongoDB-specific configuration for all DTOs."""
    model_config = ConfigDict(
        populate_by_name=True,
        json_encoders={PyObjectId: str}
    )


class WithId(MongoDTO):
    """Mixin for DTOs that include an ID field with MongoDB ObjectId."""
    id: PyObjectId = Field(..., alias="_id", description="Unique identifier")
