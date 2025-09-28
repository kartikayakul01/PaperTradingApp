"""
Trade model definitions per spec, using Decimal for monetary values.
"""
from typing import Optional
from datetime import datetime
from enum import Enum
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId


class TradeType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class TradeStatus(str, Enum):
    # Canonical value expected by tests
    ACTIVE = "ACTIVE"
    # Alias accepted in codepaths, stored as ACTIVE
    OPEN = "ACTIVE"
    CLOSED = "CLOSED"


class TradeInDB(BaseModel):
    """Trade document model for MongoDB"""
    id: Optional[str] = Field(default=None, alias="_id")
    portfolio_id: str = Field(..., description="Reference to portfolio document (ObjectId as str)")
    user_id: Optional[str] = Field(default=None, description="Owner user ObjectId as str")
    symbol: str = Field(..., description="Stock symbol")
    trade_type: TradeType = Field(..., description="Type of trade (BUY/SELL)")
    quantity: int = Field(..., gt=0, description="Number of shares")
    entry_price: Decimal = Field(..., description="Entry price")
    margin_used: Decimal = Field(..., ge=Decimal("0"), description="Margin used for this trade")
    stop_loss: Optional[Decimal] = Field(default=None, description="Stop loss price")
    target_price: Optional[Decimal] = Field(default=None, description="Target price")
    status: TradeStatus = Field(default=TradeStatus.OPEN, description="Trade status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Trade creation timestamp")
    closed_at: Optional[datetime] = Field(default=None, description="Trade closure timestamp")
    exit_price: Optional[Decimal] = Field(default=None, description="Exit price")
    realized_pnl: Optional[Decimal] = Field(default=None, description="Realized PnL on close")
    # Backward-compatible field used by tests
    pnl: Decimal = Field(default=Decimal("0"), description="Compatibility PnL field")

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Symbol cannot be empty")
        return v.upper().strip()

    @field_validator("stop_loss")
    @classmethod
    def validate_stop_loss(cls, v, info):
        if v is not None and "entry_price" in info.data:
            entry_price = info.data["entry_price"]
            trade_type = info.data.get("trade_type")
            if trade_type == TradeType.BUY and v >= entry_price:
                raise ValueError("Stop loss for BUY must be less than entry price")
            if trade_type == TradeType.SELL and v <= entry_price:
                raise ValueError("Stop loss for SELL must be greater than entry price")
        return v

    @field_validator("target_price")
    @classmethod
    def validate_target_price(cls, v, info):
        if v is not None and "entry_price" in info.data:
            entry_price = info.data["entry_price"]
            trade_type = info.data.get("trade_type")
            if trade_type == TradeType.BUY and v <= entry_price:
                raise ValueError("Target for BUY must be greater than entry price")
            if trade_type == TradeType.SELL and v >= entry_price:
                raise ValueError("Target for SELL must be less than entry price")
        return v

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat(),
            # For API responses in tests, numbers are expected, not strings
            Decimal: lambda v: float(v),
        }


class TradeCreateRequest(BaseModel):
    symbol: str
    trade_type: TradeType
    quantity: int = Field(..., gt=0)
    entry_price: Decimal = Field(..., gt=Decimal("0"))
    margin_used: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    stop_loss: Optional[Decimal] = None
    target_price: Optional[Decimal] = None
    portfolio_id: Optional[str] = None

    @field_validator("symbol")
    @classmethod
    def vc_symbol(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Symbol cannot be empty")
        return v.upper().strip()


class TradeExitRequest(BaseModel):
    exit_price: Optional[Decimal] = Field(default=None, description="Manual exit price")


class TradeResponse(BaseModel):
    id: str
    portfolio_id: str
    user_id: Optional[str] = None
    symbol: str
    trade_type: TradeType
    quantity: int
    entry_price: Decimal
    margin_used: Decimal
    stop_loss: Optional[Decimal]
    target_price: Optional[Decimal]
    status: TradeStatus
    created_at: datetime
    closed_at: Optional[datetime]
    exit_price: Optional[Decimal]
    realized_pnl: Optional[Decimal]
    # Backward-compatible field used by tests
    pnl: Optional[Decimal] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v),
        }


class TradePerformanceResponse(BaseModel):
    # Shape expected by tests (endpoint and service tests)
    total_pnl: float
    margin_utilization_percent: float
    available_margin: float
    utilized_margin: float
    active_trades_count: int
    total_trades_count: int
    winning_trades: int
    losing_trades: int
