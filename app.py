from flask import Flask, request, jsonify, render_template
import serial
import joblib
import numpy as np
import threading
import time
import os
import subprocess

app = Flask(__name__)

# ==============================
# LOAD ML MODELS
# ==============================
try:
    dir_model = joblib.load("intent_model.pkl")
    speed_model = joblib.load("speed_model.pkl")
    print("Models loaded successfully.")
except Exception as e:
    print(f"Error loading models: {e}")
    dir_model, speed_model = None, None

# ==============================
# LABEL MAPPING
# ==============================
intent_map = {
    0: "STOP",
    1: "FORWARD",
    2: "BACKWARD",
    3: "LEFT",
    4: "RIGHT"
}

speed_map = {
    0: "SLOW",
    1: "NORMAL",
    2: "FAST"
}

# ==============================
# CONNECT BLUETOOTH
# ==============================
arduino = None
try:
    arduino = serial.Serial("COM3", 9600, timeout=1)   # change COM if needed
    time.sleep(2)
    print("Bluetooth Connected!")
except Exception as e:
    print(f"Warning: Could not connect to Arduino: {e}. Running in Mock Mode.")

# ==============================
# VECTOR CONFIG
# ==============================
VECTOR_SIZE = 64

def text_to_vector(text, n=3, dim=VECTOR_SIZE):
    text = text.lower()
    vec = np.zeros(dim)

    for i in range(len(text) - n + 1):
        ngram = text[i:i+n]
        idx = hash(ngram) % dim
        vec[idx] += 1

    return vec

def predict_command(text):
    if not dir_model or not speed_model:
        return 0, 0 # Default to STOP SLOW if models fail to load

    X = text_to_vector(text).reshape(1, -1)
    direction = dir_model.predict(X)[0]
    speed = speed_model.predict(X)[0]
    return direction, speed

# ==============================
# ROUTES
# ==============================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/command', methods=['POST'])
def handle_command():
    data = request.json
    text = data.get('command', '')
    
    if not text:
        return jsonify({"error": "No command provided"}), 400

    print(f"Received text: {text}")

    # ---- ML Prediction ----
    direction_id, speed_id = predict_command(text)
    
    direction = intent_map.get(int(direction_id), "STOP")
    speed = speed_map.get(int(speed_id), "SLOW")

    # Override for manual direct commands (if UI sends direct direction)
    if text.upper() in ["STOP", "FORWARD", "BACKWARD", "LEFT", "RIGHT"]:
        direction = text.upper()
        # Keep previous speed or default to normal if not specified
        speed = data.get('speed', 'NORMAL').upper()

    final_command = f"{direction} {speed}"
    print(f"Sending: {final_command}")

    # ---- Send to Arduino ----
    if arduino and arduino.is_open:
        try:
            arduino.write((final_command + "\n").encode())
            status = "Sent to Robot"
        except Exception as e:
            status = f"Serial Error: {e}"
    else:
        status = "Mock Mode (Arduino not connected)"

    return jsonify({
        "direction": direction,
        "speed": speed,
        "raw_text": text,
        "robot_status": status
    })

@app.route('/api/launch-simulation', methods=['POST'])
def launch_simulation():
    try:
        import sys
        import subprocess
        # Launch the local python pygame simulation script asynchronously in a new console
        subprocess.Popen([sys.executable, 'voice_command.py'], creationflags=subprocess.CREATE_NEW_CONSOLE)
        return jsonify({"status": "Pygame simulation launched successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Ensure templates folder exists
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    app.run(debug=True, port=5000)
