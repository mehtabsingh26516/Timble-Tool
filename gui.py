import os
import tkinter as tk
from tkinter import ttk, messagebox
import serial

from AccessController import AccessController
from AccessPoint import AccessPoint
from User import Trainee, CertifiedTechnician, Admin

PORT = "COM15"            # your Arduino port
DATA_FILE = "data.json"   # users and logs are saved here automatically

# Maps the role names shown in the GUI to your classes
ROLES = {"Trainee": Trainee, "Technician": CertifiedTechnician, "Admin": Admin}


class App:
    def __init__(self, root):
        self.root = root
        root.title("RFID Access Control")
        root.geometry("920x540")

        # ---- your existing logic, unchanged ----
        self.controller = AccessController()
        self.door = AccessPoint("Workshop door", 2)   # required level 2
        if os.path.exists(DATA_FILE):
            self.controller.loadData(DATA_FILE)       # reload saved users and logs

        self.pending = None   # trainee's UID while waiting for a supervisor tap
        self.lastUid = ""     # most recently scanned card

        # ---- connect to the Arduino ----
        try:
            self.ser = serial.Serial(PORT, 9600, timeout=0.1)
            statusText = "Reader connected on " + PORT
        except serial.SerialException:
            self.ser = None
            statusText = "Reader NOT connected (check the port, close the Serial Monitor)"

        # ---- status bar ----
        ttk.Label(root, text=statusText, padding=6).pack(fill="x")

        main = ttk.Frame(root, padding=8)
        main.pack(fill="both", expand=True)
        left = ttk.LabelFrame(main, text="Users", padding=8)
        left.pack(side="left", fill="y")
        right = ttk.LabelFrame(main, text="Access log (newest first)", padding=8)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))

        # ---- user list ----
        self.userTable = ttk.Treeview(left, columns=("name", "role"),
                                      show="headings", height=9, selectmode="browse")
        self.userTable.heading("name", text="Name")
        self.userTable.heading("role", text="Role")
        self.userTable.column("name", width=130)
        self.userTable.column("role", width=100)
        self.userTable.pack()

        # ---- change role / remove (works on the selected row) ----
        row = ttk.Frame(left)
        row.pack(fill="x", pady=6)
        self.newRole = tk.StringVar(value="Technician")
        ttk.Combobox(row, textvariable=self.newRole, values=list(ROLES),
                     state="readonly", width=12).pack(side="left")
        ttk.Button(row, text="Change role", command=self.changeRole).pack(side="left", padx=4)
        ttk.Button(left, text="Remove selected user", command=self.removeUser).pack(fill="x")

        # ---- add user ----
        add = ttk.LabelFrame(left, text="Add user", padding=6)
        add.pack(fill="x", pady=(10, 0))
        self.nameVar = tk.StringVar()
        self.uidVar = tk.StringVar()
        self.addRole = tk.StringVar(value="Trainee")
        ttk.Label(add, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(add, textvariable=self.nameVar, width=16).grid(row=0, column=1)
        ttk.Label(add, text="Card UID").grid(row=1, column=0, sticky="w")
        ttk.Entry(add, textvariable=self.uidVar, width=16).grid(row=1, column=1)
        ttk.Label(add, text="Role").grid(row=2, column=0, sticky="w")
        ttk.Combobox(add, textvariable=self.addRole, values=list(ROLES),
                     state="readonly", width=13).grid(row=2, column=1)
        self.lastLabel = tk.StringVar(value="Last scanned: -")
        ttk.Label(add, textvariable=self.lastLabel).grid(row=3, column=0, columnspan=2, sticky="w")
        ttk.Button(add, text="Use last scanned", command=self.useLast).grid(row=4, column=0, pady=4)
        ttk.Button(add, text="Add user", command=self.addUser).grid(row=4, column=1)

        # ---- access log ----
        self.logTable = ttk.Treeview(right, columns=("time", "user", "result", "sup"),
                                     show="headings")
        for col, title, w in (("time", "Time", 150), ("user", "User", 120),
                              ("result", "Result", 80), ("sup", "Supervisor", 110)):
            self.logTable.heading(col, text=title)
            self.logTable.column(col, width=w)
        self.logTable.pack(fill="both", expand=True)

        self.refreshUsers()
        self.refreshLog()
        root.protocol("WM_DELETE_WINDOW", self.onClose)
        self.pollSerial()   # start checking the reader

    # ---------- screen refresh ----------
    def refreshUsers(self):
        self.userTable.delete(*self.userTable.get_children())
        levelNames = {1: "Trainee", 2: "Technician", 3: "Admin"}
        for i, user in enumerate(self.controller.UserList):
            # the row id (iid) is the user's position in UserList
            self.userTable.insert("", "end", iid=str(i),
                                  values=(user.name, levelNames[user.getLevel()]))

    def refreshLog(self):
        self.logTable.delete(*self.logTable.get_children())
        for e in reversed(self.controller.LogList[-200:]):
            self.logTable.insert("", "end", values=(
                e["Time"][:19], e["User"] or "Unknown card", e["Result"], e["Supervisor"] or ""))

    def save(self):
        self.controller.saveData(DATA_FILE)

    # ---------- buttons ----------
    def selectedIndex(self):
        sel = self.userTable.selection()
        if not sel:
            messagebox.showinfo("Select a user", "Click a user in the list first.")
            return None
        return int(sel[0])

    def changeRole(self):
        i = self.selectedIndex()
        if i is None:
            return
        old = self.controller.UserList[i]
        # level is private, so build a new user of the new class with the SAME stored hash
        newClass = ROLES[self.newRole.get()]
        self.controller.UserList[i] = newClass(old.name, old.getCardId(), True)
        self.save()
        self.refreshUsers()

    def removeUser(self):
        i = self.selectedIndex()
        if i is None:
            return
        del self.controller.UserList[i]
        self.save()
        self.refreshUsers()

    def useLast(self):
        self.uidVar.set(self.lastUid)

    def addUser(self):
        name = self.nameVar.get().strip()
        uid = self.uidVar.get().strip().upper()
        if name == "" or uid == "":
            messagebox.showwarning("Missing info", "Enter a name and a card UID.")
            return
        if self.controller.find(uid) is not None:
            messagebox.showwarning("Already registered", "That card already belongs to a user.")
            return
        self.controller.addUser(ROLES[self.addRole.get()](name, uid))
        self.nameVar.set("")
        self.uidVar.set("")
        self.save()
        self.refreshUsers()

    # ---------- card reader ----------
    def pollSerial(self):
        # runs every 100 ms; reads any UID the Arduino has sent
        if self.ser is not None:
            while self.ser.in_waiting:
                line = self.ser.readline().decode(errors="ignore").strip()
                if line.startswith("UID:"):
                    self.handleUid(line[4:])
        self.root.after(100, self.pollSerial)

    def handleUid(self, uid):
        self.lastUid = uid
        self.lastLabel.set("Last scanned: " + uid)

        subject = uid if self.pending is None else self.pending   # who is asking for access
        if self.pending is None:
            result = self.controller.tap(uid, self.door)
            if result == "Waiting":
                self.pending = uid          # next card tapped is the supervisor
        else:
            result = self.controller.tap(self.pending, self.door, uid)
            self.pending = None

        user = self.controller.find(subject)
        name = user.name if user else ""
        if result == "Granted":
            self.ser.write(("G:" + name + "\n").encode())
        elif result == "Waiting":
            self.ser.write(b"W\n")
        else:
            self.ser.write(b"D\n")

        self.save()
        self.refreshLog()

    def onClose(self):
        self.save()
        if self.ser is not None:
            self.ser.close()
        self.root.destroy()


root = tk.Tk()
App(root)
root.mainloop()