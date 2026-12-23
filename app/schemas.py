from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Literal
from src.data_pipeline import REFERENCE_YEAR

class PropertyInput(BaseModel):
    model_config = ConfigDict(extra="forbid",allow_inf_nan=False)
    neighborhood: str = Field(min_length=1,max_length=40)
    area_sqft: float = Field(ge=100,le=4000)
    rooms: int = Field(ge=1,le=30)
    bedrooms: int = Field(ge=0,le=15)
    bathrooms: float = Field(ge=0,le=10)
    property_type: Literal["1Fam","2fmCon","Duplex","Twnhs","TwnhsE"]
    year_built: int = Field(ge=1870,le=2010)
    valuation_year: int = Field(default=REFERENCE_YEAR, ge=2006, le=REFERENCE_YEAR)
    garage_cars: int = Field(ge=0,le=6)
    central_air: Literal["Y","N"]
    fireplaces: int = Field(ge=0,le=5)
    overall_quality: int = Field(ge=1,le=10)
    @model_validator(mode="after")
    def check_rooms(self):
        if self.bedrooms > self.rooms:
            raise ValueError("Bedrooms cannot exceed total rooms")
        if self.year_built > self.valuation_year:
            raise ValueError("Year built cannot be after the valuation year")
        return self

class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid",allow_inf_nan=False)
    prediction_id: str
    actual_usd: float = Field(gt=0,le=100000000)
