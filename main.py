import speech_recognition as sr
import serial
import joblib
import time
import numpy as np

# ==============================
# LOAD ML MODELS
# ==============================
dir_model = joblib.load("intent_model.pkl")
speed_model = joblib.load("speed_model.pkl")

# ==============================
# LABEL MAPPING (VERY IMPORTANT)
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
arduino = serial.Serial("COM3", 9600)   # change COM if needed
time.sleep(2)

print("Bluetooth Connected!")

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
    X = text_to_vector(text).reshape(1, -1)
    direction = dir_model.predict(X)[0]
    speed = speed_model.predict(X)[0]
    return direction, speed

# ==============================
# SPEECH RECOGNITION SETUP
# ==============================
recognizer = sr.Recognizer()

print("System Ready. Speak commands...")

# ==============================
# MAIN LOOP
# ==============================
while True:
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("\nSpeak command...")
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)

        text = recognizer.recognize_google(audio)
        print("You said:", text)

        # ---- ML Prediction ----
        direction_id, speed_id = predict_command(text)
        print("Raw prediction:", direction_id, speed_id)

        # ---- Convert Numbers → Words ----
        direction = intent_map[int(direction_id)]
        speed = speed_map[int(speed_id)]

        final_command = direction + " " + speed
        print("Sending:", final_command)

        # ---- Send to Arduino ----
        arduino.write((final_command + "\n").encode())

    except sr.WaitTimeoutError:
        print("No speech detected.")
    except Exception as e:
        print("Error:", e)