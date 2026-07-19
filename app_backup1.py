from flask import Flask, render_template, jsonify, Response
import cv2
import json
import sqlite3
import time
import os
from ultralytics import YOLO
from datetime import datetime

app = Flask(__name__)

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
def save_detection(obj_name, conf):

    lat, lon = get_gps()

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO detections
    (object_name, confidence, latitude, longitude, timestamp)
    VALUES (?, ?, ?, ?, ?)
    """,
    (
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

        results = model(frame, verbose=False)

        for r in results:

            for box in r.boxes:

                cls = int(box.cls[0])
                conf = float(box.conf[0])

                obj_name = model.names[cls]

                if conf > 0.60:

                    current_time = time.time()

                    if current_time - last_saved_time > 5:

                        save_detection(obj_name, conf)

                        if obj_name == "person":

                            filename = (
                                "screenshots/"
                                + datetime.now().strftime("%Y%m%d_%H%M%S")
                                + ".jpg"
                            )

                            cv2.imwrite(filename, frame)

                        last_saved_time = current_time

        annotated_frame = results[0].plot()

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

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT COUNT(*)
        FROM detections
        WHERE object_name=?
    """, ("person",))

    count = cur.fetchone()[0]

    conn.close()

    return jsonify({
        "count": count
    })


@app.route("/detections")
def detections():

    conn = sqlite3.connect("detections.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT object_name,
               confidence,
               latitude,
               longitude,
               timestamp
        FROM detections
        ORDER BY id DESC
        LIMIT 20
    """)

    rows = cur.fetchall()

    conn.close()

    result = []

    for row in rows:

        result.append({
            "object": row[0],
            "confidence": round(row[1] * 100, 2),
            "lat": row[2],
            "lon": row[3],
            "time": row[4]
        })

    return jsonify(result)


if __name__ == "__main__":

    app.run(
        debug=True,
        threaded=True
    )