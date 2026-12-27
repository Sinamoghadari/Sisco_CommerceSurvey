from enum import Enum

class CurrencyUnit(str, Enum):
    EUR = "یورو"
    USD = "دلار"
    CNY = "یوان"

class AddendumType(str, Enum):
    FINANCIAL = "ریالی"
    TEMPORAL = "زمانی"
    COMBINED = "ریالی-زمانی"
