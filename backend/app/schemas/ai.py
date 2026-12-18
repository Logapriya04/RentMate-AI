from typing import Optional
from pydantic import BaseModel, Field


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    agreement_id: Optional[int] = None


class AIChatResponse(BaseModel):
    reply: str
    role: str


class AIAnalyzeRequest(BaseModel):
    agreement_id: int