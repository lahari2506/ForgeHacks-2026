from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..config import MAX_MESSAGE_CHARS, MAX_URL_CHARS

Channel = Literal["email", "linkedin", "whatsapp", "jd", "url"]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AnalyzeRequest(_Request):
    message: str = Field("", max_length=MAX_MESSAGE_CHARS)
    url: str | None = Field(None, max_length=MAX_URL_CHARS)
    input_channel: Channel = "email"
    recruiter_name: str | None = Field(None, max_length=200)
    claimed_company: str | None = Field(None, max_length=200)
    official_domain: str | None = Field(None, max_length=253)

    @model_validator(mode="after")
    def _need_content(self):
        if not self.message and not self.url:
            raise ValueError("Provide a message or a URL.")
        return self


class MessageRequest(_Request):
    message: str = Field(..., min_length=1, max_length=MAX_MESSAGE_CHARS)


class UrlRequest(_Request):
    url: str = Field(..., min_length=1, max_length=MAX_URL_CHARS)
    claimed_company: str | None = Field(None, max_length=200)
    official_domain: str | None = Field(None, max_length=253)
