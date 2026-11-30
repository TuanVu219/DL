"""Pydantic schema matching Section 6 of the Alo Dai specification."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

DISCLAIMER_TEXT_VI = "Đây là câu giao tiếp hỗ trợ, không thay thế tư vấn chuyên môn."
PRONUNCIATION_META_VI = "Phiên âm chỉ gần đúng, nghe giọng đọc để chính xác hơn."


class ReplyItem(BaseModel):
    zh: str
    pinyin: str
    vi: str


class SourceInfo(BaseModel):
    type: Literal["llm", "tatoeba", "official", "commonvoice"]
    ref: str = ""
    author: str = ""
    license: str = ""
    derivedFrom: str | None = None


class Phrase(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., pattern=r"^[a-z]{3}-\d{3}-\d{3}$")
    category: str
    sub: str
    vi: str
    zh: str
    pinyin: str
    viRead: str = ""
    viReadWarn: list[str] = Field(default_factory=list)
    replies: list[ReplyItem] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    slots: list[str] = Field(default_factory=list)
    speech_register: Literal["formal", "polite", "casual", "urgent"] = Field(
        default="polite", alias="register", serialization_alias="register"
    )
    urgency: Literal["emergency", "high", "normal"] = "normal"
    disclaimer: Literal["medical", "legal", "labor"] | None = None
    source: SourceInfo
    qualityFlag: Literal["ok", "low_value"] = "ok"
    reviewed: bool = False
    reviewedBy: str | None = None
    reviewedAt: str | None = None
    reviewNotes: str = ""

    @field_validator("vi", "zh", "pinyin")
    @classmethod
    def non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field must not be empty")
        return v.strip()


class PhraseDatasetMeta(BaseModel):
    project: str = "Alo Đài"
    pronunciationNotice: str = PRONUNCIATION_META_VI
    disclaimerText: str = DISCLAIMER_TEXT_VI
    seed: int = 42
    generatedAt: str
    phase: str


class PhraseDataset(BaseModel):
    meta: PhraseDatasetMeta
    phrases: list[Phrase]
