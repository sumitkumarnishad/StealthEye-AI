# ==========================================
# STEALTH EYE TELEMETRY MANAGER
# ==========================================

from telemetry.auto_connect import get_available_ports, find_flight_controller
import threading
import time


class TelemetryManager:

    def __init__(self):
        self.master = None
        self.data = {
            "connected": False,
            "port_count": 0,
            "ports": [],
            "flight_controller": None
        }

        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):

        while True:

            self.data["ports"] = get_available_ports()
            self.data["port_count"] = len(self.data["ports"])

            if self.master is None:
                self.master = find_flight_controller()

                if self.master:
                    self.data["connected"] = True
                    self.data["flight_controller"] = "MAVLink Flight Controller"
                else:
                    self.data["connected"] = False
                    self.data["flight_controller"] = None

            time.sleep(5)

    def get_data(self):
        return self.data


telemetry = TelemetryManager()


if __name__ == "__main__":

    while True:
        print(telemetry.get_data())
        time.sleep(2)
