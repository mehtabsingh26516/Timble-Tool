# RFID-Based Access & Tool Tracking System

Python OOP project (student project, CS/AI-ML). A security system for a workshop/lab
that restricts access to machines and logs who tapped in.

## Goal
A card-tap security system. A person taps an RFID card at a door, the system decides
whether they get in, shows the result on an LCD with a buzzer, and everything is logged.
A desktop GUI shows who tapped in and lets an admin manage users and roles.

The system runs on two sides connected by a USB serial cable:
- **Arduino Uno (C++)**: hardware layer. Reads the card with the MFRC522, shows messages
  on the LCD, and beeps the buzzer.
- **Python on the laptop**: all the OOP logic (users, roles, access decisions, logging,
  saving) plus the GUI. It reads the card ID from the Arduino and sends back the decision.

## Rules for helping me
- Python for the project logic, C++ for the Arduino sketch and for any DSA problems.
- When I'm close to a solution, let me try coding it myself before showing the answer.
- For code changes, give exact find/replace blocks with surrounding context, or a full
  file replacement if many parts change at once.
- Flag anything that is outside what my course has taught.
- The existing code is the source of truth. If the README and the code disagree,
  the README gets corrected, not the code.

## Conventions
- Higher level number = more power (Trainee 1, CertifiedTechnician 2, Admin 3).
- Access results are the exact strings "Granted", "Denied", "Waiting".
- Method names are camelCase (some start with a capital, e.g. AuthorizeAccess, Using, Left).
- Private attributes use double underscore (e.g. __Id, __level, __reqLevel) and are read
  through getters.

## File layout
```
ArdOOPS/
├── User.py              # User, Trainee, CertifiedTechnician, Admin
├── Equipment.py         # Equipment, Consumable, PowerTool
├── AccessPoint.py       # AccessPoint
├── AccessController.py  # AccessController
├── gui.py               # Tkinter GUI + serial link to the Arduino (the main program)
├── bridge.py            # console-only version of the serial link (no GUI)
├── main.py              # test code
├── data.json            # saved users and logs (created automatically)
├── <sketch>.ino         # Arduino sketch (C++)
└── README.md
```
Imports use the file name without .py and match its exact capitalisation,
e.g. `from User import Trainee`, `from AccessController import AccessController`.

`gui.py` and `bridge.py` both open the Arduino's serial port, and only one program can
use it at a time. Run one or the other, never both.

## Class design (as currently written)

### User.py
- `User(name, ID, level, exist=False)`: public `name`, private card ID and level.
  - If `exist` is False, `__init__` hashes the raw card ID with `hashlib` (SHA256) and
    stores the hex digest (no salt). If `exist` is True, the ID is assumed to be a hash
    already and is stored as it is (used when loading from a file or changing a role).
  - `getCardId()` returns the stored hash. `getLevel()` returns the level.
  - `checkRawId(rawId)`: hashes a tapped raw ID and returns True if it matches the
    stored hash.
  - The base class has NO `AuthorizeAccess`; each subclass defines its own
    (polymorphism). Only the subclasses should be used.
- `Trainee(name, ID, exist=False)`: level 1. `AuthorizeAccess(reqLevel)` always returns
  "Waiting" (a supervisor tap is needed), whatever the required level is.
- `CertifiedTechnician(name, ID, exist=False)`: level 2. `AuthorizeAccess(reqLevel)`
  returns "Granted" if level >= reqLevel, else "Denied".
- `Admin(name, ID, exist=False)`: level 3. `AuthorizeAccess(reqLevel)` always returns
  "Granted".

### Equipment.py
- `Equipment(name, reqLevel)`: public `name`, private required level, `getReqLevel()`.
- `Consumable(name, reqLevel, qty)`: adds public `quantity`.
  - `takeEquipment()`: lowers quantity by 1; raises `ValueError("Out of Stock")`
    if quantity is 0 or less.
  - `putEquipment()`: raises quantity by 1.
- `PowerTool(name, reqLevel)`: starts free (`occupied = False`, `holder = None`).
  - `Using(user)`: if the tool is already occupied, raises `ValueError("Already Occupied")`;
    otherwise sets `occupied = True` and `holder = user.getCardId()` (the hash).
    Returns None.
  - `Left()`: sets `occupied = False` and `holder = None`.
  - Equipment's required level is NOT checked inside these methods. The level check is
    done by the user's `AuthorizeAccess`, called from `AccessController.tap`.
- Equipment is not connected to the GUI or the card reader yet.

### AccessPoint.py
- `AccessPoint(name, reqLevel)`: a door or machine, with public `name`, private
  required level and `getReqLevel()`.
- It is NOT a child of Equipment, because it is a place, not a tool.
- The GUI creates one: `AccessPoint("Workshop door", 2)`.

### AccessController.py
- `AccessController()`: takes no arguments. Holds `UserList` and `LogList`, both created
  per object in `__init__`.
- `addUser(user)`: appends a user to `UserList`.
- `find(Id)`: loops through `UserList` and returns the first user whose
  `checkRawId(Id)` is True, or `None` if no one matches (a simple O(n) loop).
