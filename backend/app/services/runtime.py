from app.services.host_manager import HostMonitorManager
from app.services.ws_manager import ws_manager

monitor_manager = HostMonitorManager(ws_manager=ws_manager)
