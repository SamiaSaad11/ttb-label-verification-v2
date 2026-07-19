from typing import Literal, Optional

from pydantic import BaseModel, Field

BeverageType = Literal["distilled_spirits", "wine", "beer"]
VerdictStatus = Literal["match", "review", "mismatch"]
OverallStatus = Literal["pass", "needs_review", "fail"]


class ApplicationData(BaseModel):
    """Fields as submitted on the COLA application form."""

    beverage_type: BeverageType
    brand_name: str
    class_type: str
    alcohol_content: str = Field(..., description='e.g. "45% Alc./Vol." or "13.5% ABV"')
    net_contents: str = Field(..., description='e.g. "750 mL" or "12 FL OZ"')
    country_of_origin: Optional[str] = Field(None, description='e.g. "Product of Scotland" (imports only)')
    producer_name_address: Optional[str] = Field(None, description="Producer/bottler name and address as submitted")


class ExtractedLabelData(BaseModel):
    """Fields read off the label image by the vision model."""

    brand_name: Optional[str] = None
    class_type: Optional[str] = None
    alcohol_content: Optional[str] = None
    net_contents: Optional[str] = None
    government_warning_text: Optional[str] = None
    warning_heading_bold_guess: Optional[bool] = None
    country_of_origin: Optional[str] = None
    producer_name_address: Optional[str] = None


class FieldVerdict(BaseModel):
    field: str
    label: str
    submitted_value: Optional[str] = None
    extracted_value: Optional[str] = None
    status: VerdictStatus
    detail: str


class VerifyResponse(BaseModel):
    overall_status: OverallStatus
    fields: list[FieldVerdict]
    processing_time_ms: int
    extraction: ExtractedLabelData


class BatchItemResult(BaseModel):
    filename: str
    error: Optional[str] = None
    result: Optional[VerifyResponse] = None


class BatchVerifyResponse(BaseModel):
    items: list[BatchItemResult]
    total_processing_time_ms: int
