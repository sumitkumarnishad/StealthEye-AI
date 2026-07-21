from pymavlink import mavutil
from telemetry.config import CONNECTION_MODE, SITL_CONNECTION
from telemetry.auto_connect import find_flight_controller

class MAVLinkReader:
    def __init__(self):
        self.master=None
        self.last_error=None

    def connect(self):
        self.last_error=None
        if CONNECTION_MODE=="OFFLINE":
            print("[Telemetry] OFFLINE mode - no flight controller required.")
            return None
        try:
            if CONNECTION_MODE=="SITL":
                self.master=mavutil.mavlink_connection(SITL_CONNECTION, autoreconnect=True)
                if self.master.wait_heartbeat(timeout=10) is None:
                    raise TimeoutError("No SITL heartbeat received")
            elif CONNECTION_MODE=="HARDWARE":
                self.master=find_flight_controller()
            else:
                raise ValueError("Unknown CONNECTION_MODE: "+CONNECTION_MODE)
            return self.master
        except Exception as exc:
            self.last_error=str(exc)
            self.master=None
            print("[Telemetry] Connection unavailable:", exc)
            return None

    def read_message(self):
        if self.master is None: return None
        try: return self.master.recv_match(blocking=False)
        except Exception as exc:
            self.last_error=str(exc); self.master=None; return None

    def get_packet(self):
        msg=self.read_message()
        if msg is None: return None
        t=msg.get_type()
        if t=="HEARTBEAT":
            return {"type":"HEARTBEAT","mode":mavutil.mode_string_v10(msg),"armed":bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)}
        if t=="GPS_RAW_INT":
            return {"type":"GPS","fix":msg.fix_type,"satellites":msg.satellites_visible}
        if t=="GLOBAL_POSITION_INT":
            return {"type":"POSITION","lat":msg.lat/1e7,"lon":msg.lon/1e7,"alt":msg.relative_alt/1000,"heading":msg.hdg/100 if msg.hdg!=65535 else None}
        if t=="SYS_STATUS":
            return {"type":"BATTERY","voltage":msg.voltage_battery/1000,"remaining":msg.battery_remaining}
        if t=="VFR_HUD":
            return {"type":"HUD","ground_speed":msg.groundspeed,"airspeed":msg.airspeed,"climb":msg.climb}
        if t=="ATTITUDE":
            return {"type":"ATTITUDE","roll":msg.roll,"pitch":msg.pitch,"yaw":msg.yaw}
        return None
