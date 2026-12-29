from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Estimate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    grams: int = Field(ge=1, le=20000)
    minutes: int = Field(ge=1, le=60000)
    kg_cents: int = Field(ge=1, le=1000000)
    hour_cents: int = Field(ge=0, le=100000)
    markup: int = Field(ge=0, le=500)

    def quote(self) -> dict[str, int]:
        # Round each component half up before applying the markup.
        material = (self.grams * self.kg_cents + 500) // 1000
        machine = (self.minutes * self.hour_cents + 30) // 60
        cost = material + machine
        price = (cost * (100 + self.markup) + 50) // 100
        return dict(material=material, machine=machine, cost=cost, price=price)


class Job(Estimate):
    name: str = Field(min_length=2, max_length=60)
    filament: Literal["PLA", "PETG", "ABS", "TPU"]
    model: int = Field(ge=0, le=3)


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["start", "finish", "cancel"]
