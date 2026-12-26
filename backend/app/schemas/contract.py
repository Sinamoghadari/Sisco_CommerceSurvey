from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from schemas.common import CurrencyUnit, AddendumType


class AddendumDetails(BaseModel):
    newAmountIRR: Optional[float] = None
    newAmountForeign: Optional[float] = None
    currencyUnit: Optional[CurrencyUnit] = None
    newContractDate: Optional[str] = None  # YYYY/MM/DD


class NestedAddendum(BaseModel):
    addendumNumber: int = Field(..., ge=1, le=15)
    addendumCode: str
    addendumType: AddendumType
    details: AddendumDetails


class ReplanDetails(BaseModel):
    hasReplan: Literal["بله"]
    relatedToAddendum: Literal["بله", "خیر"]


class NestedReplan(BaseModel):
    isRelatedToAddendum: bool
    relatedAddendumNumber: Optional[int] = None
    replanDate: Optional[str] = None  # YYYY/MM/DD
    details: ReplanDetails


class ContractEntity(BaseModel):
    contractNumber: str = Field(..., min_length=1)
    contractName: str = Field(..., min_length=1)
    initialAmountIRR: Optional[float] = None
    foreignCurrency: Optional[float] = None
    currencyUnit: Optional[CurrencyUnit] = None
    startDate: Optional[str] = None        # YYYY/MM/DD
    endDate: Optional[str] = None          # YYYY/MM/DD
    siteHandoverDate: Optional[str] = None # YYYY/MM/DD
    addenda: List[NestedAddendum] = Field(default_factory=list)
    replans: List[NestedReplan] = Field(default_factory=list)
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
