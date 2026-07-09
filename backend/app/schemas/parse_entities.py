"""
Entities for page parsing.
"""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    RootModel,
    field_serializer,
    model_validator,
)


class AvailableCities(str, Enum):
    ARCHANGELSK = "Архангельск"
    ASTRAKHAN = "Астрахань"
    VORONEZH = "Воронеж"
    YOSHKAR_OLA = "Йошкар-Ола"
    LIPETSK = "Липецк"
    CHEBOKSARY = "Чебоксары"
    CHELYABINSK = "Челябинск"
    BRYANSK = "Брянск"
    EKATERINBURG = "Екатеринбург"
    IVANOVO = "Иваново"
    IRKUTSK = "Иркутск"
    KEMEROVO = "Кемерово"
    KRASNOYARSK = "Красноярск"
    KURGAN = "Курган"
    RYAZAN = "Рязань"
    SMOLENSK = "Смоленск"
    STARIY_OSKOL = "Старый Оскол"
    SURGUT = "Сургут"
    TAMBOV = "Тамбов"
    TOLYATTI = "Тольятти"
    ULYANOVSK = "Ульяновск"


class ProviderPage(BaseModel):
    url: HttpUrl
    base_url: HttpUrl
    provider: str
    city: AvailableCities


# Post from provider page
class ProviderPagePost(BaseModel):
    provider: str
    city: AvailableCities
    content: str
    content_hash: str
    post_date: datetime | None = None
    post_url: HttpUrl | None = None

    @field_serializer("post_date", when_used="json")
    def serialize_post_date(self, value: datetime | None) -> str | None:
        if value is None:
            return None
        return value.strftime("%d-%m-%Y")


class ProviderPageErrorCode(str, Enum):
    TARGET_SITE_UNAVAILABLE = "target_site_unavailable"
    PARSING_FAILED = "parsing_failed"


class ProviderPageError(BaseModel):
    code: ProviderPageErrorCode
    message: str


# Response for provider page parse request
class ProviderPageParseResponse(BaseModel):
    url: HttpUrl
    provider: str
    city: AvailableCities
    parse_date: datetime | None
    parse_status: Literal["success", "error"]
    posts: list[ProviderPagePost] = Field(default_factory=list)
    errors: list[ProviderPageError] = Field(default_factory=list)

    @model_validator(mode="after")
    def sync_parse_status_with_errors(self):
        self.parse_status = "error" if self.errors else "success"
        return self


class ProcessUpdatesResponse(RootModel[dict[str, ProviderPageParseResponse]]):
    """Response model for update checker API endpoint."""
