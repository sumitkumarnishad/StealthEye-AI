import copy
import threading
import time
from telemetry.config import CONNECTION_MODE, DEMO_TELEMETRY, RECONNECT_DELAY
from telemetry.mavlink_reader import MAVLinkReader

class TelemetryManager:
    def __init__(self):
        self.lock=threading.Lock()
        self.reader=MAVLinkReader()
        self.master=None
        self.data=copy.deepcopy(DEMO_TELEMETRY)
        self.data["connection_mode"]=CONNECTION_MODE
        if CONNECTION_MODE=="OFFLINE":
            print("[Telemetry] Demo/offline telemetry enabled.")
        else:
            self.data["connected"]=False
            self.data["flight_mode"]=None
            threading.Thread(target=self._worker,daemon=True).start()

    def _worker(self):
        while True:
            if self.master is None:
                self.master=self.reader.connect()
                with self.lock:
                    self.data["connected"]=self.master is not None
                    self.data["last_error"]=self.reader.last_error
                if self.master is None:
                    time.sleep(RECONNECT_DELAY); continue
            packet=self.reader.get_packet()
            if self.reader.master is None:
                self.master=None
                with self.lock:
                    self.data["connected"]=False
                    self.data["last_error"]=self.reader.last_error
                time.sleep(RECONNECT_DELAY); continue
            if packet:
                with self.lock:
                    self.data["connected"]=True
                    t=packet["type"]
                    if t=="HEARTBEAT": self.data.update(flight_mode=packet["mode"],armed=packet["armed"])
                    elif t=="BATTERY": self.data.update(battery_voltage=packet["voltage"],battery_remaining=packet["remaining"])
                    elif t=="GPS": self.data.update(gps_fix=packet["fix"],satellites=packet["satellites"])
                    elif t=="POSITION": self.data.update(latitude=packet["lat"],longitude=packet["lon"],altitude=packet["alt"],heading=packet["heading"])
                    elif t=="HUD": self.data["ground_speed"]=packet["ground_speed"]
                    elif t=="ATTITUDE": self.data.update(roll=packet["roll"],pitch=packet["pitch"],yaw=packet["yaw"])
            time.sleep(.02)

    def get_data(self):
        with self.lock: return copy.deepcopy(self.data)

telemetry=TelemetryManager()
