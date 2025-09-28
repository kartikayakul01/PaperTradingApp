"""
Tests for portfolio endpoints including new create and admin endpoints.
"""
import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from bson import ObjectId

from main import app
from models.portfolio import PortfolioInDB
from utils.security import create_jwt_token

# Test client
client = TestClient(app)

# Test data
TEST_USER_DATA = {
    "client_id": "test_user_123",
    "email": "test@example.com",
    "role": "user"
}

TEST_ADMIN_DATA = {
    "client_id": "admin_123",
    "email": "admin@example.com",
    "role": "admin"
}

TEST_PORTFOLIO = PortfolioInDB(
    id="507f1f77bcf86cd799439011",
    user_id="test_user_123",
    available_margin=10000.0,
    utilized_margin=1500.0,
    total_pnl=250.0
)

def get_test_token(user_data=None):
    """Generate test JWT token."""
    if user_data is None:
        user_data = TEST_USER_DATA
    return create_jwt_token(user_data)

def get_auth_headers(user_data=None):
    """Get authorization headers for test requests."""
    token = get_test_token(user_data)
    return {"Authorization": f"Bearer {token}"}

class TestPortfolioEndpoints:
    """Test class for portfolio endpoints."""

    @pytest.mark.asyncio
    async def test_create_portfolio_success(self):
        """Test successful portfolio creation."""
        portfolio_data = {
            "user_id": "new_user_123",
            "initial_amount": 15000.0
        }

        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get, \
             patch('repositories.portfolio_repository.PortfolioRepository.create_portfolio') as mock_create:
            
            mock_get.return_value = None  # No existing portfolio
            mock_create.return_value = ObjectId("507f1f77bcf86cd799439013")

            response = client.post(
                "/portfolio/create",
                json=portfolio_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 201
            data = response.json()
            assert data["status"] == "success"
            assert data["message"] == "Portfolio created successfully"
            assert data["user_id"] == "new_user_123"
            assert data["initial_amount"] == 15000.0

    @pytest.mark.asyncio
    async def test_create_portfolio_already_exists(self):
        """Test portfolio creation when portfolio already exists."""
        portfolio_data = {
            "user_id": "existing_user_123",
            "initial_amount": 15000.0
        }

        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = TEST_PORTFOLIO  # Existing portfolio

            response = client.post(
                "/portfolio/create",
                json=portfolio_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 400
            assert "Portfolio already exists" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_portfolio_unauthorized(self):
        """Test portfolio creation without authentication."""
        portfolio_data = {
            "user_id": "new_user_123",
            "initial_amount": 15000.0
        }

        response = client.post("/portfolio/create", json=portfolio_data)
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_portfolio_by_user_id_admin_success(self):
        """Test admin accessing portfolio by user ID."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = TEST_PORTFOLIO

            response = client.get(
                f"/portfolio/{TEST_PORTFOLIO.user_id}",
                headers=get_auth_headers(TEST_ADMIN_DATA)
            )

            assert response.status_code == 200
            data = response.json()
            assert data["user_id"] == TEST_PORTFOLIO.user_id
            assert data["available_margin"] == TEST_PORTFOLIO.available_margin
            assert data["utilized_margin"] == TEST_PORTFOLIO.utilized_margin
            assert data["total_pnl"] == TEST_PORTFOLIO.total_pnl

    @pytest.mark.asyncio
    async def test_get_portfolio_by_user_id_not_found(self):
        """Test admin accessing non-existent portfolio."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = None

            response = client.get(
                "/portfolio/nonexistent_user",
                headers=get_auth_headers(TEST_ADMIN_DATA)
            )

            assert response.status_code == 404
            assert "Portfolio not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_portfolio_by_user_id_non_admin_forbidden(self):
        """Test non-admin user trying to access admin endpoint."""
        response = client.get(
            f"/portfolio/{TEST_PORTFOLIO.user_id}",
            headers=get_auth_headers(TEST_USER_DATA)  # Regular user, not admin
        )

        assert response.status_code == 403
        assert "Insufficient permissions" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_portfolio_by_user_id_unauthorized(self):
        """Test accessing admin endpoint without authentication."""
        response = client.get(f"/portfolio/{TEST_PORTFOLIO.user_id}")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_user_portfolio_success(self):
        """Test user getting their own portfolio."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = TEST_PORTFOLIO

            response = client.get(
                "/portfolio/",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["user_id"] == TEST_PORTFOLIO.user_id
            assert data["available_margin"] == TEST_PORTFOLIO.available_margin

    @pytest.mark.asyncio
    async def test_get_user_portfolio_not_found(self):
        """Test user with no portfolio."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = None

            response = client.get(
                "/portfolio/",
                headers=get_auth_headers()
            )

            assert response.status_code == 404
            assert "Portfolio not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_margin_success(self):
        """Test successful margin update."""
        margin_data = {
            "available_margin": 12000.0,
            "utilized_margin": 3000.0
        }

        with patch('repositories.portfolio_repository.PortfolioRepository.update_portfolio') as mock_update:
            mock_update.return_value = True

            response = client.put(
                "/portfolio/margin",
                json=margin_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert "available_margin" in data["updated_fields"]
            assert "utilized_margin" in data["updated_fields"]

    @pytest.mark.asyncio
    async def test_update_margin_validation_error(self):
        """Test margin update with invalid data."""
        margin_data = {}  # Empty data

        response = client.put(
            "/portfolio/margin",
            json=margin_data,
            headers=get_auth_headers()
        )

        assert response.status_code == 400
        assert "At least one margin field" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_margin_portfolio_not_found(self):
        """Test margin update when portfolio doesn't exist."""
        margin_data = {"available_margin": 12000.0}

        with patch('repositories.portfolio_repository.PortfolioRepository.update_portfolio') as mock_update:
            mock_update.return_value = False

            response = client.put(
                "/portfolio/margin",
                json=margin_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 404
            assert "Portfolio not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_pnl_success(self):
        """Test successful PnL update."""
        pnl_data = {"total_pnl": 500.0}

        with patch('repositories.portfolio_repository.PortfolioRepository.update_portfolio') as mock_update:
            mock_update.return_value = True

            response = client.put(
                "/portfolio/pnl",
                json=pnl_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["new_pnl"] == 500.0

    @pytest.mark.asyncio
    async def test_update_pnl_validation_error(self):
        """Test PnL update with missing required field."""
        pnl_data = {}  # Missing total_pnl

        response = client.put(
            "/portfolio/pnl",
            json=pnl_data,
            headers=get_auth_headers()
        )

        assert response.status_code == 400
        assert "total_pnl field is required" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_portfolio_summary_success(self):
        """Test successful portfolio summary retrieval."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = TEST_PORTFOLIO

            response = client.get(
                "/portfolio/summary",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            
            summary = data["portfolio_summary"]
            assert summary["available_margin"] == 10000.0
            assert summary["utilized_margin"] == 1500.0
            assert summary["total_margin"] == 11500.0
            assert summary["margin_utilization_percent"] == 13.04  # 1500/11500 * 100
            assert summary["total_pnl"] == 250.0
            assert summary["net_worth"] == 10250.0  # available_margin + total_pnl

    @pytest.mark.asyncio
    async def test_get_portfolio_summary_not_found(self):
        """Test portfolio summary when portfolio doesn't exist."""
        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = None

            response = client.get(
                "/portfolio/summary",
                headers=get_auth_headers()
            )

            assert response.status_code == 404
            assert "Portfolio not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_portfolio_endpoints_require_authentication(self):
        """Test that all portfolio endpoints require authentication."""
        endpoints = [
            ("GET", "/portfolio/"),
            ("PUT", "/portfolio/margin"),
            ("PUT", "/portfolio/pnl"),
            ("GET", "/portfolio/summary"),
            ("POST", "/portfolio/create"),
            ("GET", "/portfolio/test_user_123")
        ]

        for method, endpoint in endpoints:
            if method == "GET":
                response = client.get(endpoint)
            elif method == "PUT":
                response = client.put(endpoint, json={})
            elif method == "POST":
                response = client.post(endpoint, json={})
            
            assert response.status_code == 401, f"Endpoint {method} {endpoint} should require authentication"

    @pytest.mark.asyncio
    async def test_create_portfolio_validation(self):
        """Test portfolio creation request validation."""
        # Test missing user_id
        invalid_data = {"initial_amount": 15000.0}
        response = client.post(
            "/portfolio/create",
            json=invalid_data,
            headers=get_auth_headers()
        )
        assert response.status_code == 422

        # Test missing initial_amount
        invalid_data = {"user_id": "test_user"}
        response = client.post(
            "/portfolio/create",
            json=invalid_data,
            headers=get_auth_headers()
        )
        assert response.status_code == 422

        # Test negative initial_amount
        invalid_data = {"user_id": "test_user", "initial_amount": -1000.0}
        response = client.post(
            "/portfolio/create",
            json=invalid_data,
            headers=get_auth_headers()
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_admin_role_inheritance(self):
        """Test that admin role can access admin-only endpoints."""
        admin_user_data = {
            "client_id": "admin_123",
            "email": "admin@example.com",
            "role": "admin"
        }

        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = TEST_PORTFOLIO

            response = client.get(
                f"/portfolio/{TEST_PORTFOLIO.user_id}",
                headers=get_auth_headers(admin_user_data)
            )

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_portfolio_margin_calculations(self):
        """Test portfolio margin utilization calculations."""
        # Test with zero total margin
        zero_margin_portfolio = PortfolioInDB(
            id="507f1f77bcf86cd799439011",
            user_id="test_user_123",
            available_margin=0.0,
            utilized_margin=0.0,
            total_pnl=0.0
        )

        with patch('repositories.portfolio_repository.PortfolioRepository.get_portfolio_by_user_id') as mock_get:
            mock_get.return_value = zero_margin_portfolio

            response = client.get(
                "/portfolio/summary",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            summary = response.json()["portfolio_summary"]
            assert summary["margin_utilization_percent"] == 0.0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
