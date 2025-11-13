from datetime import datetime
from sqlmodel import SQLModel, Field

class Photo(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    filename: str
    caption: str
    created_at: datetime = Field(default_factory=datetime.utcnow)