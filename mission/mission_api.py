from flask import Blueprint, request, jsonify
from mission.route_planner import planner

mission_api = Blueprint("mission_api", __name__)


@mission_api.route("/mission/add", methods=["POST"])
def add_waypoint():

    data = request.json

    lat = data["lat"]
    lon = data["lon"]
    alt = data.get("altitude", 20)

    wp = planner.add_waypoint(lat, lon, alt)

    return jsonify({
        "status": "success",
        "waypoint": wp
    })


@mission_api.route("/mission/list")
def mission_list():

    return jsonify(planner.get_waypoints())


@mission_api.route("/mission/delete/<int:wp_id>", methods=["DELETE"])
def delete_waypoint(wp_id):

    planner.delete_waypoint(wp_id)

    return jsonify({
        "status": "deleted"
    })


@mission_api.route("/mission/clear", methods=["POST"])
def clear():

    planner.clear()

    return jsonify({
        "status": "cleared"
    })


@mission_api.route("/mission/save", methods=["POST"])
def save():

    planner.save()

    return jsonify({
        "status": "saved"
    })


@mission_api.route("/mission/load", methods=["POST"])
def load():

    planner.load()

    return jsonify({
        "status": "loaded"
    })


@mission_api.route("/mission/summary")
def summary():

    return jsonify({

        "waypoints": planner.get_waypoints(),

        "total_distance": planner.total_distance(),

        "estimated_time": planner.estimate_time()

    })