import time
import serial
from AccessController import AccessController
from AccessPoint import AccessPoint
from User import Trainee, CertifiedTechnician, Admin

# ---------- setup (same objects main.py makes) ----------
controller = AccessController()
door = AccessPoint("Workshop door", 2)

# Register users with the EXACT UID string the Arduino prints (uppercase hex, no spaces).
# Replace these with your real card UIDs.
controller.addUser(Admin("Mehtab", "A1B2C3D4"))
controller.addUser(CertifiedTechnician("Tech", "11223344"))
controller.addUser(Trainee("Trainee", "AABBCCDD"))

# ---------- serial ----------
ser = serial.Serial("COM15", 9600, timeout=1)   # change COM3 to your port
time.sleep(2)                                  # Uno resets when the port opens

pending = None   # holds a Trainee's UID while waiting for a supervisor tap

while True:
    line = ser.readline().decode(errors="ignore").strip()
    if not line.startswith("UID:"):
        continue
    uid = line[4:]

    if pending is None:
        result = controller.tap(uid, door)
        if result == "Waiting":
            pending = uid                      # next card is the supervisor
    else:
        result = controller.tap(pending, door, uid)
        pending = None

    user = controller.find(uid)
    name = user.name if user else ""
    print("Scanned:", uid, "->", result)

    if result == "Granted":
        ser.write(f"G:{name}\n".encode())
    elif result == "Waiting":
        ser.write(b"W\n")
    else:
        ser.write(b"D\n")