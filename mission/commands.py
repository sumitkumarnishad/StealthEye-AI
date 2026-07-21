from mission import planner


def add(lat, lon, alt=20):
    return planner.add_waypoint(lat, lon, alt)


def delete(idx):
    planner.delete_waypoint(idx)


def clear():
    planner.clear()


def save():
    planner.save()


def load():
    planner.load()


def distance():
    return planner.total_distance()


def eta(speed=5):
    return planner.estimate_time(speed)


def list_waypoints():
    return planner.get_waypoints()