import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import cv2
import mediapipe as mp
import serial
import time

# ================= SERIAL =================
PORT = "/dev/tty.usbserial-10"
BAUD = 9600

try:
    arduino = serial.Serial(PORT, BAUD, timeout=1)
    time.sleep(2)  # wait for Arduino reset
    print("✅ Arduino connected on", PORT)
except Exception as e:
    print("❌ Arduino not connected:", e)
    arduino = None

# ================= MEDIAPIPE =================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)
mp_draw = mp.solutions.drawing_utils

# ================= CAMERA =================
cap = cv2.VideoCapture(0)

finger_tips = [8, 12, 16, 20]
prev_command = ""

print("✋ Show hand gestures...")

while True:
    ret, img = cap.read()
    if not ret:
        print("❌ Camera error")
        break

    img = cv2.flip(img, 1)
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)

    command = ""
    text = "NO HAND"

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            lmList = []
            h, w, _ = img.shape

            for lm in handLms.landmark:
                lmList.append((int(lm.x * w), int(lm.y * h)))

            fingers = []

            # Thumb
            fingers.append(1 if lmList[4][0] > lmList[3][0] else 0)

            # Other fingers
            for tip in finger_tips:
                fingers.append(1 if lmList[tip][1] < lmList[tip - 2][1] else 0)

            finger_count = fingers.count(1)

            # ========== GESTURE → COMMAND ==========
            if finger_count == 0:
                command = 'O'
                text = "ALL OFF"
            elif finger_count == 1:
                command = 'L'
                text = "LIGHT ON"
            elif finger_count == 2:
                command = 'F'
                text = "FAN ON"
            elif finger_count == 3:
                command = 'l'
                text = "LIGHT OFF"
            elif finger_count == 4:
                command = 'f'
                text = "FAN OFF"
            elif finger_count == 5:
                command = 'A'
                text = "ALL ON"
            else:
                command = ''
                text = "NO ACTION"

            # ========== DEBUG PRINT ==========
            print(f"Fingers: {finger_count} | Command: {command}")

            # ========== SEND SERIAL ==========
            if command and command != prev_command:
                if arduino:
                    arduino.write(command.encode())
                    print("➡ Sent:", command)
                prev_command = command

            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

    cv2.putText(img, text, (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 1,
                (0, 255, 0), 3)

    cv2.imshow("Hand Gesture Control (Debug)", img)

    if cv2.waitKey(1) & 0xFF == 27:  # ESC
        break

cap.release()
cv2.destroyAllWindows()
if arduino:
    arduino.close()
