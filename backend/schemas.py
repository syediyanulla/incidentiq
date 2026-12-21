import time
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False, strict=True
    )


class Reading(Input):
    temperature: float | None = Field(None, ge=-273.15, le=2000)
    battery: float | None = Field(None, ge=0, le=100)
    site: str = Field("Unassigned", max_length=60)
    detail: str | None = Field(None, max_length=300)


class Incoming(Input):
    id: str = Field(min_length=1, max_length=100)
    device: str = Field(pattern=r"^[A-Za-z0-9_-]{1,48}$")
    at: float = Field(gt=0)
    kind: str = Field(min_length=1, max_length=48)
    payload: Reading

    @model_validator(mode="after")
    def validate_data(self):
        if self.at > time.time() + 5:
            raise ValueError("Future timestamp")
        if (
            self.kind == "reading"
            and self.payload.temperature is None
            and self.payload.battery is None
        ):
            raise ValueError("Missing measurement")
        return self


class Condition(Input):
    name: str = Field(min_length=1, max_length=64)
    kind: Literal["temperature", "battery", "offline", "type"]
    op: Literal[">", "<"] = ">"
    value: float = 0
    target: str = Field("", max_length=48)

    @model_validator(mode="after")
    def check(self):
        if self.kind == "offline" and not 3 <= self.value <= 86400:
            raise ValueError("Use 3–86400 seconds")
        if self.kind == "type" and not self.target:
            raise ValueError("Enter an event type")
        return self
