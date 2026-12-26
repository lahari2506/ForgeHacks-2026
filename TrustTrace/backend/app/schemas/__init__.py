import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..config import MAX_MESSAGE_CHARS, MAX_URL_CHARS

Channel = Literal["email", "linkedin", "whatsapp", "jd", "url"]


CHANNEL_FIELDS = {
    "email": ("sender_email", "subject"),
    "linkedin": ("profile_url", "profile_info", "job_post"),
    "whatsapp": ("phone_number",),
}


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AnalyzeRequest(_Request):
    message: str = Field("", max_length=MAX_MESSAGE_CHARS)
    url: str | None = Field(None, max_length=MAX_URL_CHARS)
    input_channel: Channel = "email"
    recruiter_name: str | None = Field(None, max_length=200)
    claimed_company: str | None = Field(None, max_length=200)
    official_domain: str | None = Field(None, max_length=253)
    # Channel-specific, all optional
    sender_email: str | None = Field(None, max_length=254)                  # email
    subject: str | None = Field(None, max_length=300)                       # email
    profile_url: str | None = Field(None, max_length=MAX_URL_CHARS)         # linkedin
    profile_info: str = Field("", max_length=MAX_MESSAGE_CHARS)             # linkedin
    job_post: str = Field("", max_length=MAX_MESSAGE_CHARS)                 # linkedin
    phone_number: str | None = Field(None, max_length=25)                   # whatsapp

    @model_validator(mode="after")
    def _check(self):
        for channel, names in CHANNEL_FIELDS.items():
            if self.input_channel != channel and any(getattr(self, n) for n in names):
                raise ValueError(f"{', '.join(names)} only apply to the {channel} channel.")
        if self.sender_email and not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", self.sender_email):
            raise ValueError("sender_email is not a valid email address.")
        if self.subject and ("\n" in self.subject or "\r" in self.subject):
            raise ValueError("subject must be a single line.")
        if self.phone_number and not (re.fullmatch(r"\+?[\d ().-]+", self.phone_number)
                                      and 7 <= sum(c.isdigit() for c in self.phone_number) <= 15):
            raise ValueError("phone_number must contain 7 to 15 digits.")
        if len(self.message) + len(self.job_post) + len(self.profile_info) > MAX_MESSAGE_CHARS:
            raise ValueError(f"Submitted text exceeds {MAX_MESSAGE_CHARS} characters in total.")
        if not (self.message or self.url or self.job_post or self.profile_info):
            raise ValueError("Provide a message or a URL.")
        return self


class MessageRequest(_Request):
    message: str = Field(..., min_length=1, max_length=MAX_MESSAGE_CHARS)


class UrlRequest(_Request):
    url: str = Field(..., min_length=1, max_length=MAX_URL_CHARS)
    claimed_company: str | None = Field(None, max_length=200)
    official_domain: str | None = Field(None, max_length=253)
