"""
Unified Services Test Suite and Runner.

This file contains comprehensive tests for all services:
- AuthService
- TradeService
- TradeWatcher
- MarketDataService

Run: python Services_testing/run_service_tests.py
"""
import os
import sys
import unittest
import logging
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock

# Ensure project root is on path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(PROJECT_ROOT)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --------- AuthService Tests ---------
class TestAuthService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from services.auth_service import AuthService
        self.AuthService = AuthService
        self.svc = AuthService()

    async def test_register_client_id_exists(self):
        with patch('services.auth_service.UserRepository') as UR, \
             patch('services.auth_service.PortfolioRepository'):
            ur = UR.return_value
            ur.client_id_exists = AsyncMock(return_value=True)

            from models.user import UserRegistrationRequest
            req = UserRegistrationRequest(
                client_id='C1', name='Test', email='a@b.com', phone='1', password='x', initial_amount=1000
            )
            svc = self.AuthService()
            res = await svc.register_user(req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)
            self.assertIn('Client ID already exists', res['message'])

    async def test_register_email_exists(self):
        with patch('services.auth_service.UserRepository') as UR, \
             patch('services.auth_service.PortfolioRepository'):
            ur = UR.return_value
            ur.client_id_exists = AsyncMock(return_value=False)
            ur.get_user_by_email = AsyncMock(return_value={'_id': '1'})

            from models.user import UserRegistrationRequest
            req = UserRegistrationRequest(
                client_id='C1', name='Test', email='a@b.com', phone='1', password='x', initial_amount=1000
            )
            svc = self.AuthService()
            res = await svc.register_user(req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)
            self.assertIn('Email already registered', res['message'])

    async def test_register_success(self):
        with patch('services.auth_service.UserRepository') as UR, \
             patch('services.auth_service.PortfolioRepository') as PR, \
             patch('services.auth_service.hash_password', return_value='hashed'):
            ur = UR.return_value
            pr = PR.return_value
            ur.client_id_exists = AsyncMock(return_value=False)
            ur.get_user_by_email = AsyncMock(return_value=None)
            ur.create_user = AsyncMock(return_value='uid123')
            pr.create_portfolio = AsyncMock(return_value='pid123')

            from models.user import UserRegistrationRequest
            req = UserRegistrationRequest(
                client_id='C1', name='Test', email='a@b.com', phone='1', password='x', initial_amount=1000
            )
            svc = self.AuthService()
            res = await svc.register_user(req)
            self.assertTrue(res['success'])
            self.assertEqual(res['status_code'], 200)

    async def test_login_user_not_found(self):
        with patch('services.auth_service.UserRepository') as UR:
            ur = UR.return_value
            ur.get_user_by_email = AsyncMock(return_value=None)

            from models.user import UserLoginRequest
            req = UserLoginRequest(email='x@y.com', password='pw')
            svc = self.AuthService()
            res = await svc.login_user(req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 401)

    async def test_login_invalid_password(self):
        with patch('services.auth_service.UserRepository') as UR, \
             patch('services.auth_service.verify_password', return_value=False):
            ur = UR.return_value
            ur.get_user_by_email = AsyncMock(return_value={'_id': '1', 'client_id': 'C1', 'name': 'N', 'email': 'x@y', 'phone': '1', 'role': 'user', 'password_hash': 'h'})

            from models.user import UserLoginRequest
            req = UserLoginRequest(email='x@y', password='bad')
            svc = self.AuthService()
            res = await svc.login_user(req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 401)

    async def test_login_success(self):
        with patch('services.auth_service.UserRepository') as UR, \
             patch('services.auth_service.verify_password', return_value=True), \
             patch('services.auth_service.create_jwt_token', return_value='token123'):
            ur = UR.return_value
            ur.get_user_by_email = AsyncMock(return_value={'_id': '1', 'client_id': 'C1', 'name': 'N', 'email': 'x@y', 'phone': '1', 'role': 'user', 'password_hash': 'h'})

            from models.user import UserLoginRequest
            req = UserLoginRequest(email='x@y', password='ok')
            svc = self.AuthService()
            res = await svc.login_user(req)
            self.assertTrue(res['success'])
            self.assertEqual(res['status_code'], 200)
            self.assertEqual(res['token'], 'token123')

