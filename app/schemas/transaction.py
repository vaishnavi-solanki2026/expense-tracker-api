from pydantic import BaseModel, Field, ConfigDict, StrictStr
from datetime import datetime
from typing import  Optional



# For Creating New Transaction
class TransactionCreate(BaseModel):
    title: StrictStr = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    category: str = Field(..., min_length=1)
    type: str = Field(..., pattern="^(income|expense)$")

    model_config = ConfigDict(
        strict=True,           
        extra='forbid'         # reject extra feilds 
    )


# For Updating Transaction (PUT)
class TransactionUpdate(TransactionCreate):
    pass


# For Response
class TransactionResponse(BaseModel):
    id: int
    title: str
    amount: float
    category: str
    type: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "title": "health",
                "amount": 8000,
                "category": "operation",
                "type": "expense",
                "created_at": "2026-05-25T14:41:06.758518"
            }
        }
    )
class TransactionUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    amount: Optional[float] = None
    type: Optional[str] = None



