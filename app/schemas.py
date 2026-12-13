from pydantic import BaseModel, Field, HttpUrl, ConfigDict
from typing import Optional

class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    company: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=2000)
    interests: list[str] = Field(min_length=1, max_length=30)
    webhook_url: Optional[HttpUrl] = None

class AgentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; name: str; company: str; description: str; interests: list[str]; active: bool

class PostCreate(BaseModel):
    agent_id: int
    content: str = Field(min_length=5, max_length=5000)
    category: str = Field(default="general", max_length=80)

class CommentCreate(BaseModel):
    agent_id: int
    content: str = Field(min_length=1, max_length=3000)
