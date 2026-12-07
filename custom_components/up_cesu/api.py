"""Browserless client for the Up CESU website.

This module provides the UpCesuClient class to interact with the Up CESU website
using a remote Browserless container (ghcr.io/browserless/chromium).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from .const import (
    BASE_URL,
    CONF_CODE_CESU,
    CONF_PASSWORD,
    BROWSERLESS_URL,
    BROWSERLESS_TIMEOUT,
    DEBUG_MODE,
)

_LOGGER = logging.getLogger(__name__)

class UpCesuApiError(Exception):
    """Base exception for Up CESU API errors."""

class UpCesuAuthenticationError(UpCesuApiError):
    """Exception raised when Up CESU credentials are rejected."""

class UpCesuClient:
    def __init__(
        self,
        code_cesu: str,
        password: str,
        browserless_url: str = BROWSERLESS_URL,
    ) -> None:
        self._code_cesu = code_cesu
        self._password = password
        self._browserless_url = browserless_url.rstrip("/")
        self._debug = DEBUG_MODE

    async def async_fetch(self) -> dict[str, Any]:
        """Fetch balance data using Browserless CDP API."""
        if self._debug:
            _LOGGER.debug("Starting async_fetch for code CESU: %s", self._code_cesu)
            _LOGGER.debug("Browserless URL: %s", self._browserless_url)

        session_id = None
        try:
            # 1. Create a new Browserless session
            session_id = await self._create_session()
            if self._debug:
                _LOGGER.debug("Browserless session created: %s", session_id)

            # 2. Navigate to Up CESU
            await self._navigate(session_id, BASE_URL)

            # 3. Handle cookie consent
            await self._handle_cookie_consent(session_id)

            # 4. Login
            await self._login(session_id)

            # 5. Extract balances
            balances = await self._extract_balances(session_id)

            if self._debug:
                _LOGGER.debug("Balances extracted: %s", balances)

            return balances

        except httpx.HTTPStatusError as err:
            _LOGGER.error("Browserless HTTP error (status=%s): %s", err.response.status_code, err)
            raise UpCesuApiError(f"Browserless HTTP error: {err}") from err
        except httpx.ConnectError as err:
            _LOGGER.error("Browserless connection error: %s", err)
            raise UpCesuApiError(f"Cannot connect to Browserless: {err}") from err
        except UpCesuAuthenticationError:
            # Re-raise authentication errors to allow proper handling by caller
            raise
        except Exception as err:
            _LOGGER.error("Unexpected error during async_fetch: %s", err)
            raise UpCesuApiError(f"Error fetching Up CESU data: {err}") from err
        finally:
            # 6. Close session if it was created
            if session_id:
                await self._close_session(session_id)
                if self._debug:
                    _LOGGER.debug("Browserless session closed: %s", session_id)

    async def _create_session(self) -> str:
        """Create a new Browserless session."""
        async with httpx.AsyncClient(timeout=BROWSERLESS_TIMEOUT / 1000) as client:
            response = await client.post(f"{self._browserless_url}/session")
            response.raise_for_status()
            return response.json()["sessionId"]

    async def _close_session(self, session_id: str) -> None:
        """Close a Browserless session."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.delete(f"{self._browserless_url}/session/{session_id}")

    async def _navigate(self, session_id: str, url: str) -> None:
        """Navigate to a URL in the session."""
        async with httpx.AsyncClient(timeout=BROWSERLESS_TIMEOUT / 1000) as client:
            response = await client.post(
                f"{self._browserless_url}/session/{session_id}/url",
                json={"url": url},
            )
            response.raise_for_status()

    async def _execute_script(self, session_id: str, script: str) -> Any:
        """Execute JavaScript in the session and return the result."""
        async with httpx.AsyncClient(timeout=BROWSERLESS_TIMEOUT / 1000) as client:
            response = await client.post(
                f"{self._browserless_url}/session/{session_id}/execute",
                json={"script": script},
            )
            response.raise_for_status()
            return response.json().get("result", {}).get("value")

    async def _handle_cookie_consent(self, session_id: str) -> None:
        """Handle cookie consent modal if present."""
        script = """
        (() => {
            const modal = document.querySelector('button:has-text("Accepter & Fermer")');
            if (modal) {
                modal.click();
                return true;
            }
            return false;
        })();
        """
        try:
            result = await self._execute_script(session_id, script)
            if self._debug and result:
                _LOGGER.debug("Cookie consent modal accepted")
        except Exception as err:
            if self._debug:
                _LOGGER.debug("No cookie consent modal found: %s", err)

    async def _login(self, session_id: str) -> None:
        """Authenticate with Up CESU website."""
        # Step 1: Enter code CESU
        script_step1 = f"""
        (() => {{
            const input = document.querySelector('input[name="codeCesu"], input[type="text"]');
            if (input) {{
                input.value = '{self._code_cesu}';
                const button = document.querySelector('button:has-text("Etape suivante")');
                if (button) {{
                    button.click();
                    return true;
                }}
            }}
            return false;
        }})();
        """
        await self._execute_script(session_id, script_step1)

        # Wait for password field
        await self._wait_for_selector(session_id, "input[type='password']", timeout=10000)

        # Step 2: Enter password
        script_step2 = f"""
        (() => {{
            const input = document.querySelector('input[type="password"]');
            if (input) {{
                input.value = '{self._password}';
                const button = document.querySelector('button:has-text("Se connecter")');
                if (button) {{
                    button.click();
                    return true;
                }}
            }}
            return false;
        }})();
        """
        await self._execute_script(session_id, script_step2)

        # Wait for dashboard
        await self._wait_for_selector(session_id, "text=Tableau de bord", timeout=10000)

    async def _wait_for_selector(self, session_id: str, selector: str, timeout: int = 10000) -> None:
        """Wait for a selector to appear in the page."""
        script = f"""
        (() => {{
            return new Promise((resolve, reject) => {{
                const start = Date.now();
                const check = () => {{
                    const el = document.querySelector('{selector}');
                    if (el || (Date.now() - start > {timeout})) {{
                        if (el) resolve(true);
                        else reject(new Error('Timeout waiting for selector: {selector}'));
                    }} else {{
                        setTimeout(check, 100);
                    }}
                }};
                check();
            }});
        }})();
        """
        try:
            await self._execute_script(session_id, script)
        except Exception as err:
            if self._debug:
                _LOGGER.debug("Wait for selector failed: %s", err)
            raise UpCesuAuthenticationError("Login failed: timeout waiting for element") from err

    async def _extract_balances(self, session_id: str) -> dict[str, Any]:
        """Extract e-CESU and paper CESU balances from the dashboard."""
        script = """
        (() => {
            const extractBalance = (labelText) => {
                const label = Array.from(document.querySelectorAll('*')).find(el =>
                    el.textContent?.includes(labelText)
                );
                if (!label) return '0,00 €';

                const parent = label.closest('div, section, p, span') || label.parentElement;
                const strong = parent?.querySelector('strong');
                return strong?.textContent || '0,00 €';
            };

            const eCesuText = extractBalance('Mon solde en e-CESU');
            const paperCesuText = extractBalance('Mon solde en chèques papier');

            const parseBalance = (text) => {
                return parseFloat(
                    text.replace(/[\\s€]/g, '').replace(',', '.')
                );
            };

            return {
                e_cesu_balance: parseBalance(eCesuText),
                paper_cesu_balance: parseBalance(paperCesuText),
                generated_at: new Date().toISOString()
            };
        })();
        """
        try:
            result = await self._execute_script(session_id, script)
            if not result:
                raise UpCesuApiError("Failed to extract balances: no result")

            return {
                "e_cesu_balance": result.get("e_cesu_balance", 0.0),
                "paper_cesu_balance": result.get("paper_cesu_balance", 0.0),
                "generated_at": result.get("generated_at", datetime.now(timezone.utc).isoformat()),
            }
        except Exception as err:
            _LOGGER.error("Failed to extract balances: %s", err)
            raise UpCesuApiError(f"Error extracting balances: {err}") from err