"""Pydantic schemas for Conversational Policy Assistant (Asisten Kebijakan)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

IntentType = Literal[
    "new_policy_analysis",
    "continue_existing_analysis",
    "document_based_analysis",
    "program_evaluation",
    "policy_comparison",
    "root_cause_investigation",
    "intervention_planning",
    "portfolio_optimization",
    "report_generation",
    "follow_up_question",
]


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    project_id: str = Field(default="default_project", max_length=64)
    initial_context: dict[str, Any] = Field(default_factory=dict)


class ConversationUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    status: Literal["active", "archived"] | None = None


class MessageCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)
    language: Literal["id", "en"] = Field(default="id")
    use_local_llm: bool = Field(default=False)
    skip_clarification: bool = Field(default=False)


class ConversationAttachmentSchema(BaseModel):
    attachment_id: str
    conversation_id: str
    document_id: str
    filename: str
    file_type: str
    extraction_status: str
    chunk_count: int
    created_at: datetime


class ConversationMessageSchema(BaseModel):
    message_id: str
    conversation_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    intent: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationSummarySchema(BaseModel):
    conversation_id: str
    tenant_id: str
    project_id: str
    user_id: str
    title: str
    status: str
    context: dict[str, Any] = Field(default_factory=dict)
    active_run_id: str | None = None
    active_report_id: str | None = None
    workflow_status: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationDetailSchema(ConversationSummarySchema):
    messages: list[ConversationMessageSchema] = Field(default_factory=list)
    attachments: list[ConversationAttachmentSchema] = Field(default_factory=list)


class PaginatedConversationsResponse(BaseModel):
    items: list[ConversationSummarySchema]
    total: int
    page: int
    page_size: int


class SendMessageResponse(BaseModel):
    conversation: ConversationSummarySchema
    user_message: ConversationMessageSchema
    assistant_message: ConversationMessageSchema
    intent: IntentType
    clarification_needed: bool = False
    workflow_triggered: bool = False
    run_id: str | None = None
    report_id: str | None = None
