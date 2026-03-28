from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(default="", max_length=24000)

    @model_validator(mode="after")
    def assistant_must_have_text(self):
        if self.role == "assistant" and not self.content.strip():
            raise ValueError("Assistant messages must include non-empty content.")
        return self


class ChatAttachment(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    mime_type: str = Field(..., min_length=3, max_length=128)
    data_base64: str = Field(..., min_length=1, description="Base64-encoded file bytes (no data: URL prefix)")


class CyberAIChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1, max_length=40)
    attachments: list[ChatAttachment] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def last_must_be_user_with_text_or_files(self):
        last = self.messages[-1]
        if last.role != "user":
            raise ValueError("The last message must be from the user.")
        for m in self.messages[:-1]:
            if m.role == "user" and not m.content.strip():
                raise ValueError("Earlier user messages must include text.")
        if not last.content.strip() and not self.attachments:
            raise ValueError("Provide message text or at least one attachment.")
        return self


class CyberAIChatResponse(BaseModel):
    reply: str


class CyberAIStatusResponse(BaseModel):
    configured: bool
