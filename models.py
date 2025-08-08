from pydantic import BaseModel, Field, constr, conint, confloat, root_validator
from typing import Literal, Optional, List

class CategoryModel(BaseModel):
    Name: constr(min_length=1) = Field(..., description="Name of the Category")
    Description: str = Field("", description="Optional description of the category")
    Status: Literal["active", "inactive"] = Field("active", description="Status of the category")

class CategoryPatchModel(BaseModel):
    Name: Optional[constr(min_length=1)] = Field(None, description="Optional name update")
    Description: Optional[str] = Field(None, description="Optional description update")
    Status: Optional[Literal["active", "inactive"]] = Field(None, description="Optional status update")

class SupplierModel(BaseModel):
    Name: constr(min_length=1) = Field(..., description="Name of the Supplier")
    Type: Literal["single supplier", "multi-corp supplier"] = Field(..., description="Type of supplier")
    Address: str = Field("", description="Supplier address")
    Mobile: str = Field("", description="Supplier contact number")
    Status: Literal["active", "inactive"] = Field("active", description="Supplier status")

class SupplierPatchModel(BaseModel):
    Name: Optional[constr(min_length=1)] = Field(None, description="Optional supplier name")
    Type: Optional[Literal["single supplier", "multi-corp supplier"]] = Field(None, description="Optional type")
    Address: Optional[str] = Field(None, description="Optional address")
    Mobile: Optional[str] = Field(None, description="Optional mobile")
    Status: Optional[Literal["active", "inactive"]] = Field(None, description="Optional status")

class SupplierPutModel(BaseModel):
    # No Name field (it's not allowed to update it)
    Type: Literal["single supplier", "multi-corp supplier"] = Field(..., description="Type of supplier")
    Address: str = Field("", description="Supplier address")
    Mobile: str = Field("", description="Supplier contact number")
    Status: Literal["active", "inactive"] = Field("active", description="Supplier status")

class ItemModel(BaseModel):
    name: constr(min_length=1) = Field(..., description="Name of the item")
    price: float = Field(..., ge=0, description="Price must be >=0")
    quantity: int = Field(..., ge=0, description="Quantity must be >= 0")
    category: constr(min_length=1) = Field(..., description="Category of the item belongs to")

class ItemPatchModel(BaseModel):
    name: Optional[constr(min_length=1)] = Field(None, description="Name of the item")
    price: Optional[float] = Field(None, ge=0, description="Price must be >=0")
    quantity: Optional[int] = Field(None, ge=0, description="Quantity must be >= 0")
    category: Optional[constr(min_length=1)] = Field(None, description="Category of the item belongs to")

class TransactionItem(BaseModel):
    ItemName: constr(min_length=1) = Field(..., description="Name of item in transaction")
    Quantity: conint(gt=0) = Field(..., description="Quantity sold or added")
    ItemPrice: confloat(gt=0) = Field(..., description="Price per item at time of transaction")

class TransactionModel(BaseModel):
    Type: Literal["Stock In", "Stock Out"]
    ItemDetails: List[TransactionItem]
    isDiscounted: bool = False
    BuyerName: Optional[str] = ""
    BuyerPaymentAmount: Optional[confloat(ge=0)] = 0
    PaymentMethod: Optional[Literal["Cash", "Card", "GCash", "Maya"]] = "Cash"
    Remarks: Optional[str] = ""
    Status: Literal["active", "inactive"] = "active"

    @root_validator
    def check_required_for_stock_out(cls, values):
        tx_type = values.get('Type')
        buyer = values.get('BuyerName')
        payment = values.get('BuyerPaymentAmount')
        method = values.get('PaymentMethod')

        if tx_type == "Stock Out":
            if not buyer or buyer.strip() == "":
                raise ValueError("BuyerName is required for Stock Out.")
            if payment is None:
                raise ValueError("BuyerPaymentAmount is required for Stock Out.")
            if method is None:
                raise ValueError("PaymentMethod is required for Stock Out.")
        return values

class TransactionPatchModel(BaseModel):
    BuyerName: Optional[constr(min_length=1)] = Field(None, description="Name of the buyer")
    PaymentMethod: Optional[Literal["Cash", "Card", "GCash", "Maya"]] = Field(None, description="Payment method")
    Remarks: Optional[str] = Field(None, description="Additional remarks")
    Status: Optional[Literal["active", "inactive"]] = Field(None, description="Transaction status")