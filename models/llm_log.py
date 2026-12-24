from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field


class LLMUsageLog(SQLModel, table=True):
    __tablename__ = "llm_usage_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    provider: str              
    model: str                  
    latency_ms: float
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    estimated_cost_usd: Optional[float] = None
    success: bool = True
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))