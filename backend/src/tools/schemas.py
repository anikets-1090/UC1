from pydantic import BaseModel, Field, PositiveInt

from ..config import DEFAULT_LIMIT, EXPIRY_WARNING_DAYS, MAX_LIMIT


class PageInput(BaseModel):
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT,
                       description="Maximum rows to return.")
    offset: int = Field(default=0, ge=0, description="Rows to skip, for paging.")


class MedicineNameInput(BaseModel):
    medicine_name: str = Field(description="Medicine name, e.g. 'Paracetamol'.")


class CategoryInput(PageInput):
    category: str = Field(description="Medicine category, e.g. 'Antibiotic'.")


class BatchInput(BaseModel):
    batch_id: str = Field(description="Batch identifier, e.g. 'AZI-2505'.")


class SupplierInput(PageInput):
    supplier: str = Field(description="Supplier name, e.g. 'MediSource Pharma'.")


class LowStockInput(PageInput):
    threshold: PositiveInt = Field(
        default=100,
        description="Medicines with sellable stock below this quantity are reported.",
    )


class ExpiringInput(PageInput):
    days: PositiveInt = Field(
        default=EXPIRY_WARNING_DAYS,
        description="Report batches that are expired or expire within this many days.",
    )


class ReorderInput(PageInput):
    threshold: PositiveInt = Field(
        default=100, description="Reorder medicines with sellable stock below this quantity."
    )
    target_stock: PositiveInt = Field(
        default=200, description="Sellable stock level to restock up to."
    )


class BillInput(BaseModel):
    medicine_names: list[str] = Field(description="Medicine names to bill.")
    quantities: list[PositiveInt] = Field(
        description="Quantity for each medicine, in the same order as medicine_names."
    )


class ValuationInput(BaseModel):
    limit: int = Field(default=10, ge=1, le=MAX_LIMIT,
                       description="How many medicines with the largest expired loss to list.")
