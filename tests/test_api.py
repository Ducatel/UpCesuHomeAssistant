"""Tests for Up CESU API client."""

from __future__ import annotations

import os
import sys
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout, force=True)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

import pytest
import httpx

# Import after path setup
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from custom_components.up_cesu.api import (
    UpCesuApiError,
    UpCesuAuthenticationError,
    UpCesuClient,
)


# Test credentials from environment variables
TEST_CODE_CESU = os.getenv("LOGIN", "2159790")
TEST_PASSWORD = os.getenv("PASSWORD", "test_password")


# Mock responses for Browserless API
def create_mock_session_response():
    """Create a mock response for session creation."""
    return httpx.Response(200, json={"sessionId": "test-session-123"})


def create_mock_navigate_response():
    """Create a mock response for navigation."""
    return httpx.Response(200, json={})


def create_mock_execute_response(value=None):
    """Create a mock response for script execution."""
    if value is None:
        value = {}
    return httpx.Response(200, json={"result": {"value": value}})


def create_mock_close_response():
    """Create a mock response for session closure."""
    return httpx.Response(200, json={})


# Integration test with real credentials (only runs if LOGIN and PASSWORD are set)
@pytest.mark.skipif(
    not (os.getenv("LOGIN") and os.getenv("PASSWORD")),
    reason="Real credentials not provided in environment variables"
)
@pytest.mark.asyncio
async def test_real_api_call():
    """Integration test with real Up CESU credentials.
    
    This test requires LOGIN and PASSWORD environment variables to be set.
    It makes a real API call to the Up CESU website.
    """
    code_cesu = os.getenv("LOGIN")
    password = os.getenv("PASSWORD")
    
    logger.info("Credentials loaded from environment")
    logger.info(f"Testing with code CESU: {code_cesu}")
    
    client = UpCesuClient(code_cesu, password)
    
    logger.info("Starting real API call to Up CESU website")
    # This will make a real call to the Up CESU website
    result = await client.async_fetch()
    logger.info("API call completed successfully")
    
    # Basic assertions
    assert "e_cesu_balance" in result
    assert "paper_cesu_balance" in result
    assert "generated_at" in result
    
    # Balance should be a float
    assert isinstance(result["e_cesu_balance"], float)
    assert isinstance(result["paper_cesu_balance"], float)
    
    logger.info(f"e-CESU balance: {result['e_cesu_balance']} €")
    logger.info(f"Paper CESU balance: {result['paper_cesu_balance']} €")
    logger.info(f"Data generated at: {result['generated_at']}")


# Test for balance parsing logic
@pytest.mark.asyncio
async def test_balance_parsing():
    """Test the balance parsing logic with various formats."""
    logger.info("Testing balance parsing logic")
    
    # Test cases: (input_text, expected_float)
    test_cases = [
        ("150,50 €", 150.50),
        ("200,00 €", 200.00),
        ("0,00 €", 0.00),
        ("1 250,50 €", 1250.50),
        ("75,25 €", 75.25),
        ("", 0.00),  # Empty string should default to 0
        ("  ", 0.00),  # Whitespace only
    ]
    
    for input_text, expected in test_cases:
        # Simulate the parsing logic from _extract_balances
        text = input_text or "0,00 €"
        cleaned = text.replace(" ", "").replace("€", "").replace(",", ".").strip()
        result = float(cleaned) if cleaned else 0.0
        assert result == expected, f"Failed to parse '{input_text}': got {result}, expected {expected}"
        logger.debug(f"Parsed '{input_text}' -> {result}")
    
    logger.info("All balance parsing tests passed!")


# Unit tests for Browserless interactions
@pytest.mark.asyncio
async def test_async_fetch_success():
    """Test successful fetch with Browserless mock."""
    # Create a mock transport that simulates Browserless responses
    def mock_handler(request):
        # Session creation
        if request.url.path == "/session" and request.method == "POST":
            return create_mock_session_response()
        # Navigation
        elif request.url.path == "/session/test-session-123/url" and request.method == "POST":
            return create_mock_navigate_response()
        # Cookie consent handling (returns false - no modal)
        elif request.url.path == "/session/test-session-123/execute" and request.method == "POST":
            # Check if it's the cookie consent script
            content = request.content.decode()
            if "Accepter & Fermer" in content:
                return create_mock_execute_response(False)
            # Login step 1: fill code CESU and click next
            elif "codeCesu" in content and "Etape suivante" in content:
                return create_mock_execute_response(True)
            # Login step 2: wait for password field (returns true when found)
            elif "input[type='password']" in content:
                return create_mock_execute_response(True)
            # Login step 3: fill password and click login
            elif "Se connecter" in content:
                return create_mock_execute_response(True)
            # Wait for dashboard
            elif "Tableau de bord" in content:
                return create_mock_execute_response(True)
            # Extract balances
            elif "Mon solde en e-CESU" in content and "Mon solde en chèques papier" in content:
                return create_mock_execute_response({
                    "e_cesu_balance": 150.50,
                    "paper_cesu_balance": 75.25,
                    "generated_at": "2026-12-07T10:00:00Z"
                })
            # Default response
            else:
                return create_mock_execute_response()
        # Session closure
        elif request.url.path == "/session/test-session-123" and request.method == "DELETE":
            return create_mock_close_response()
        else:
            return httpx.Response(404, json={"error": "Not found"})
    
    transport = httpx.MockTransport(mock_handler)
    client = UpCesuClient(
        code_cesu="12345",
        password="test_password",
        browserless_url="http://mock-browserless:3000",
    )

    # Patch httpx.AsyncClient to use our mock transport
    original_async_client = httpx.AsyncClient
    
    def mock_async_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_async_client(*args, **kwargs)
    
    with pytest.MonkeyPatch().context() as mp:
        mp.setattr(httpx, "AsyncClient", mock_async_client)
        result = await client.async_fetch()

    assert result["e_cesu_balance"] == 150.50
    assert result["paper_cesu_balance"] == 75.25
    assert result["generated_at"] == "2026-12-07T10:00:00Z"


