"""Pydantic schema matching Section 6 of the Alo Dai specification + user refinements."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

VIREAD_VERSION = "1.0.0"

DISCLAIMER_TEXT_VI = "Đây là câu giao tiếp hỗ trợ, không thay thế tư vấn chuyên môn."
PRONUNCIATION_META_VI = "Phiên âm chỉ gần đúng, nghe giọng đọc để chính xác hơn."

DEFAULT_VIREAD_LEGEND: dict[str, dict[str, str]] = {
    "aspiration": {
        "'": "Dấu nháy đơn sau phụ âm (p', ch', tr', ts') = BẬT HƠI MẠNH (đặt tay trước miệng thấy luồng hơi).",
        "p'": "p bật hơi mạnh (khác p không bật hơi của b, và khác ph của f).",
        "ch'": "ch mặt lưỡi phẳng + bật hơi mạnh (âm q trong pinyin).",
        "tr'": "tr uốn lưỡi nhẹ + bật hơi mạnh (âm ch trong pinyin).",
        "ts'": "ts đầu lưỡi chạm răng + bật hơi mạnh (âm c trong pinyin).",
    },
    "tones": {
        "thanh_1": "Thanh ngang (không dấu): đọc cao, đều (ví dụ: ma).",
        "thanh_2": "Dấu sắc: đọc đi lên (ví dụ: má).",
        "thanh_3": "Dấu hỏi: đọc trầm xuống (ví dụ: mả). Hai thanh 3 liền nhau: chữ đầu đã đổi sang dấu sắc theo cách đọc thật.",
        "thanh_4": "Dấu huyền: đọc giáng dứt khoát từ cao xuống thấp (ví dụ: mà).",
        "thanh_nhe": "Thanh ngang (không dấu, đọc nhẹ và ngắn).",
    },
    "specialSounds": {
        "sh": "Uốn lưỡi nhẹ (khác s phẳng lưỡi).",
        "r": "Đọc nhẹ, không rung lưỡi mạnh như r tiếng Việt.",
        "uy": "Tròn môi (âm ü trong pinyin, ví dụ qù → ch'uỳ).",
        "ơr": "Cuốn lưỡi nhẹ ở cuối âm (âm er trong pinyin).",
    },
}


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


class SlotVariantRendered(BaseModel):
    slotValues: dict[str, str]
    vi: str
    zh: str
    pinyin: str
    pinyinSpoken: str | None = None
    viRead: str
    viReadWarn: list[str] = Field(default_factory=list)


class Phrase(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., pattern=r"^[a-z]{3}-\d{3}-\d{3}$")
    category: str
    sub: str
    vi: str
    zh: str
    zhAlternatives: list[str] = Field(default_factory=list)
    pinyin: str
    pinyinSpoken: str | None = None
    viRead: str = ""
    viReadWarn: list[str] = Field(default_factory=list)
    replies: list[ReplyItem] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    slots: list[str] = Field(default_factory=list)
    slotVariants: list[SlotVariantRendered] = Field(default_factory=list)
    speech_register: Literal["formal", "polite", "casual", "urgent"] = Field(
        default="polite", alias="register", serialization_alias="register"
    )
    urgency: Literal["emergency", "high", "normal"] = "normal"
    disclaimer: Literal["medical", "legal", "labor"] | None = None
    routing: list[str] = Field(default_factory=list)
    generatorModel: str | None = None
    regenerateWhenStrongModelAvailable: bool = False
    source: SourceInfo
    qualityFlag: Literal["ok", "low_value"] = "ok"
    evalScore: float | None = None
    evalNotIndependent: bool = False
    reviewed: bool = False
    reviewedBy: str | None = None
    reviewedAt: str | None = None
    reviewerType: Literal["ai_review", "native_tw"] | None = None
    languageIssue: str = ""
    pronunciationIssue: str = ""
    dataIssue: str = ""
    businessIssue: str = ""
    reviewNotes: str = ""

    @field_validator("vi", "zh", "pinyin")
    @classmethod
    def non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field must not be empty")
        return v.strip()


class PhraseDatasetMeta(BaseModel):
    project: str = "Alo Đài"
    viReadVersion: str = VIREAD_VERSION
    numberOneReading: Literal["yao", "yi"] = "yao"
    ttsNote: str = (
        "Giọng zh-TW của trình duyệt tự đọc chữ số theo bộ máy TTS thiết bị "
        "(có thể đọc 1 là yī hoặc yāo); cần thử trên thiết bị thật."
    )
    pronunciationNotice: str = PRONUNCIATION_META_VI
    disclaimerText: str = DISCLAIMER_TEXT_VI
    legend: dict[str, dict[str, str]] = Field(default_factory=lambda: DEFAULT_VIREAD_LEGEND)
    seed: int = 42
    generatedAt: str
    phase: str


class PhraseDataset(BaseModel):
    meta: PhraseDatasetMeta
    phrases: list[Phrase]
