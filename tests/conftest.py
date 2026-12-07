import sys
from unittest.mock import MagicMock

# Mock homeassistant modules before they are imported
sys.modules['homeassistant'] = MagicMock()
sys.modules['homeassistant.config_entries'] = MagicMock()
sys.modules['homeassistant.core'] = MagicMock()
sys.modules['homeassistant.exceptions'] = MagicMock()
sys.modules['homeassistant.const'] = MagicMock()
sys.modules['homeassistant.helpers.update_coordinator'] = MagicMock()
sys.modules['homeassistant.helpers.aiohttp_client'] = MagicMock()
sys.modules['homeassistant.helpers.config_entry_oauth2_flow'] = MagicMock()
sys.modules['homeassistant.components'] = MagicMock()
sys.modules['homeassistant.components.sensor'] = MagicMock()
sys.modules['homeassistant.helpers'] = MagicMock()
sys.modules['homeassistant.helpers.device_registry'] = MagicMock()
sys.modules['homeassistant.helpers.entity_platform'] = MagicMock()

# Set up specific attributes
sys.modules['homeassistant'].config_entries = sys.modules['homeassistant.config_entries']
sys.modules['homeassistant'].core = sys.modules['homeassistant.core']
sys.modules['homeassistant'].exceptions = sys.modules['homeassistant.exceptions']
sys.modules['homeassistant'].const = sys.modules['homeassistant.const']
sys.modules['homeassistant'].helpers = sys.modules['homeassistant.helpers']
sys.modules['homeassistant'].helpers.update_coordinator = sys.modules['homeassistant.helpers.update_coordinator']
sys.modules['homeassistant'].helpers.aiohttp_client = sys.modules['homeassistant.helpers.aiohttp_client']
sys.modules['homeassistant'].helpers.config_entry_oauth2_flow = sys.modules['homeassistant.helpers.config_entry_oauth2_flow']
sys.modules['homeassistant'].components = sys.modules['homeassistant.components']
sys.modules['homeassistant'].components.sensor = sys.modules['homeassistant.components.sensor']
sys.modules['homeassistant'].helpers.device_registry = sys.modules['homeassistant.helpers.device_registry']
sys.modules['homeassistant'].helpers.entity_platform = sys.modules['homeassistant.helpers.entity_platform']

# Mock specific classes and functions
sys.modules['homeassistant.config_entries'].ConfigEntry = MagicMock
sys.modules['homeassistant.core'].HomeAssistant = MagicMock
sys.modules['homeassistant.exceptions'].ConfigEntryNotReady = Exception
sys.modules['homeassistant.exceptions'].ConfigEntryAuthFailed = Exception
# Create a proper mock for Platform with SENSOR attribute
platform_mock = MagicMock()
platform_mock.SENSOR = "sensor"
sys.modules['homeassistant.const'].Platform = platform_mock
sys.modules['homeassistant.helpers.update_coordinator'].DataUpdateCoordinator = MagicMock
sys.modules['homeassistant.helpers.update_coordinator'].UpdateFailed = Exception
sys.modules['homeassistant.helpers.aiohttp_client'].async_get_clientsession = MagicMock

# Mock sensor-specific classes with proper attributes
sensor_device_class_mock = MagicMock()
sensor_device_class_mock.MONETARY = "monetary"
sys.modules['homeassistant.components.sensor'].SensorDeviceClass = sensor_device_class_mock

sensor_state_class_mock = MagicMock()
sensor_state_class_mock.MEASUREMENT = "measurement"
sys.modules['homeassistant.components.sensor'].SensorStateClass = sensor_state_class_mock

sys.modules['homeassistant.components.sensor'].SensorEntity = MagicMock
sys.modules['homeassistant.components.sensor'].SensorEntityDescription = MagicMock

# Mock device registry
sys.modules['homeassistant.helpers.device_registry'].DeviceInfo = MagicMock

# Mock entity platform
sys.modules['homeassistant.helpers.entity_platform'].AddEntitiesCallback = MagicMock