# --------- TradeService Tests ---------
class TestTradeService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from services.trade_service import TradeService
        self.TradeService = TradeService
        self.svc = TradeService()

    async def test_create_trade_portfolio_missing(self):
        with patch('services.trade_service.PortfolioRepository') as PR:
            pr = PR.return_value
            pr.get_portfolio_by_user_id = AsyncMock(return_value=None)

            from models.trade import TradeCreateRequest, TradeType
            req = TradeCreateRequest(symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100)
            svc = self.TradeService()
            res = await svc.create_trade('user1', req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 404)

    async def test_create_trade_insufficient_margin(self):
        with patch('services.trade_service.PortfolioRepository') as PR:
            pr = PR.return_value
            pr.get_portfolio_by_user_id = AsyncMock(return_value=MagicMock(id='p1', available_margin=50, utilized_margin=0))

            from models.trade import TradeCreateRequest, TradeType
            req = TradeCreateRequest(symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100)
            svc = self.TradeService()
            res = await svc.create_trade('user1', req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)
            self.assertIn('Insufficient margin', res['message'])

    async def test_create_trade_builder_validation_error(self):
        with patch('services.trade_service.PortfolioRepository') as PR, \
             patch('services.trade_service.TradeRepository') as TR:
            pr = PR.return_value
            pr.get_portfolio_by_user_id = AsyncMock(return_value=MagicMock(id='p1', available_margin=10000, utilized_margin=0))
            tr = TR.return_value
            tr.create_trade = AsyncMock()

            from models.trade import TradeCreateRequest, TradeType
            # Invalid stop_loss for BUY (>= entry_price)
            req = TradeCreateRequest(symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, stop_loss=120)
            svc = self.TradeService()
            res = await svc.create_trade('user1', req)
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)

    async def test_create_trade_success(self):
        with patch('services.trade_service.PortfolioRepository') as PR, \
             patch('services.trade_service.TradeRepository') as TR:
            pr = PR.return_value
            portfolio = MagicMock(id='p1', available_margin=10000, utilized_margin=0, total_pnl=0, user_id='user1')
            pr.get_portfolio_by_user_id = AsyncMock(return_value=portfolio)
            pr.update_portfolio = AsyncMock()
            tr = TR.return_value
            tr.create_trade = AsyncMock(return_value='tid1')

            from models.trade import TradeCreateRequest, TradeType
            req = TradeCreateRequest(symbol='AAPL', trade_type=TradeType.BUY, quantity=2, entry_price=100)
            svc = self.TradeService()
            res = await svc.create_trade('user1', req)
            self.assertTrue(res['success'])
            self.assertEqual(res['status_code'], 201)
            pr.update_portfolio.assert_awaited()

    async def test_exit_trade_not_found(self):
        with patch('services.trade_service.TradeRepository') as TR:
            tr = TR.return_value
            tr.get_trade_by_id = AsyncMock(return_value=None)
            svc = self.TradeService()
            res = await svc.exit_trade('tid')
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 404)

    async def test_exit_trade_already_closed(self):
        from models.trade import TradeStatus, TradeInDB, TradeType
        trade = TradeInDB(id='tid', portfolio_id='p1', symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, margin_used=100, status=TradeStatus.CLOSED)
        with patch('services.trade_service.TradeRepository') as TR:
            tr = TR.return_value
            tr.get_trade_by_id = AsyncMock(return_value=trade)
            svc = self.TradeService()
            res = await svc.exit_trade('tid')
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)

    async def test_exit_trade_no_price_available(self):
        from models.trade import TradeStatus, TradeInDB, TradeType
        trade = TradeInDB(id='tid', portfolio_id='p1', symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, margin_used=100, status=TradeStatus.ACTIVE)
        with patch('services.trade_service.TradeRepository') as TR, \
             patch('services.trade_service.redis_client') as RC:
            tr = TR.return_value
            tr.get_trade_by_id = AsyncMock(return_value=trade)
            RC.get_price.return_value = None
            svc = self.TradeService()
            res = await svc.exit_trade('tid')
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 400)

    async def test_exit_trade_redis_error(self):
        from models.trade import TradeStatus, TradeInDB, TradeType
        trade = TradeInDB(id='tid', portfolio_id='p1', symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, margin_used=100, status=TradeStatus.ACTIVE)
        with patch('services.trade_service.TradeRepository') as TR, \
             patch('services.trade_service.redis_client') as RC:
            tr = TR.return_value
            tr.get_trade_by_id = AsyncMock(return_value=trade)
            RC.get_price.side_effect = Exception('redis down')
            svc = self.TradeService()
            res = await svc.exit_trade('tid')
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 500)

    async def test_exit_trade_success_with_manual_price(self):
        from models.trade import TradeStatus, TradeInDB, TradeType
        trade = TradeInDB(id='tid', portfolio_id='p1', symbol='AAPL', trade_type=TradeType.BUY, quantity=2, entry_price=100, margin_used=200, status=TradeStatus.ACTIVE)
        with patch('services.trade_service.TradeRepository') as TR, \
             patch('services.trade_service.PortfolioRepository') as PR:
            tr = TR.return_value
            tr.get_trade_by_id = AsyncMock(return_value=trade)
            tr.close_trade = AsyncMock(return_value=True)
            pr = PR.return_value
            pr.get_portfolio_by_user_id = AsyncMock(return_value=MagicMock(user_id='user1', available_margin=1000, utilized_margin=200, total_pnl=0))
            pr.update_portfolio = AsyncMock()
            svc = self.TradeService()
            res = await svc.exit_trade('tid', market_price=110, user_id='user1')
            self.assertTrue(res['success'])
            self.assertEqual(res['status_code'], 200)
            tr.close_trade.assert_awaited()
            pr.update_portfolio.assert_awaited()

    async def test_exit_all_trades_none(self):
        with patch('services.trade_service.TradeRepository') as TR:
            tr = TR.return_value
            tr.get_trades_by_user = AsyncMock(return_value=[])
            svc = self.TradeService()
            res = await svc.exit_all_trades('user1')
            self.assertTrue(res['success'])
            self.assertEqual(res['trades_exited'], 0)

    async def test_get_performance_portfolio_missing(self):
        with patch('services.trade_service.PortfolioRepository') as PR:
            pr = PR.return_value
            pr.get_portfolio_by_user_id = AsyncMock(return_value=None)
            svc = self.TradeService()
            res = await svc.get_performance('user1')
            self.assertFalse(res['success'])
            self.assertEqual(res['status_code'], 404)

    async def test_get_performance_success(self):
        with patch('services.trade_service.PortfolioRepository') as PR, \
             patch('services.trade_service.TradeRepository') as TR:
            pr = PR.return_value
            portfolio = MagicMock(id='p1', available_margin=800, utilized_margin=200, total_pnl=50)
            pr.get_portfolio_by_user_id = AsyncMock(return_value=portfolio)
            tr = TR.return_value
            tr.get_trade_statistics = AsyncMock(return_value={'active_trades': 2})
            svc = self.TradeService()
            res = await svc.get_performance('user1')
            self.assertTrue(res['success'])
            perf = res['performance']
            self.assertEqual(perf.active_trades_count, 2)

