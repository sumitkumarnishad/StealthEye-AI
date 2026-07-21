"""
Stealth Eye AI Drone
Mission Route Planner
"""

import json
import math
from pathlib import Path


class RoutePlanner:
    def __init__(self):
        self.waypoints = []

    # -------------------------
    # Waypoint Functions
    # -------------------------

    def add_waypoint(self, lat, lon, altitude=20):
        wp = {
            "id": len(self.waypoints) + 1,
            "lat": float(lat),
            "lon": float(lon),
            "altitude": float(altitude)
        }
        self.waypoints.append(wp)
        return wp

    def delete_waypoint(self, waypoint_id):
        self.waypoints = [
            wp for wp in self.waypoints
            if wp["id"] != waypoint_id
        ]
        self.renumber()

    def clear(self):
        self.waypoints = []

    def renumber(self):
        for i, wp in enumerate(self.waypoints):
            wp["id"] = i + 1

    # -------------------------
    # Distance Calculation
    # -------------------------

    @staticmethod
    def haversine(lat1, lon1, lat2, lon2):
        R = 6371000

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)

        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)

        a = (
            math.sin(dphi / 2) ** 2
            + math.cos(phi1)
            * math.cos(phi2)
            * math.sin(dlambda / 2) ** 2
        )

        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def total_distance(self):
        if len(self.waypoints) < 2:
            return 0.0

        distance = 0.0
        for i in range(len(self.waypoints) - 1):
            w1 = self.waypoints[i]
            w2 = self.waypoints[i + 1]

            distance += self.haversine(
                w1["lat"], w1["lon"],
                w2["lat"], w2["lon"]
            )

        return round(distance, 2)

    # -------------------------
    # Mission Time
    # -------------------------

    def estimate_time(self, speed=5):
        if speed <= 0:
            return 0.0
        return round(self.total_distance() / speed, 2)

    # -------------------------
    # Save / Load
    # -------------------------

    def save(self, filename="missions/default.json"):
        Path("missions").mkdir(exist_ok=True)

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.waypoints, f, indent=4)

    def load(self, filename="missions/default.json"):
        with open(filename, "r", encoding="utf-8") as f:
            self.waypoints = json.load(f)

        self.renumber()

    # -------------------------
    # Export
    # -------------------------

    def get_waypoints(self):
        return self.waypoints


planner = RoutePlanner()


if __name__ == "__main__":
    planner.add_waypoint(26.4503589, 80.1937037, 20)
    planner.add_waypoint(26.4510000, 80.1945000, 20)

    print("Waypoints:", planner.get_waypoints())
    print("Distance:", planner.total_distance(), "meters")
    print("ETA:", planner.estimate_time(), "seconds")