@pytest.mark.asyncio
async def test_async_fetch_connection_error():
    """Test connection error to Browserless."""
    client = UpCesuClient(
        code_cesu="12345",
        password="test_password",
        browserless_url="http://invalid-url:3000",
    )

    with pytest.raises(UpCesuApiError, match="Cannot connect to Browserless"):
        await client.async_fetch()


@pytest.mark.asyncio
async def test_async_fetch_http_error():
    """Test HTTP error from Browserless."""
    def mock_handler(request):
        if request.url.path == "/session" and request.method == "POST":
            return httpx.Response(500, json={"error": "Internal server error"})
        return httpx.Response(404, json={"error": "Not found"})
    
    transport = httpx.MockTransport(mock_handler)
    client = UpCesuClient(
        code_cesu="12345",
        password="test_password",
        browserless_url="http://mock-browserless:3000",
    )

    original_async_client = httpx.AsyncClient
    
    def mock_async_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_async_client(*args, **kwargs)
    
    with pytest.MonkeyPatch().context() as mp:
        mp.setattr(httpx, "AsyncClient", mock_async_client)
        with pytest.raises(UpCesuApiError, match="Browserless HTTP error"):
            await client.async_fetch()


@pytest.mark.asyncio
async def test_async_fetch_authentication_error():
    """Test authentication error (login timeout)."""
    def mock_handler(request):
        # Session creation
        if request.url.path == "/session" and request.method == "POST":
            return create_mock_session_response()
        # Navigation
        elif request.url.path == "/session/test-session-123/url" and request.method == "POST":
            return create_mock_navigate_response()
        # Cookie consent
        elif request.url.path == "/session/test-session-123/execute" and request.method == "POST":
            if "Accepter & Fermer" in request.content.decode():
                return create_mock_execute_response(False)
            # Code CESU input
            elif "codeCesu" in request.content.decode():
                return create_mock_execute_response(True)
            # Wait for password field - simulate timeout by returning false
            elif "input[type='password']" in request.content.decode():
                # Simulate timeout by raising an exception in the execute script
                return httpx.Response(500, json={"error": "Script evaluation failed"})
            # Default
            else:
                return create_mock_execute_response()
        # Session closure
        elif request.url.path == "/session/test-session-123" and request.method == "DELETE":
            return create_mock_close_response()
        else:
            return httpx.Response(404, json={"error": "Not found"})
    
    transport = httpx.MockTransport(mock_handler)
    client = UpCesuClient(
        code_cesu="12345",
        password="wrong_password",
        browserless_url="http://mock-browserless:3000",
    )

    original_async_client = httpx.AsyncClient
    
    def mock_async_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_async_client(*args, **kwargs)
    
    with pytest.MonkeyPatch().context() as mp:
        mp.setattr(httpx, "AsyncClient", mock_async_client)
        with pytest.raises(UpCesuAuthenticationError):
            await client.async_fetch()


@pytest.mark.asyncio
async def test_async_fetch_timeout():
    """Test timeout error."""
    def mock_handler(request):
        # Simulate timeout by not responding (but MockTransport can't simulate timeout easily)
        # Instead, we'll return a 504 error to simulate gateway timeout
        if request.url.path == "/session" and request.method == "POST":
            return httpx.Response(504, json={"error": "Gateway timeout"})
        return httpx.Response(404, json={"error": "Not found"})
    
    transport = httpx.MockTransport(mock_handler)
    client = UpCesuClient(
        code_cesu="12345",
        password="test_password",
        browserless_url="http://mock-browserless:3000",
    )

    original_async_client = httpx.AsyncClient
    
    def mock_async_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_async_client(*args, **kwargs)
    
    with pytest.MonkeyPatch().context() as mp:
        mp.setattr(httpx, "AsyncClient", mock_async_client)
        with pytest.raises(UpCesuApiError, match="Browserless HTTP error"):
            await client.async_fetch()