"""
Trade repository for database operations aligned with new Trade schema.
"""
from typing import List, Optional, Union
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime

from core.database import get_database
from models.trade import TradeInDB, TradeStatus


class TradeRepository:
    def __init__(self):
        self.database: AsyncIOMotorDatabase = None
        self.collection = None

    def _get_collection(self):
        if self.collection is None:
            self.database = get_database()
            self.collection = self.database.trades
            # Ensure indexes for watcher efficiency
            try:
                self.collection.create_index([("status", 1), ("portfolio_id", 1)])
                self.collection.create_index([("status", 1), ("symbol", 1)])
            except Exception:
                # Motor create_index is awaitable when using AsyncIOMotorCollection; here we fire-and-forget
                pass
        return self.collection

    async def create_trade(self, trade_data: dict) -> ObjectId:
        collection = self._get_collection()
        result = await collection.insert_one(trade_data)
        return result.inserted_id

    async def get_trade_by_id(self, trade_id: Union[str, ObjectId]) -> Optional[TradeInDB]:
        collection = self._get_collection()
        try:
            _id = ObjectId(trade_id) if not isinstance(trade_id, ObjectId) else trade_id
        except Exception:
            return None
        trade_doc = await collection.find_one({"_id": _id})
        return TradeInDB(**trade_doc) if trade_doc else None

    async def get_open_trades_by_portfolio(self, portfolio_id: ObjectId) -> List[TradeInDB]:
        collection = self._get_collection()
        cursor = collection.find({
            "portfolio_id": portfolio_id,
            "status": TradeStatus.OPEN,
        })
        trades: List[TradeInDB] = []
        async for trade_doc in cursor:
            trades.append(TradeInDB(**trade_doc))
        return trades

    async def get_open_trades_by_user(self, user_id: ObjectId) -> List[TradeInDB]:
        collection = self._get_collection()
        # Get user portfolios
        portfolio_cursor = self.database.portfolios.find({"user_id": user_id}, {"_id": 1})
        portfolio_ids = [p["_id"] async for p in portfolio_cursor]
        if not portfolio_ids:
            return []
        cursor = collection.find({
            "portfolio_id": {"$in": portfolio_ids},
            "status": TradeStatus.OPEN,
        })
        trades: List[TradeInDB] = []
        async for trade_doc in cursor:
            trades.append(TradeInDB(**trade_doc))
        return trades

    async def update_trade_close(self, trade_id: Union[str, ObjectId], exit_price, pnl, closed_at: datetime) -> bool:
        collection = self._get_collection()
        try:
            _id = ObjectId(trade_id) if not isinstance(trade_id, ObjectId) else trade_id
        except Exception:
            return False
        result = await collection.update_one(
            {"_id": _id, "status": TradeStatus.OPEN},
            {
                "$set": {
                    "status": TradeStatus.CLOSED,
                    "exit_price": exit_price,
                    "realized_pnl": pnl,
                    "pnl": pnl,
                    "closed_at": closed_at,
                }
            },
        )
        return result.modified_count > 0

    async def close_trade(self, trade_id: Union[str, ObjectId], exit_price, pnl) -> bool:
        """Backward-compatible wrapper used by tests."""
        return await self.update_trade_close(trade_id, exit_price, pnl, datetime.utcnow())

    async def list_user_trades(self, user_id: ObjectId) -> List[TradeInDB]:
        collection = self._get_collection()
        portfolio_cursor = self.database.portfolios.find({"user_id": user_id}, {"_id": 1})
        portfolio_ids = [p["_id"] async for p in portfolio_cursor]
        if not portfolio_ids:
            return []
        cursor = collection.find({"portfolio_id": {"$in": portfolio_ids}}).sort("created_at", -1)
        trades: List[TradeInDB] = []
        async for trade_doc in cursor:
            trades.append(TradeInDB(**trade_doc))
        return trades

    async def get_trades_by_user(self, user_id: ObjectId, status: Optional[TradeStatus] = None) -> List[TradeInDB]:
        collection = self._get_collection()
        portfolio_cursor = self.database.portfolios.find({"user_id": user_id}, {"_id": 1})
        portfolio_ids = [p["_id"] async for p in portfolio_cursor]
        if not portfolio_ids:
            return []
        query = {"portfolio_id": {"$in": portfolio_ids}}
        if status is not None:
            query["status"] = status
        cursor = collection.find(query).sort("created_at", -1)
        trades: List[TradeInDB] = []
        async for trade_doc in cursor:
            trades.append(TradeInDB(**trade_doc))
        return trades

    async def get_trade_statistics(self, portfolio_id: ObjectId) -> dict:
        collection = self._get_collection()
        pipeline = [
            {"$match": {"portfolio_id": portfolio_id}},
            {
                "$group": {
                    "_id": None,
                    "total_trades": {"$sum": 1},
                    "active_trades": {"$sum": {"$cond": [{"$eq": ["$status", TradeStatus.OPEN]}, 1, 0]}},
                    "closed_trades": {"$sum": {"$cond": [{"$eq": ["$status", TradeStatus.CLOSED]}, 1, 0]}},
                    "total_pnl": {"$sum": {"$ifNull": ["$realized_pnl", 0]}},
                    "winning_trades": {"$sum": {"$cond": [{"$gt": ["$realized_pnl", 0]}, 1, 0]}},
                    "losing_trades": {"$sum": {"$cond": [{"$lt": ["$realized_pnl", 0]}, 1, 0]}},
                    "total_margin_used": {"$sum": {"$cond": [{"$eq": ["$status", TradeStatus.OPEN]}, "$margin_used", 0]}},
                }
            },
        ]
        result = await collection.aggregate(pipeline).to_list(1)
        if result:
            stats = result[0]
            stats.pop("_id", None)
            return stats
        return {
            "total_trades": 0,
            "active_trades": 0,
            "closed_trades": 0,
            "total_pnl": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "total_margin_used": 0,
        }

    async def get_trades_for_price_monitoring(self) -> List[TradeInDB]:
        collection = self._get_collection()
        cursor = collection.find(
            {
                "status": TradeStatus.OPEN,
                "$or": [
                    {"stop_loss": {"$ne": None}},
                    {"target_price": {"$ne": None}},
                ],
            }
        )
        trades: List[TradeInDB] = []
        async for trade_doc in cursor:
            trades.append(TradeInDB(**trade_doc))
        return trades

    async def close_multiple_trades(self, trade_updates: List[dict]) -> int:
        collection = self._get_collection()
        operations = []
        for update in trade_updates:
            operations.append(
                {
                    "updateOne": {
                        "filter": {"_id": update["trade_id"], "status": TradeStatus.OPEN},
                        "update": {
                            "$set": {
                                "status": TradeStatus.CLOSED,
                                "exit_price": update["exit_price"],
                                "realized_pnl": update["pnl"],
                                "pnl": update["pnl"],
                                "closed_at": datetime.utcnow(),
                            }
                        },
                    }
                }
            )
        if not operations:
            return 0
        result = await collection.bulk_write(operations)
        return result.modified_count
