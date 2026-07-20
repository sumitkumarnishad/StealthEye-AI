# ==========================================
# STEALTH EYE AUTO PORT DETECTOR
# ==========================================

import serial.tools.list_ports
from pymavlink import mavutil
from telemetry.config import BAUD_RATES, HEARTBEAT_TIMEOUT


def get_available_ports():
    """
    Return all available COM ports.
    """

    ports = serial.tools.list_ports.comports()

    port_list = []

    for port in ports:
        port_list.append({
            "device": port.device,
            "description": port.description,
            "hwid": port.hwid
        })

    return port_list



def find_flight_controller():

    ports = get_available_ports()

    for port in ports:

        for baud in BAUD_RATES:

            try:

                print(f"Trying {port['device']} @ {baud}")

                master = mavutil.mavlink_connection(
                    port["device"],
                    baud=baud
                )

                heartbeat = master.wait_heartbeat(
                    timeout=HEARTBEAT_TIMEOUT
                )

                if heartbeat:
                    print("Connected!")
                    return master

            except Exception:
                pass

    return None


if __name__ == "__main__":

    ports = get_available_ports()

    if len(ports) == 0:
        print("No COM ports found.")

    else:

        print("Available COM Ports:\n")

        for p in ports:

            print(f"{p['device']}  -->  {p['description']}")

    controller = find_flight_controller()

    if controller:
        print("Flight Controller Connected")
    else:
        print("No Flight Controller Found")