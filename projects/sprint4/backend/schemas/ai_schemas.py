from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


class ProjectUpdateDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    title: str = Field(min_length=1, max_length=100)
    polished_update: str = Field(min_length=1, max_length=1000)
    key_points: list[
        Annotated[str, StringConstraints(min_length=1, max_length=200)]
    ] = Field(min_length=1, max_length=5)

    @field_validator("title", "polished_update", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("key_points", mode="before")
    @classmethod
    def trim_key_points(cls, value):
        if isinstance(value, list):
            return [point.strip() if isinstance(point, str) else point for point in value]
        return value