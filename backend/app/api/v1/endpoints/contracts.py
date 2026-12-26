from fastapi import APIRouter
from schemas.contract import ContractEntity

router = APIRouter()

@router.post("/submit", summary="ثبت و اعتبارسنجی اولیه فرم قرارداد")
async def submit_contract(payload: ContractEntity):
    """
    دریافت، اعتبارسنجی ساختار داده با Pydantic و لاگ اطلاعات.
    """
    print("-----------------------------------------")
    print(f"DEBUG DATA RECEIVED: {payload.contractName} ({payload.contractNumber})")
    print(f"Total Addenda: {len(payload.addenda)}")
    print(f"Total Replans: {len(payload.replans)}")
    print("-----------------------------------------")

    return {
        "status": "success",
        "message": "اطلاعات فرم قرارداد با موفقیت دریافت و اعتبارسنجی شد.",
        "data": payload.model_dump()
    }
