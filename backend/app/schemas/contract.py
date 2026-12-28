from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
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

    @field_validator("addendumCode")
    @classmethod
    def validate_addendum_code(cls, value: str) -> str:
        code = value.strip()
        if not code:
            raise ValueError("شماره الحاقیه الزامی است.")
        return code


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
    companyName: str = Field(..., min_length=1)
    initialDurationMonths: Optional[int] = Field(default=None, ge=0)
    initialDurationDays: Optional[int] = Field(default=None, ge=0)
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

    @field_validator("contractNumber")
    @classmethod
    def validate_contract_number(cls, value: str) -> str:
        contract_number = value.strip()
        if not contract_number:
            raise ValueError("شماره قرارداد الزامی است.")
        return contract_number

    @model_validator(mode="after")
    def validate_initial_duration(self) -> "ContractEntity":
        months = self.initialDurationMonths or 0
        days = self.initialDurationDays or 0
        if months <= 0 and days <= 0:
            raise ValueError("حداقل یکی از مقادیر ماه یا روز باید بزرگ‌تر از صفر باشد.")
        return self


class ExcelImportRowError(BaseModel):
    row: int
    column: Optional[str] = None
    message: str
    value: Optional[str] = None


class ExcelImportResponse(BaseModel):
    ok: bool = True
    imported_count: int
    contracts: List[dict]
