from fastapi import APIRouter
from schemas.common import CurrencyUnit, AddendumType

router = APIRouter()

@router.get("/constants", summary="دریافت مقادیر ثابت سیستم برای فرم‌ها")
async def get_system_constants():
    """
    این اندپوینت مقادیر ثابتی که فرانت به آن‌ها نیاز دارد را به صورت داینامیک بازمی‌گرداند
    تا دیگر نیازی به هاردکد کردن در فرانت‌اند نباشد.
    """
    return {
        "currencies": [c.value for c in CurrencyUnit],
        "addendum_types": [a.value for a in AddendumType],
    }
