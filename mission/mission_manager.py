from mission import planner


class MissionManager:

    def mission_summary(self):

        return {
            "waypoints": planner.get_waypoints(),
            "total_distance": planner.total_distance(),
            "estimated_time": planner.estimate_time()
        }


manager = MissionManager()