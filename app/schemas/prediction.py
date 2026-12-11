from pydantic import BaseModel


class DurationPrediction(BaseModel):
    predicted_minutes: int
    samples_used: int
    method: str
    note: str
