from flask import Flask, render_template, jsonify, Response, send_from_directory, request, send_file
import cv2
import json
import sqlite3
import time
import os
import csv
from ultralytics import YOLO
from datetime import datetime
from pathlib import Path
from telemetry.telemetry_manager import telemetry
from mission.mission_api import mission_api

app = Flask(__name__)
app.register_blueprint(mission_api)

# -------------------------------
# YOLO Model
# -------------------------------
model = YOLO("yolov8n.pt")

# -------------------------------
# Webcam
# -------------------------------
camera = cv2.VideoCapture(0)

# -------------------------------
# Anti Spam Save Timer
# -------------------------------
last_saved_time = 0
# -------------------------------
# ByteTrack Unique Person IDs
# -------------------------------
tracked_person_ids = set()

# -------------------------------
# Screenshot Folder
# -------------------------------
os.makedirs("screenshots", exist_ok=True)


# -------------------------------
# Database Initialization
# -------------------------------
def init_db():

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS detections(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        track_id INTEGER,
        object_name TEXT,
        confidence REAL,
        latitude REAL,
        longitude REAL,
        timestamp TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# -------------------------------
# GPS Reader
# -------------------------------
def get_gps():

    try:

        with open("telemetry/gps.json", "r") as f:
            data = json.load(f)

        return data["lat"], data["lon"]

    except:

        return 0, 0


# -------------------------------
# Save Detection
# -------------------------------
def save_detection(track_id, obj_name, conf):

    lat, lon = get_gps()

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO detections
    (track_id, object_name, confidence, latitude, longitude, timestamp)
    VALUES (?, ?, ?, ?, ?, ?)
    """,
    (
        track_id,
        obj_name,
        float(conf),
        lat,
        lon,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


# -------------------------------
# Camera Generator
# -------------------------------
def generate_frames():

    global last_saved_time

    while True:

        success, frame = camera.read()

        if not success:
            break

        results = model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            verbose=False
        )

        for r in results:

            for box in r.boxes:

                cls = int(box.cls[0])
                conf = float(box.conf[0])

                obj_name = model.names[cls]

                track_id = None
                if box.id is not None:
                    track_id = int(box.id[0])

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                label = obj_name
                if track_id is not None:
                    label = f"{obj_name} | ID: {track_id}"

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)
                cv2.putText(frame, label, (x1, max(20,y1-10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

                if conf > 0.60:

                    current_time = time.time()

                    if obj_name == "person":

                        if track_id is not None and track_id not in tracked_person_ids:

                            tracked_person_ids.add(track_id)
                            save_detection(track_id, obj_name, conf)

                            filename = (
                                "screenshots/"
                                + datetime.now().strftime("%Y%m%d_%H%M%S")
                                + ".jpg"
                            )

                            cv2.imwrite(filename, frame)

                    else:

                        if current_time - last_saved_time > 5:
                            save_detection(track_id, obj_name, conf)
                            last_saved_time = current_time

        annotated_frame = frame

        ret, buffer = cv2.imencode(".jpg", annotated_frame)

        frame = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame +
            b"\r\n"
        )
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/gps")
def gps():

    try:
        with open("telemetry/gps.json", "r") as f:
            data = json.load(f)

    except:
        data = {
            "lat": 0,
            "lon": 0
        }

    return jsonify(data)


@app.route("/video_feed")
def video_feed():

    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/human_count")
def human_count():
    return jsonify({"count": len(tracked_person_ids)})


@app.route("/detections")
def detections():

    object_filter = request.args.get("object","all").lower()
    min_confidence = float(request.args.get("min_confidence",0))

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT track_id,
               object_name,
               confidence,
               latitude,
               longitude,
               timestamp
        FROM detections
        ORDER BY id DESC
        LIMIT 200
    """)

    rows = cur.fetchall()

    conn.close()

    result = []

    for row in rows:

        if object_filter != "all" and row[1].lower() != object_filter:
            continue

        if (row[2] * 100) < min_confidence:
            continue


        result.append({
            "track_id": row[0],
            "object": row[1],
            "confidence": round(row[2] * 100, 2),
            "lat": row[3],
            "lon": row[4],
            "time": row[5],
            "maps": f"https://maps.google.com/?q={row[3]},{row[4]}"
        })

    return jsonify(result)


@app.route("/stats")
def stats():

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM detections")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(DISTINCT track_id) FROM detections WHERE object_name='person' AND track_id IS NOT NULL")
    unique_persons = cur.fetchone()[0]

    cur.execute("SELECT timestamp FROM detections ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    last_detection = row[0] if row else "-"

    lat, lon = get_gps()

    conn.close()

    return jsonify({
        "total_detections": total,
        "unique_persons": unique_persons,
        "current_humans": len(tracked_person_ids),
        "last_detection": last_detection,
        "latitude": lat,
        "longitude": lon
    })




@app.route("/analytics")
def analytics():
    return render_template("analytics.html")


@app.route("/gallery")
def gallery():
    return render_template("gallery.html")


@app.route("/logs")
def logs():
    return render_template("logs.html")


@app.route("/settings")
def settings():
    return render_template("settings.html")


@app.route("/chart_data")
def chart_data():

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT object_name, COUNT(*)
        FROM detections
        GROUP BY object_name
    """)
    rows = cur.fetchall()

    labels = [r[0] for r in rows]
    values = [r[1] for r in rows]

    cur.execute("""
        SELECT substr(timestamp,12,5), COUNT(*)
        FROM detections
        GROUP BY substr(timestamp,12,5)
        ORDER BY substr(timestamp,12,5)
        LIMIT 20
    """)
    timeline = cur.fetchall()

    conn.close()

    return jsonify({
        "labels": labels,
        "values": values,
        "timeline_labels": [t[0] for t in timeline],
        "timeline_values": [t[1] for t in timeline]
    })


@app.route("/gallery_data")
def gallery_data():

    folder = Path("screenshots")
    images = []

    if folder.exists():
        files = sorted(folder.glob("*.jpg"),
                       key=lambda f: f.stat().st_mtime,
                       reverse=True)

        for f in files:
            images.append({
                "name": f.name,
                "url": "/screenshots/" + f.name
            })

    return jsonify(images)



@app.route("/export_csv")
def export_csv():

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT track_id, object_name, confidence,
               latitude, longitude, timestamp
        FROM detections
        ORDER BY id DESC
    """)
    rows = cur.fetchall()
    conn.close()

    filename = "detections.csv"

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Track ID","Object","Confidence",
            "Latitude","Longitude","Timestamp"
        ])
        writer.writerows(rows)

    return send_file(filename, as_attachment=True)


@app.route("/telemetry")
def telemetry_api():
    return jsonify(telemetry.get_data())

@app.route("/screenshots/<filename>")
def screenshot_file(filename):
    return send_from_directory("screenshots", filename)


if __name__ == "__main__":

    app.run(
        debug=True,
        threaded=True
    )