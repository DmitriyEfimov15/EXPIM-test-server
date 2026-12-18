from datetime import date
from pydantic import BaseModel, Field, ConfigDict


class Receipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: date
    product: int = Field(gt=0, le=10**9)
    qty: int = Field(gt=0, le=100000)
    price: int = Field(ge=0, le=10**9)


class Sale(Receipt):
    market: int = Field(gt=0, le=10**9)
    commission: int = Field(ge=0, le=10**9)
    logistics: int = Field(ge=0, le=10**9)
    ads: int = Field(ge=0, le=10**9)
