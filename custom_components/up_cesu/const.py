"""Constants for the Up CESU integration.

This module defines constants used across the Up CESU Home Assistant integration,
including configuration keys and update intervals.
"""

import os
from datetime import timedelta

# Domain name for this integration (used in entity IDs, service names, etc.)
DOMAIN = "up_cesu"

# Configuration entry keys
CONF_CODE_CESU = "code_cesu"  # User code CESU for Up authentication
CONF_PASSWORD = "password"    # User password for Up authentication
CONF_BROWSERLESS_URL = "browserless_url"  # URL for Browserless service

# How often to refresh data from the Up CESU website (default: every 6 hours)
UPDATE_INTERVAL = timedelta(hours=6)

# Base URL for the Up CESU website
BASE_URL = "https://monespace-cheque-domicile.up.coop/beneficiaire/"

# Browserless configuration
BROWSERLESS_URL = os.getenv("UP_CESU_BROWSERLESS_URL", "http://browserless:3000")
BROWSERLESS_TIMEOUT = 60000  # 60 seconds
DEBUG_MODE = os.getenv("UP_CESU_DEBUG", "false").lower() == "true"