- `tap(rawId, accessPoint, supRawid=None)`: the access logic.
  - Finds the user with `find`. Unknown card -> "Denied".
  - Otherwise calls `user.AuthorizeAccess(accessPoint.getReqLevel())`.
  - If the result is "Waiting" (a Trainee) and a supervisor card was given, finds the
    supervisor: level >= 2 gives "Granted", unknown card or level 1 gives "Denied".
    With no supervisor card, the result stays "Waiting".
  - The supervisor is ignored for Technicians and Admins.
  - Every tap is logged as a dictionary appended to `LogList` with keys `"User"`
    (the user's name, or `None` for an unknown card), `"AccessPoint"` (the required
    level), `"Time"` (`str(datetime.now())`), `"Result"` and `"Supervisor"` (the
    supervisor's name, or `None`). Returns the result string.
- `saveData(filename)` writes users (name, hashed ID, level) and logs to a JSON file.
  `loadData(filename)` reads it back and rebuilds each user as a Trainee,
  CertifiedTechnician or Admin by level (raises `ValueError` for an unknown level).
- Uses `datetime` and `json` from the standard library (flagged: may be outside the course).

## Hardware

### Parts
Arduino Uno, MFRC522 (RC522) RFID reader, I2C 16x2 LCD, buzzer.

### Wiring
| Part | Arduino pins |
|------|--------------|
| RC522 | SS = D10, RST = D9, SPI on D11 (MOSI), D12 (MISO), D13 (SCK), 3.3 V and GND |
| I2C LCD | SDA = A4, SCL = A5, address 0x27 |
| Buzzer | D8 and GND |

The RC522 runs on **3.3 V**, not 5 V.

### Arduino sketch (C++)
Uses the `MFRC522` and `LiquidCrystal_I2C` libraries. On each new card it builds the UID
as uppercase hex with no spaces (e.g. `04A1B2C3`), sends it to Python, waits up to 2 s
for the reply, then shows the result and beeps.

### Serial protocol (9600 baud, one line per message)
| Direction | Message | Meaning |
|-----------|---------|---------|
| Arduino -> Python | `UID:<hex>` | a card was tapped |
| Python -> Arduino | `G:<name>` | Granted: LCD "Access Granted" + name, 1 beep |
| Python -> Arduino | `W` | Waiting: LCD asks for a supervisor card, 1 beep |
| Python -> Arduino | `D` | Denied: LCD "Access Denied", 2 beeps |

### Supervisor flow
A Trainee taps first and gets "Waiting". The GUI remembers that card, and the **next**
card tapped is treated as the supervisor, giving Granted or Denied for the Trainee.

### Card notes
- The RC522 only reads **13.56 MHz** cards (MIFARE-type). 125 kHz cards (EM4100 / T5577)
  cannot be read by it at all and need a different reader (e.g. RDM6300).
- Registered raw IDs must be in the same format the Arduino sends: uppercase hex, no spaces.

## GUI (gui.py, Tkinter)
- Left side: user list (name, role), **Change role** dropdown + button, **Remove selected
  user**, and an **Add user** form (name, card UID, role) with a **Use last scanned**
  button that fills in the UID of the most recent tap.
- Right side: live access log (time, user, result, supervisor), newest first.
- Reads the Arduino itself, runs the decision through `AccessController.tap`, replies to
  the Arduino, then saves.
- Users and logs are saved to `data.json` after every change and loaded on start.
- Changing a role builds a new user of the new class with the same stored hash
  (`exist=True`), so the card keeps working without the raw ID.
- Uses `tkinter`, `pyserial` and `os` (flagged: probably outside the course; ask the
  teacher if `pyserial` is allowed).

## How to run
1. Wire the hardware and upload the Arduino sketch (close the Serial Monitor first).
2. `pip install pyserial`
3. Find the Arduino's port with `python -m serial.tools.list_ports -v` (look for
   "Arduino" or "USB Serial Device", not the Bluetooth ports) and set `PORT` in `gui.py`.
4. Run `python gui.py` from the project folder.
5. Scan a card, click **Use last scanned**, enter a name and role, click **Add user**.

Re-uploading the Arduino sketch needs the port free: stop the Python program first,
upload, wait a few seconds, then start Python again.

## Build steps
1. User classes (DONE)
2. Equipment and AccessPoint classes (DONE)
3. Hash stored card IDs (DONE)
4. Access logic with the Trainee supervisor rule (DONE)
5. Save and load users and logs (DONE)
6. GUI: user list, add/remove, change role, live log (DONE)
7. Real hardware: RFID + LCD + buzzer working with Python over serial (DONE)

## Status
Everything above works end to end: tap a card, the LCD and buzzer react, the log updates
in the GUI, and roles can be changed from the GUI.

Test results from the access logic (level-2 AccessPoint):
- Trainee alone: Waiting
- Trainee with Technician or Admin supervisor: Granted
- Trainee with unknown supervisor card: Denied
- Trainee with another Trainee as supervisor: Denied
- Technician with a Trainee as "supervisor": Granted (supervisor ignored)
- Six taps produced six log entries.
- Save/load test script passed 40/40.

## Known limitations / ideas
- Card IDs are hashed with SHA256 and no salt. A 4-byte UID has few possible values, so
  the hash can be reversed by brute force. Adding a salt helps a little but does not fix
  this. Fine for a student project, worth mentioning to the teacher.
- A supervisor's level is only checked to be >= 2, not against the AccessPoint's required
  level.
- A Trainee waiting for a supervisor stays "pending" until the next card is tapped, with
  no timeout.
- Equipment checkout (`Using`, `Left`, `takeEquipment`, `putEquipment`) is not connected
  to the GUI or the card reader, and the edge cases are still untested: second `Using` on a
  taken tool (should raise), `Left()` then reuse, `putEquipment()`, and `takeEquipment()` on
  empty stock (should raise).
- Only one AccessPoint ("Workshop door") is used in the GUI.