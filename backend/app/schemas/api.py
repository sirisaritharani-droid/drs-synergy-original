from pydantic import BaseModel, Field

class PredictRequest(BaseModel):
    drug_a: str = Field(..., min_length=1, description="drug key from /api/datasets/drugs")
    drug_b: str = Field(..., min_length=1)
    cell_line: str = Field(..., min_length=1, description="cell-line key from /api/datasets/cell-lines")
    config: str = Field("multimodal", description="feature configuration (structure, ds, drs, ds_drs, multimodal)")
    model: str = Field("xgb", description="model name (see /api/models)")
    explain: bool = True

class ExplainRequest(BaseModel):
    drug_a: str | None = None; drug_b: str | None = None; cell_line: str | None = None
    config: str | None = None; model: str | None = None
    prediction_id: int | None = None
    top: int = Field(15, ge=3, le=50)