# --------- TradeWatcher Tests ---------
class TestTradeWatcher(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from services.trade_watcher import TradeWatcher
        self.TradeWatcher = TradeWatcher
        self.watcher = TradeWatcher()

    async def test_should_exit_trade_conditions(self):
        from models.trade import TradeInDB, TradeType
        t_buy = TradeInDB(id='1', portfolio_id='p', symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, margin_used=100, stop_loss=95, target_price=110)
        self.assertIsNotNone(self.watcher._should_exit_trade(t_buy, 94))
        self.assertIsNotNone(self.watcher._should_exit_trade(t_buy, 111))
        t_sell = TradeInDB(id='2', portfolio_id='p', symbol='AAPL', trade_type=TradeType.SELL, quantity=1, entry_price=100, margin_used=100, stop_loss=105, target_price=90)
        self.assertIsNotNone(self.watcher._should_exit_trade(t_sell, 106))
        self.assertIsNotNone(self.watcher._should_exit_trade(t_sell, 89))
        self.assertIsNone(self.watcher._should_exit_trade(t_buy, 102))

    async def test_check_symbol_trades_exits(self):
        from models.trade import TradeInDB, TradeType
        trades = [
            TradeInDB(id='1', portfolio_id='p', symbol='AAPL', trade_type=TradeType.BUY, quantity=1, entry_price=100, margin_used=100, stop_loss=95, target_price=110)
        ]
        # Mock RedisClient in watcher with async get_price
        with patch('services.trade_watcher.RedisClient') as RC, \
             patch('services.trade_watcher.TradeService') as TS:
            rc = RC.return_value
            rc.get_price = AsyncMock(return_value={'c': 111.0})
            ts = TS.return_value
            ts.exit_trade = AsyncMock(return_value={'success': True, 'trade': MagicMock(pnl=11), 'status_code': 200})
            watcher = self.TradeWatcher()
            watcher.redis_client = rc
            watcher.trade_service = ts
            await watcher._check_symbol_trades('AAPL', trades)
            ts.exit_trade.assert_awaited()

    async def test_get_status(self):
        with patch('services.trade_watcher.TradeRepository') as TR:
            tr = TR.return_value
            tr.get_trades_for_price_monitoring = AsyncMock(return_value=[1,2,3])
            res = await self.watcher.get_status()
            self.assertIn('enabled', res)
            self.assertIn('running', res)
            self.assertEqual(res['monitored_trades_count'], 3)

# --------- MarketDataService minimal Tests (unit-level) ---------
class TestMarketDataService(unittest.TestCase):
    def setUp(self):
        from services.market_service import MarketDataService
        self.service = MarketDataService()

    def test_subscribe_when_not_connected(self):
        self.service.is_connected = False
        self.assertFalse(self.service.subscribe_symbol('AAPL'))

    @patch('services.market_service.redis_client')
    def test_get_all_prices(self, mock_redis):
        mock_redis.get_all_prices.return_value = {'AAPL': {'price': 1.0, 'timestamp': 1}}
        self.assertIn('AAPL', self.service.get_all_prices())

# --------- Runner ---------

def run_all_service_tests() -> bool:
    logger.info('🚀 Running Services Test Suite')
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestAuthService))
    suite.addTests(loader.loadTestsFromTestCase(TestTradeService))
    suite.addTests(loader.loadTestsFromTestCase(TestTradeWatcher))
    suite.addTests(loader.loadTestsFromTestCase(TestMarketDataService))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    logger.info('📊 Summary: ran=%s failures=%s errors=%s', result.testsRun, len(result.failures), len(result.errors))
    return result.wasSuccessful()

if __name__ == '__main__':
    ok = run_all_service_tests()
    sys.exit(0 if ok else 1)
