import tkinter as tk
from tkinter import ttk, messagebox, font
import sqlite3
import hashlib
import os
from datetime import datetime, date
import re

DB_PATH = os.path.join(os.path.dirname(__file__), "hostelhub.db")

# ─────────────────────────── COLORS & STYLE ───────────────────────────
C = {
    "bg":        "#0F1923",
    "sidebar":   "#151F2C",
    "card":      "#1A2535",
    "card2":     "#1E2D40",
    "accent":    "#3B82F6",
    "accent2":   "#60A5FA",
    "success":   "#22C55E",
    "warning":   "#F59E0B",
    "danger":    "#EF4444",
    "text":      "#E2E8F0",
    "text2":     "#94A3B8",
    "text3":     "#64748B",
    "border":    "#2A3A4E",
    "hover":     "#243347",
    "white":     "#FFFFFF",
    "input_bg":  "#0F1923",
}

# ─────────────────────────────── DATABASE ─────────────────────────────
def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            course TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            room_no TEXT,
            join_date TEXT,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS room (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_no TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            occupied INTEGER DEFAULT 0,
            floor TEXT,
            status TEXT DEFAULT 'Available'
        );
        CREATE TABLE IF NOT EXISTS fee (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_date TEXT NOT NULL,
            month TEXT NOT NULL,
            status TEXT DEFAULT 'Paid',
            receipt_no TEXT
        );
        CREATE TABLE IF NOT EXISTS complaint (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            issue TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            resolution TEXT
        );
    """)
    # Default admin
    pw = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO admin (username, password) VALUES (?, ?)", ("admin", pw))
    # Sample rooms
    sample_rooms = [
        ("101", "Single", 1, 0, "1st Floor"),
        ("102", "Single", 1, 0, "1st Floor"),
        ("103", "Double", 2, 0, "1st Floor"),
        ("104", "Double", 2, 0, "1st Floor"),
        ("201", "Triple", 3, 0, "2nd Floor"),
        ("202", "Triple", 3, 0, "2nd Floor"),
        ("203", "Single", 1, 0, "2nd Floor"),
        ("204", "Double", 2, 0, "2nd Floor"),
    ]
    for r in sample_rooms:
        c.execute("INSERT OR IGNORE INTO room (room_no, room_type, capacity, occupied, floor) VALUES (?,?,?,?,?)", r)
    conn.commit()
    conn.close()

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

# ─────────────────────────── WIDGET HELPERS ───────────────────────────
def styled_btn(parent, text, command, color=None, width=None, pady=8):
    bg = color or C["accent"]
    hover = _darken(bg)
    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg, fg=C["white"], activebackground=hover, activeforeground=C["white"],
        font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2",
        bd=0, padx=18, pady=pady
    )
    if width: btn.config(width=width)
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn

def _darken(hex_color):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2],16), int(hex_color[2:4],16), int(hex_color[4:6],16)
    r, g, b = max(0,r-30), max(0,g-30), max(0,b-30)
    return f"#{r:02x}{g:02x}{b:02x}"

def make_entry(parent, placeholder="", show=""):
    frame = tk.Frame(parent, bg=C["card"], bd=0)
    entry = tk.Entry(
        frame, bg=C["input_bg"], fg=C["text"], insertbackground=C["text"],
        relief="flat", font=("Segoe UI", 11), bd=0, show=show
    )
    entry.pack(fill="x", ipady=8, padx=2)
    # bottom border
    tk.Frame(frame, bg=C["border"], height=1).pack(fill="x")

    if placeholder:
        entry.insert(0, placeholder)
        entry.config(fg=C["text3"])
        def on_focus_in(e):
            if entry.get() == placeholder:
                entry.delete(0, "end")
                entry.config(fg=C["text"])
        def on_focus_out(e):
            if not entry.get():
                entry.insert(0, placeholder)
                entry.config(fg=C["text3"])
        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)
    return frame, entry

def make_label(parent, text, size=11, bold=False, color=None):
    w = tk.Label(parent, text=text, bg=parent.cget("bg"),
                 fg=color or C["text2"],
                 font=("Segoe UI", size, "bold" if bold else "normal"))
    return w

def card_frame(parent, **kwargs):
    return tk.Frame(parent, bg=C["card"], relief="flat", **kwargs)

def section_title(parent, text):
    f = tk.Frame(parent, bg=parent.cget("bg"))
    tk.Label(f, text=text, bg=f.cget("bg"), fg=C["text"],
             font=("Segoe UI", 15, "bold")).pack(side="left")
    tk.Frame(f, bg=C["border"], height=2).pack(side="left", fill="x", expand=True, padx=(12,0), pady=10)
    return f

# ─────────────────────────── TREEVIEW STYLE ───────────────────────────
def style_tree(tree, columns):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Custom.Treeview",
        background=C["card2"], foreground=C["text"], rowheight=32,
        fieldbackground=C["card2"], borderwidth=0,
        font=("Segoe UI", 10))
    style.configure("Custom.Treeview.Heading",
        background=C["card"], foreground=C["accent2"],
        font=("Segoe UI", 10, "bold"), borderwidth=0, relief="flat")
    style.map("Custom.Treeview",
        background=[("selected", C["accent"])],
        foreground=[("selected", C["white"])])
    tree.configure(style="Custom.Treeview", show="headings")
    for col in columns:
        tree.heading(col, text=col)
    return tree

# ══════════════════════════════════════════════════════════════════════
#                         LOGIN SCREEN
# ══════════════════════════════════════════════════════════════════════
class LoginScreen(tk.Frame):
    def __init__(self, master, on_login):
        super().__init__(master, bg=C["bg"])
        self.on_login = on_login
        self._build()

    def _build(self):
        self.pack(fill="both", expand=True)
        # Left decorative panel
        left = tk.Frame(self, bg=C["accent"], width=420)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Label(left, text="🏢", bg=C["accent"], font=("Segoe UI", 64)).place(relx=0.5, rely=0.38, anchor="center")
        tk.Label(left, text="HostelHub", bg=C["accent"], fg=C["white"],
                 font=("Segoe UI", 30, "bold")).place(relx=0.5, rely=0.52, anchor="center")
        tk.Label(left, text="Smart Hostel Management System", bg=C["accent"], fg="#BFDBFE",
                 font=("Segoe UI", 12)).place(relx=0.5, rely=0.59, anchor="center")

        # Right login panel
        right = tk.Frame(self, bg=C["bg"])
        right.pack(side="right", fill="both", expand=True)

        box = tk.Frame(right, bg=C["bg"])
        box.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(box, text="Welcome Back", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 24, "bold")).pack(anchor="w", pady=(0,4))
        tk.Label(box, text="Sign in to your account", bg=C["bg"], fg=C["text2"],
                 font=("Segoe UI", 11)).pack(anchor="w", pady=(0,28))

        # Role selector
        tk.Label(box, text="LOGIN AS", bg=C["bg"], fg=C["text3"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        role_frame = tk.Frame(box, bg=C["bg"])
        role_frame.pack(anchor="w", pady=(6,20), fill="x")
        self.role = tk.StringVar(value="Admin")
        for r in ("Admin", "Student"):
            rb = tk.Radiobutton(role_frame, text=r, variable=self.role, value=r,
                bg=C["bg"], fg=C["text"], selectcolor=C["bg"],
                activebackground=C["bg"], activeforeground=C["accent"],
                font=("Segoe UI", 11), cursor="hand2",
                indicatoron=0, relief="flat", padx=16, pady=6,
                bd=1)
            rb.pack(side="left", padx=(0,8))
        self.role.trace_add("write", lambda *a: self._update_role_btns(role_frame))
        self._update_role_btns(role_frame)

        tk.Label(box, text="USERNAME", bg=C["bg"], fg=C["text3"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        _, self.user_entry = make_entry(box, "Enter username")
        self.user_entry.master.pack(fill="x", pady=(4,16), ipadx=0)
        self.user_entry.config(width=32)

        tk.Label(box, text="PASSWORD", bg=C["bg"], fg=C["text3"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        _, self.pw_entry = make_entry(box, "Enter password", show="●")
        self.pw_entry.master.pack(fill="x", pady=(4,28), ipadx=0)
        self.pw_entry.config(width=32)

        self.err_lbl = tk.Label(box, text="", bg=C["bg"], fg=C["danger"], font=("Segoe UI", 10))
        self.err_lbl.pack(anchor="w", pady=(0,8))

        btn = styled_btn(box, "  Sign In  →", self._login, width=32, pady=10)
        btn.pack(fill="x")

        tk.Label(box, text="Default: admin / admin123  |  Student ID / hostel123",
                 bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9)).pack(pady=(16,0))

        self.pw_entry.bind("<Return>", lambda e: self._login())

    def _update_role_btns(self, frame):
        val = self.role.get()
        for child in frame.winfo_children():
            is_sel = child.cget("text") == val
            child.config(
                bg=C["accent"] if is_sel else C["card"],
                fg=C["white"] if is_sel else C["text2"],
                relief="flat"
            )

    def _login(self):
        user = self.user_entry.get().strip()
        pw = self.pw_entry.get().strip()
        role = self.role.get()
        if not user or not pw or user in ("Enter username",) or pw in ("Enter password",):
            self.err_lbl.config(text="⚠  Please fill in all fields.")
            return
        conn = get_conn()
        c = conn.cursor()
        if role == "Admin":
            c.execute("SELECT * FROM admin WHERE username=? AND password=?", (user, hash_pw(pw)))
            row = c.fetchone()
            conn.close()
            if row:
                self.on_login("admin", user)
            else:
                self.err_lbl.config(text="✗  Invalid admin credentials.")
        else:
            c.execute("SELECT * FROM student WHERE student_id=? AND password=?", (user, hash_pw(pw)))
            row = c.fetchone()
            conn.close()
            if row:
                self.on_login("student", user)
            else:
                self.err_lbl.config(text="✗  Invalid Student ID or password.")

# ══════════════════════════════════════════════════════════════════════
#                       MAIN APP SHELL
# ══════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HostelHub – Smart Hostel Management")
        self.geometry("1280x780")
        self.minsize(1100, 700)
        self.configure(bg=C["bg"])
        init_db()
        self._show_login()

    def _show_login(self):
        for w in self.winfo_children(): w.destroy()
        LoginScreen(self, self._on_login)

    def _on_login(self, role, user_id):
        for w in self.winfo_children(): w.destroy()
        if role == "admin":
            AdminDashboard(self, user_id, self._show_login)
        else:
            StudentDashboard(self, user_id, self._show_login)

# ══════════════════════════════════════════════════════════════════════
#                      SIDEBAR NAVIGATION
# ══════════════════════════════════════════════════════════════════════
class Sidebar(tk.Frame):
    def __init__(self, parent, title, nav_items, on_select, on_logout):
        super().__init__(parent, bg=C["sidebar"], width=220)
        self.pack_propagate(False)
        self.pack(side="left", fill="y")
        self.buttons = {}
        self._build(title, nav_items, on_select, on_logout)

    def _build(self, title, nav_items, on_select, on_logout):
        # Logo
        logo = tk.Frame(self, bg=C["sidebar"])
        logo.pack(fill="x", pady=(20,24), padx=16)
        tk.Label(logo, text="🏢 HostelHub", bg=C["sidebar"], fg=C["white"],
                 font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(logo, text=title, bg=C["sidebar"], fg=C["accent2"],
                 font=("Segoe UI", 9)).pack(anchor="w")

        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=16, pady=(0,12))

        self.selected = tk.StringVar()

        for icon, label in nav_items:
            f = tk.Frame(self, bg=C["sidebar"], cursor="hand2")
            f.pack(fill="x", padx=8, pady=2)
            indicator = tk.Frame(f, bg=C["sidebar"], width=4)
            indicator.pack(side="left", fill="y")
            inner = tk.Frame(f, bg=C["sidebar"])
            inner.pack(side="left", fill="x", expand=True, padx=8, pady=8)
            tk.Label(inner, text=f"{icon}  {label}", bg=C["sidebar"], fg=C["text2"],
                     font=("Segoe UI", 11), anchor="w").pack(fill="x")

            def make_cmd(lbl=label, frame=f, ind=indicator, inner_=inner):
                def cmd():
                    self._deselect_all()
                    self.selected.set(lbl)
                    frame.config(bg=C["hover"])
                    ind.config(bg=C["accent"])
                    inner_.config(bg=C["hover"])
                    for w in inner_.winfo_children(): w.config(bg=C["hover"])
                    on_select(lbl)
                return cmd

            cb = make_cmd()
            f.bind("<Button-1>", lambda e, c=cb: c())
            for child in f.winfo_children():
                child.bind("<Button-1>", lambda e, c=cb: c())
                for gc in child.winfo_children():
                    gc.bind("<Button-1>", lambda e, c=cb: c())

            self.buttons[label] = (f, indicator, inner)

        # Logout at bottom
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=16, pady=(16,8), side="bottom")
        logout_f = tk.Frame(self, bg=C["sidebar"], cursor="hand2")
        logout_f.pack(fill="x", padx=8, side="bottom")
        tk.Label(logout_f, text="⎋  Logout", bg=C["sidebar"], fg=C["danger"],
                 font=("Segoe UI", 11), anchor="w").pack(fill="x", padx=12, pady=10)
        logout_f.bind("<Button-1>", lambda e: on_logout())
        for c in logout_f.winfo_children():
            c.bind("<Button-1>", lambda e: on_logout())

    def _deselect_all(self):
        for label, (f, ind, inner) in self.buttons.items():
            f.config(bg=C["sidebar"])
            ind.config(bg=C["sidebar"])
            inner.config(bg=C["sidebar"])
            for w in inner.winfo_children(): w.config(bg=C["sidebar"])

    def select(self, label):
        for lbl, (f, ind, inner) in self.buttons.items():
            if lbl == label:
                f.config(bg=C["hover"])
                ind.config(bg=C["accent"])
                inner.config(bg=C["hover"])
                for w in inner.winfo_children(): w.config(bg=C["hover"], fg=C["text"])

# ══════════════════════════════════════════════════════════════════════
#                      ADMIN DASHBOARD
# ══════════════════════════════════════════════════════════════════════
class AdminDashboard(tk.Frame):
    def __init__(self, master, admin_user, on_logout):
        super().__init__(master, bg=C["bg"])
        self.pack(fill="both", expand=True)
        self.admin_user = admin_user
        self.on_logout = on_logout
        self.content = None

        nav = [
            ("📊", "Dashboard"),
            ("👥", "Students"),
            ("🛏", "Rooms"),
            ("💰", "Fees"),
            ("📢", "Complaints"),
            ("📋", "Reports"),
        ]
        self.sidebar = Sidebar(self, f"Admin: {admin_user}", nav, self._navigate, on_logout)
        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="right", fill="both", expand=True)
        self._navigate("Dashboard")
        self.sidebar.select("Dashboard")

    def _navigate(self, page):
        if self.content:
            self.content.destroy()
        self.content = tk.Frame(self.main, bg=C["bg"])
        self.content.pack(fill="both", expand=True)
        pages = {
            "Dashboard":  AdminHome,
            "Students":   StudentsPage,
            "Rooms":      RoomsPage,
            "Fees":       FeesPage,
            "Complaints": ComplaintsPage,
            "Reports":    ReportsPage,
        }
        cls = pages.get(page, AdminHome)
        cls(self.content).pack(fill="both", expand=True)

# ──────────────────────────── ADMIN HOME ──────────────────────────────
class AdminHome(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self._build()

    def _build(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM student"); students = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM room"); rooms = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM room WHERE status='Available'"); avail = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM complaint WHERE status='Pending'"); pending = c.fetchone()[0]
        c.execute("SELECT COALESCE(SUM(amount),0) FROM fee WHERE strftime('%m',payment_date)=strftime('%m','now')"); income = c.fetchone()[0]
        conn.close()

        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=28, pady=(24,0))
        tk.Label(header, text="Dashboard", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Label(header, text=datetime.now().strftime("%A, %d %B %Y"),
                 bg=C["bg"], fg=C["text3"], font=("Segoe UI", 11)).pack(side="right", pady=4)

        # Stats cards
        stats = tk.Frame(self, bg=C["bg"])
        stats.pack(fill="x", padx=28, pady=16)
        data = [
            ("Total Students", students, "👥", C["accent"]),
            ("Total Rooms",    rooms,    "🛏", "#8B5CF6"),
            ("Available Rooms",avail,    "✅", C["success"]),
            ("Pending Issues", pending,  "📢", C["warning"]),
            ("Income (Month)", f"₹{income:,.0f}", "💰", "#EC4899"),
        ]
        for title, val, icon, color in data:
            self._stat_card(stats, title, str(val), icon, color)

        # Recent activity area
        mid = tk.Frame(self, bg=C["bg"])
        mid.pack(fill="both", expand=True, padx=28, pady=(0,16))

        # Recent students
        left = tk.Frame(mid, bg=C["card"], padx=16, pady=16)
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        tk.Label(left, text="Recent Students", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0,10))
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT student_id, name, course, room_no FROM student ORDER BY id DESC LIMIT 6")
        rows = c.fetchall(); conn.close()
        cols = ("ID", "Name", "Course", "Room")
        tree = ttk.Treeview(left, columns=cols, height=6)
        style_tree(tree, cols)
        for col, w in zip(cols, [90,160,120,60]): tree.column(col, width=w, anchor="w")
        for row in rows: tree.insert("", "end", values=row)
        tree.pack(fill="both", expand=True)

        # Pending complaints
        right = tk.Frame(mid, bg=C["card"], padx=16, pady=16, width=300)
        right.pack(side="right", fill="both", padx=(8,0))
        right.pack_propagate(False)
        tk.Label(right, text="Pending Complaints", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0,10))
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT student_id, issue, date FROM complaint WHERE status='Pending' ORDER BY id DESC LIMIT 5")
        rows = c.fetchall(); conn.close()
        for sid, issue, dt in rows:
            row_f = tk.Frame(right, bg=C["card2"])
            row_f.pack(fill="x", pady=3)
            tk.Label(row_f, text=f"🔴  {sid}", bg=C["card2"], fg=C["accent2"],
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=8, pady=(5,0))
            tk.Label(row_f, text=issue, bg=C["card2"], fg=C["text"],
                     font=("Segoe UI", 10)).pack(anchor="w", padx=8)
            tk.Label(row_f, text=dt, bg=C["card2"], fg=C["text3"],
                     font=("Segoe UI", 8)).pack(anchor="w", padx=8, pady=(0,5))
        if not rows:
            tk.Label(right, text="✅  No pending complaints", bg=C["card"], fg=C["success"],
                     font=("Segoe UI", 11)).pack(pady=20)

    def _stat_card(self, parent, title, value, icon, color):
        card = tk.Frame(parent, bg=C["card"], padx=16, pady=16)
        card.pack(side="left", fill="both", expand=True, padx=(0,10))
        top = tk.Frame(card, bg=C["card"])
        top.pack(fill="x")
        tk.Label(top, text=icon, bg=C["card"], font=("Segoe UI", 22)).pack(side="left")
        tk.Label(top, text=value, bg=C["card"], fg=color,
                 font=("Segoe UI", 22, "bold")).pack(side="right")
        tk.Label(card, text=title, bg=C["card"], fg=C["text2"],
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(6,0))
        tk.Frame(card, bg=color, height=3).pack(fill="x", pady=(10,0))

# ──────────────────────────── STUDENTS PAGE ───────────────────────────
class StudentsPage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self.selected_id = None
        self._build()

    def _build(self):
        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=24, pady=(20,0))
        tk.Label(header, text="Student Management", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        styled_btn(header, "+ Add Student", self._add_dialog).pack(side="right")

        # Search bar
        sf = tk.Frame(self, bg=C["bg"])
        sf.pack(fill="x", padx=24, pady=10)
        _, self.search_entry = make_entry(sf, "🔍  Search by name or ID...")
        self.search_entry.master.pack(side="left", fill="x", expand=True, ipadx=0)
        self.search_entry.config(width=40)
        self.search_entry.bind("<KeyRelease>", lambda e: self._load())
        styled_btn(sf, "Search", self._load).pack(side="left", padx=(8,0))

        # Table
        cols = ("ID", "Name", "Course", "Phone", "Email", "Room No", "Joined")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=(0,16))
        self.tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(self.tree, cols)
        widths = [90,160,120,100,160,70,90]
        for col, w in zip(cols, widths): self.tree.column(col, width=w, anchor="w")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, padx=1, pady=1)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Action buttons
        act = tk.Frame(self, bg=C["bg"])
        act.pack(fill="x", padx=24, pady=(0,16))
        styled_btn(act, "✏  Edit", self._edit_dialog, color=C["warning"]).pack(side="left", padx=(0,8))
        styled_btn(act, "🗑  Delete", self._delete, color=C["danger"]).pack(side="left")
        self.info_lbl = tk.Label(act, text="", bg=C["bg"], fg=C["text3"], font=("Segoe UI", 10))
        self.info_lbl.pack(side="right")
        self._load()

    def _load(self):
        q = self.search_entry.get().strip()
        if q in ("", "🔍  Search by name or ID..."): q = ""
        for row in self.tree.get_children(): self.tree.delete(row)
        conn = get_conn(); c = conn.cursor()
        if q:
            c.execute("SELECT student_id,name,course,phone,email,room_no,join_date FROM student WHERE name LIKE ? OR student_id LIKE ?", (f"%{q}%",f"%{q}%"))
        else:
            c.execute("SELECT student_id,name,course,phone,email,room_no,join_date FROM student")
        for i, row in enumerate(c.fetchall()):
            tag = "even" if i%2==0 else "odd"
            self.tree.insert("", "end", values=row, tags=(tag,))
        self.tree.tag_configure("even", background=C["card2"])
        self.tree.tag_configure("odd", background=C["card"])
        count = len(self.tree.get_children())
        self.info_lbl.config(text=f"{count} student(s)")
        conn.close()

    def _on_select(self, e):
        sel = self.tree.selection()
        self.selected_id = self.tree.item(sel[0])["values"][0] if sel else None

    def _add_dialog(self): StudentDialog(self, None, self._load)
    def _edit_dialog(self):
        if not self.selected_id: messagebox.showinfo("Select", "Please select a student first."); return
        StudentDialog(self, self.selected_id, self._load)

    def _delete(self):
        if not self.selected_id: messagebox.showinfo("Select", "Please select a student first."); return
        if messagebox.askyesno("Confirm", f"Delete student {self.selected_id}?"):
            conn = get_conn(); c = conn.cursor()
            # Free up room
            c.execute("SELECT room_no FROM student WHERE student_id=?", (self.selected_id,))
            row = c.fetchone()
            if row and row[0]:
                c.execute("UPDATE room SET occupied=MAX(0,occupied-1) WHERE room_no=?", (row[0],))
                c.execute("UPDATE room SET status=CASE WHEN occupied<capacity THEN 'Available' ELSE 'Full' END WHERE room_no=?", (row[0],))
            c.execute("DELETE FROM student WHERE student_id=?", (self.selected_id,))
            conn.commit(); conn.close()
            self.selected_id = None
            self._load()

class StudentDialog(tk.Toplevel):
    def __init__(self, parent, student_id, on_save):
        super().__init__(parent)
        self.student_id = student_id
        self.on_save = on_save
        self.title("Edit Student" if student_id else "Add Student")
        self.geometry("480x560")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self.grab_set()
        self._build()
        if student_id: self._prefill()

    def _build(self):
        tk.Label(self, text="Edit Student" if self.student_id else "Add Student",
                 bg=C["bg"], fg=C["text"], font=("Segoe UI", 15, "bold")).pack(pady=(20,16), padx=24, anchor="w")
        f = tk.Frame(self, bg=C["bg"])
        f.pack(fill="both", expand=True, padx=24)
        fields = [("Student ID *", "sid"), ("Full Name *", "name"), ("Course *", "course"),
                  ("Phone *", "phone"), ("Email", "email"), ("Password *", "password")]
        self.entries = {}
        for label, key in fields:
            tk.Label(f, text=label, bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8,0))
            _, e = make_entry(f, show="●" if key == "password" else "")
            e.master.pack(fill="x", pady=(2,0))
            self.entries[key] = e

        tk.Label(f, text="Room No", bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8,0))
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT room_no FROM room WHERE status='Available' OR status='Partial'")
        rooms = [""] + [r[0] for r in c.fetchall()]
        if self.student_id:
            c.execute("SELECT room_no FROM student WHERE student_id=?", (self.student_id,))
            cur = c.fetchone()
            if cur and cur[0] and cur[0] not in rooms: rooms.append(cur[0])
        conn.close()
        self.room_var = tk.StringVar()
        cb = ttk.Combobox(f, values=rooms, textvariable=self.room_var, state="readonly",
                          font=("Segoe UI", 10))
        cb.pack(fill="x", pady=(2,0))

        btn_f = tk.Frame(self, bg=C["bg"])
        btn_f.pack(fill="x", padx=24, pady=(16,20))
        styled_btn(btn_f, "Save", self._save).pack(side="right", padx=(8,0))
        styled_btn(btn_f, "Cancel", self.destroy, color=C["card"]).pack(side="right")

    def _prefill(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT student_id,name,course,phone,email,room_no FROM student WHERE student_id=?", (self.student_id,))
        row = c.fetchone(); conn.close()
        if not row: return
        for key, val in zip(["sid","name","course","phone","email"], row[:5]):
            self.entries[key].delete(0,"end"); self.entries[key].insert(0, val or "")
        self.room_var.set(row[5] or "")
        self.entries["sid"].config(state="disabled")

    def _save(self):
        vals = {k: e.get().strip() for k, e in self.entries.items()}
        room = self.room_var.get()
        for key in ["name","course","phone"]:
            if not vals[key]:
                messagebox.showerror("Error", f"{key.title()} is required."); return
        if not self.student_id and not vals["sid"]:
            messagebox.showerror("Error", "Student ID is required."); return
        conn = get_conn(); c = conn.cursor()
        try:
            if self.student_id:
                upd = "UPDATE student SET name=?,course=?,phone=?,email=?,room_no=?"
                params = [vals["name"],vals["course"],vals["phone"],vals["email"],room]
                if vals["password"]:
                    upd += ",password=?"
                    params.append(hash_pw(vals["password"]))
                upd += " WHERE student_id=?"
                params.append(self.student_id)
                # Update room occupancy
                c.execute("SELECT room_no FROM student WHERE student_id=?", (self.student_id,))
                old_room = c.fetchone()
                if old_room and old_room[0] != room:
                    if old_room[0]:
                        c.execute("UPDATE room SET occupied=MAX(0,occupied-1) WHERE room_no=?", (old_room[0],))
                    if room:
                        c.execute("UPDATE room SET occupied=occupied+1 WHERE room_no=?", (room,))
                c.execute(upd, params)
            else:
                if not vals["password"]:
                    messagebox.showerror("Error", "Password is required."); conn.close(); return
                c.execute("INSERT INTO student (student_id,name,course,phone,email,room_no,join_date,password) VALUES (?,?,?,?,?,?,?,?)",
                    (vals["sid"],vals["name"],vals["course"],vals["phone"],vals["email"],room,
                     date.today().isoformat(), hash_pw(vals["password"])))
                if room:
                    c.execute("UPDATE room SET occupied=occupied+1 WHERE room_no=?", (room,))
            # Refresh room status
            if room:
                c.execute("UPDATE room SET status=CASE WHEN occupied>=capacity THEN 'Full' ELSE 'Available' END WHERE room_no=?", (room,))
            conn.commit()
            self.on_save()
            self.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Student ID already exists.")
        finally:
            conn.close()

# ──────────────────────────── ROOMS PAGE ──────────────────────────────
class RoomsPage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self.selected_id = None
        self._build()

    def _build(self):
        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=24, pady=(20,0))
        tk.Label(header, text="Room Management", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        styled_btn(header, "+ Add Room", self._add_dialog).pack(side="right")

        cols = ("Room No","Type","Capacity","Occupied","Floor","Status")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=12)
        self.tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(self.tree, cols)
        widths = [80,100,80,80,100,100]
        for col, w in zip(cols, widths): self.tree.column(col, width=w, anchor="center")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, padx=1, pady=1)
        self.tree.bind("<<TreeviewSelect>>", lambda e: setattr(self, "selected_id", self.tree.item(self.tree.selection()[0])["values"][0] if self.tree.selection() else None))

        act = tk.Frame(self, bg=C["bg"])
        act.pack(fill="x", padx=24, pady=(0,16))
        styled_btn(act, "✏  Edit", self._edit_dialog, color=C["warning"]).pack(side="left", padx=(0,8))
        styled_btn(act, "🗑  Delete", self._delete, color=C["danger"]).pack(side="left")
        self._load()

    def _load(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT room_no,room_type,capacity,occupied,floor,status FROM room")
        for i, row in enumerate(c.fetchall()):
            tag = "full" if row[5]=="Full" else ("avail" if row[5]=="Available" else "even")
            self.tree.insert("", "end", values=row, tags=(tag,))
        self.tree.tag_configure("full", foreground=C["danger"])
        self.tree.tag_configure("avail", foreground=C["success"])
        conn.close()

    def _add_dialog(self): RoomDialog(self, None, self._load)
    def _edit_dialog(self):
        if not self.selected_id: messagebox.showinfo("Select","Select a room first."); return
        RoomDialog(self, self.selected_id, self._load)
    def _delete(self):
        if not self.selected_id: messagebox.showinfo("Select","Select a room first."); return
        if messagebox.askyesno("Confirm", f"Delete room {self.selected_id}?"):
            conn = get_conn(); c = conn.cursor()
            c.execute("DELETE FROM room WHERE room_no=?", (self.selected_id,))
            conn.commit(); conn.close(); self._load()

class RoomDialog(tk.Toplevel):
    def __init__(self, parent, room_no, on_save):
        super().__init__(parent)
        self.room_no = room_no; self.on_save = on_save
        self.title("Edit Room" if room_no else "Add Room")
        self.geometry("380x360"); self.configure(bg=C["bg"]); self.resizable(False, False); self.grab_set()
        self._build()
        if room_no: self._prefill()

    def _build(self):
        tk.Label(self, text="Room Details", bg=C["bg"], fg=C["text"], font=("Segoe UI", 14, "bold")).pack(pady=(20,12), padx=20, anchor="w")
        f = tk.Frame(self, bg=C["bg"]); f.pack(fill="both", expand=True, padx=20)
        self.entries = {}
        for label, key in [("Room No *","rno"),("Floor","floor")]:
            tk.Label(f, text=label, bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8,0))
            _, e = make_entry(f); e.master.pack(fill="x", pady=(2,0)); self.entries[key] = e
        tk.Label(f, text="Room Type", bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8,0))
        self.type_var = tk.StringVar(value="Single")
        ttk.Combobox(f, values=["Single","Double","Triple"], textvariable=self.type_var, state="readonly", font=("Segoe UI",10)).pack(fill="x", pady=(2,0))
        tk.Label(f, text="Capacity", bg=C["bg"], fg=C["text3"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8,0))
        self.cap_var = tk.IntVar(value=1)
        ttk.Spinbox(f, from_=1, to=6, textvariable=self.cap_var, font=("Segoe UI",10)).pack(fill="x", pady=(2,0))
        btn_f = tk.Frame(self, bg=C["bg"]); btn_f.pack(fill="x", padx=20, pady=(16,20))
        styled_btn(btn_f, "Save", self._save).pack(side="right", padx=(8,0))
        styled_btn(btn_f, "Cancel", self.destroy, color=C["card"]).pack(side="right")

    def _prefill(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT room_no,room_type,capacity,floor FROM room WHERE room_no=?", (self.room_no,))
        row = c.fetchone(); conn.close()
        if not row: return
        self.entries["rno"].insert(0, row[0]); self.entries["rno"].config(state="disabled")
        self.type_var.set(row[1]); self.cap_var.set(row[2])
        self.entries["floor"].insert(0, row[3] or "")

    def _save(self):
        rno = self.entries["rno"].get().strip()
        floor = self.entries["floor"].get().strip()
        rtype = self.type_var.get(); cap = self.cap_var.get()
        if not rno: messagebox.showerror("Error","Room No is required."); return
        conn = get_conn(); c = conn.cursor()
        try:
            if self.room_no:
                c.execute("UPDATE room SET room_type=?,capacity=?,floor=? WHERE room_no=?", (rtype,cap,floor,self.room_no))
            else:
                c.execute("INSERT INTO room (room_no,room_type,capacity,floor) VALUES (?,?,?,?)", (rno,rtype,cap,floor))
            conn.commit(); self.on_save(); self.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error","Room No already exists.")
        finally:
            conn.close()

# ───────────────────────────── FEES PAGE ──────────────────────────────
class FeesPage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self._build()

    def _build(self):
        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=24, pady=(20,0))
        tk.Label(header, text="Fee Management", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        styled_btn(header, "+ Record Payment", self._add_dialog).pack(side="right")

        cols = ("ID","Student ID","Amount (₹)","Month","Date","Status","Receipt No")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=12)
        self.tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(self.tree, cols)
        widths = [40,100,90,100,100,80,100]
        for col, w in zip(cols, widths): self.tree.column(col, width=w, anchor="center")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.tree.pack(fill="both", expand=True, padx=1, pady=1)

        sum_f = tk.Frame(self, bg=C["card"])
        sum_f.pack(fill="x", padx=24, pady=(0,16))
        self.sum_lbl = tk.Label(sum_f, text="", bg=C["card"], fg=C["accent2"], font=("Segoe UI", 11, "bold"))
        self.sum_lbl.pack(padx=16, pady=10, anchor="w")
        self._load()

    def _load(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id,student_id,amount,month,payment_date,status,receipt_no FROM fee ORDER BY id DESC")
        total = 0
        for i, row in enumerate(c.fetchall()):
            self.tree.insert("","end",values=row,tags=("even" if i%2==0 else "odd",))
            total += row[2]
        self.tree.tag_configure("even", background=C["card2"])
        self.tree.tag_configure("odd", background=C["card"])
        self.sum_lbl.config(text=f"Total Collected: ₹{total:,.2f}")
        conn.close()

    def _add_dialog(self): FeeDialog(self, self._load)

class FeeDialog(tk.Toplevel):
    def __init__(self, parent, on_save):
        super().__init__(parent); self.on_save = on_save
        self.title("Record Fee Payment"); self.geometry("400x380")
        self.configure(bg=C["bg"]); self.resizable(False,False); self.grab_set(); self._build()

    def _build(self):
        tk.Label(self, text="Record Payment", bg=C["bg"], fg=C["text"], font=("Segoe UI",14,"bold")).pack(pady=(20,12),padx=20,anchor="w")
        f = tk.Frame(self, bg=C["bg"]); f.pack(fill="both", expand=True, padx=20)
        self.entries = {}
        for lbl, key in [("Student ID *","sid"),("Amount (₹) *","amount"),("Month (e.g. June 2024) *","month")]:
            tk.Label(f, text=lbl, bg=C["bg"], fg=C["text3"], font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(8,0))
            _, e = make_entry(f); e.master.pack(fill="x",pady=(2,0)); self.entries[key] = e
        receipt = f"REC{datetime.now().strftime('%Y%m%d%H%M%S')}"
        tk.Label(f, text="Receipt No", bg=C["bg"], fg=C["text3"], font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(8,0))
        _, re = make_entry(f); re.insert(0, receipt); re.master.pack(fill="x",pady=(2,0)); self.entries["receipt"] = re
        btn_f = tk.Frame(self, bg=C["bg"]); btn_f.pack(fill="x",padx=20,pady=(16,20))
        styled_btn(btn_f,"Save",self._save).pack(side="right",padx=(8,0))
        styled_btn(btn_f,"Cancel",self.destroy,color=C["card"]).pack(side="right")

    def _save(self):
        sid = self.entries["sid"].get().strip()
        amt_str = self.entries["amount"].get().strip()
        month = self.entries["month"].get().strip()
        receipt = self.entries["receipt"].get().strip()
        if not sid or not amt_str or not month: messagebox.showerror("Error","Fill all required fields."); return
        try: amt = float(amt_str)
        except: messagebox.showerror("Error","Amount must be a number."); return
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id FROM student WHERE student_id=?", (sid,))
        if not c.fetchone(): messagebox.showerror("Error","Student ID not found."); conn.close(); return
        c.execute("INSERT INTO fee (student_id,amount,payment_date,month,receipt_no) VALUES (?,?,?,?,?)",
                  (sid, amt, date.today().isoformat(), month, receipt))
        conn.commit(); conn.close(); self.on_save(); self.destroy()

# ────────────────────────── COMPLAINTS PAGE ───────────────────────────
class ComplaintsPage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self.selected_id = None
        self._build()

    def _build(self):
        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=24, pady=(20,0))
        tk.Label(header, text="Complaints", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 18, "bold")).pack(side="left")

        filter_f = tk.Frame(self, bg=C["bg"])
        filter_f.pack(fill="x", padx=24, pady=8)
        tk.Label(filter_f, text="Filter:", bg=C["bg"], fg=C["text2"], font=("Segoe UI",10)).pack(side="left")
        self.filter_var = tk.StringVar(value="All")
        for val in ["All","Pending","Solved"]:
            rb = tk.Radiobutton(filter_f, text=val, variable=self.filter_var, value=val,
                bg=C["bg"], fg=C["text2"], selectcolor=C["bg"], activebackground=C["bg"],
                font=("Segoe UI",10), cursor="hand2", command=self._load)
            rb.pack(side="left", padx=8)

        cols = ("ID","Student ID","Issue","Date","Status")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=(0,8))
        self.tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(self.tree, cols)
        widths = [40, 100, 260, 100, 80]
        for col, w in zip(cols, widths): self.tree.column(col, width=w, anchor="w")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.tree.pack(fill="both", expand=True, padx=1, pady=1)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        act = tk.Frame(self, bg=C["bg"])
        act.pack(fill="x", padx=24, pady=(0,16))
        styled_btn(act, "✅ Mark Solved", self._mark_solved, color=C["success"]).pack(side="left", padx=(0,8))
        styled_btn(act, "🔄 Reopen", self._reopen, color=C["warning"]).pack(side="left")
        self._load()

    def _load(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        flt = self.filter_var.get()
        conn = get_conn(); c = conn.cursor()
        if flt == "All":
            c.execute("SELECT id,student_id,issue,date,status FROM complaint ORDER BY id DESC")
        else:
            c.execute("SELECT id,student_id,issue,date,status FROM complaint WHERE status=? ORDER BY id DESC", (flt,))
        for i, row in enumerate(c.fetchall()):
            tag = "solved" if row[4]=="Solved" else "pending"
            self.tree.insert("","end",values=row,tags=(tag,))
        self.tree.tag_configure("solved", foreground=C["success"])
        self.tree.tag_configure("pending", foreground=C["warning"])
        conn.close()

    def _on_select(self, e):
        sel = self.tree.selection()
        self.selected_id = self.tree.item(sel[0])["values"][0] if sel else None

    def _mark_solved(self):
        if not self.selected_id: messagebox.showinfo("Select","Select a complaint first."); return
        conn = get_conn(); c = conn.cursor()
        c.execute("UPDATE complaint SET status='Solved' WHERE id=?", (self.selected_id,))
        conn.commit(); conn.close(); self._load()

    def _reopen(self):
        if not self.selected_id: messagebox.showinfo("Select","Select a complaint first."); return
        conn = get_conn(); c = conn.cursor()
        c.execute("UPDATE complaint SET status='Pending' WHERE id=?", (self.selected_id,))
        conn.commit(); conn.close(); self._load()

# ────────────────────────── REPORTS PAGE ──────────────────────────────
class ReportsPage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self._build()

    def _build(self):
        tk.Label(self, text="Reports & Summary", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 18, "bold")).pack(padx=24, pady=(20,12), anchor="w")
        grid = tk.Frame(self, bg=C["bg"])
        grid.pack(fill="both", expand=True, padx=24, pady=(0,16))

        self._report_card(grid, "📊 Occupancy Report", self._occupancy, 0, 0)
        self._report_card(grid, "💰 Fee Summary", self._fee_summary, 0, 1)
        self._report_card(grid, "📢 Complaint Stats", self._complaint_stats, 1, 0)
        self._report_card(grid, "👥 Student List", self._student_list, 1, 1)

        self.output = tk.Text(self, bg=C["card"], fg=C["text"], font=("Consolas", 10),
                              relief="flat", padx=12, pady=12)
        self.output.pack(fill="both", expand=True, padx=24, pady=(0,16))

    def _report_card(self, parent, title, cmd, row, col):
        f = tk.Frame(parent, bg=C["card"], cursor="hand2")
        f.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        parent.grid_rowconfigure(row, weight=1)
        tk.Label(f, text=title, bg=C["card"], fg=C["text"], font=("Segoe UI",11,"bold")).pack(pady=16, padx=16)
        styled_btn(f, "Generate", cmd).pack(pady=(0,16))

    def _put(self, text):
        self.output.config(state="normal")
        self.output.delete("1.0","end")
        self.output.insert("end", text)
        self.output.config(state="disabled")

    def _occupancy(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT room_no,room_type,capacity,occupied,status FROM room")
        rows = c.fetchall(); conn.close()
        lines = ["ROOM OCCUPANCY REPORT\n" + "="*50]
        lines.append(f"{'Room':8} {'Type':10} {'Cap':5} {'Occ':5} {'Status':10}")
        lines.append("-"*50)
        for r in rows:
            lines.append(f"{r[0]:8} {r[1]:10} {r[2]:<5} {r[3]:<5} {r[4]:10}")
        total_cap = sum(r[2] for r in rows)
        total_occ = sum(r[3] for r in rows)
        lines.append("="*50)
        lines.append(f"Total Capacity: {total_cap}  |  Occupied: {total_occ}  |  Available: {total_cap-total_occ}")
        self._put("\n".join(lines))

    def _fee_summary(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT month, SUM(amount), COUNT(*) FROM fee GROUP BY month ORDER BY payment_date DESC")
        rows = c.fetchall(); conn.close()
        lines = ["FEE COLLECTION SUMMARY\n" + "="*50]
        lines.append(f"{'Month':20} {'Amount (₹)':15} {'Payments':10}")
        lines.append("-"*50)
        total = 0
        for month, amt, cnt in rows:
            lines.append(f"{month:20} {amt:15,.2f} {cnt:10}")
            total += amt
        lines.append("="*50)
        lines.append(f"Grand Total: ₹{total:,.2f}")
        self._put("\n".join(lines))

    def _complaint_stats(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT status, COUNT(*) FROM complaint GROUP BY status")
        rows = c.fetchall()
        c.execute("SELECT student_id, COUNT(*) as cnt FROM complaint GROUP BY student_id ORDER BY cnt DESC LIMIT 5")
        top = c.fetchall(); conn.close()
        lines = ["COMPLAINT STATISTICS\n" + "="*40]
        for status, cnt in rows:
            lines.append(f"  {status}: {cnt}")
        lines.append("\nTop Complainants:")
        lines.append("-"*40)
        for sid, cnt in top:
            lines.append(f"  {sid}: {cnt} complaint(s)")
        self._put("\n".join(lines))

    def _student_list(self):
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT student_id, name, course, room_no FROM student ORDER BY name")
        rows = c.fetchall(); conn.close()
        lines = ["STUDENT ROSTER\n" + "="*60]
        lines.append(f"{'ID':12} {'Name':20} {'Course':15} {'Room':6}")
        lines.append("-"*60)
        for row in rows:
            lines.append(f"{row[0]:12} {row[1]:20} {row[2]:15} {row[3] or '-':6}")
        lines.append(f"\nTotal: {len(rows)} students")
        self._put("\n".join(lines))

# ══════════════════════════════════════════════════════════════════════
#                      STUDENT DASHBOARD
# ══════════════════════════════════════════════════════════════════════
class StudentDashboard(tk.Frame):
    def __init__(self, master, student_id, on_logout):
        super().__init__(master, bg=C["bg"])
        self.pack(fill="both", expand=True)
        self.student_id = student_id
        self.on_logout = on_logout
        self.content = None

        nav = [
            ("🏠", "My Dashboard"),
            ("🛏", "My Room"),
            ("💰", "Fee Status"),
            ("📢", "Complaints"),
            ("👤", "My Profile"),
        ]
        self.sidebar = Sidebar(self, f"Student: {student_id}", nav, self._navigate, on_logout)
        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="right", fill="both", expand=True)
        self._navigate("My Dashboard")
        self.sidebar.select("My Dashboard")

    def _navigate(self, page):
        if self.content: self.content.destroy()
        self.content = tk.Frame(self.main, bg=C["bg"])
        self.content.pack(fill="both", expand=True)
        pages = {
            "My Dashboard": StudentHome,
            "My Room":      StudentRoom,
            "Fee Status":   StudentFees,
            "Complaints":   StudentComplaints,
            "My Profile":   StudentProfile,
        }
        cls = pages.get(page, StudentHome)
        cls(self.content, self.student_id).pack(fill="both", expand=True)

def get_student(sid):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT * FROM student WHERE student_id=?", (sid,))
    row = c.fetchone(); conn.close()
    if not row: return None
    keys = ["id","student_id","name","course","phone","email","room_no","join_date","password"]
    return dict(zip(keys, row))

class StudentHome(tk.Frame):
    def __init__(self, parent, sid):
        super().__init__(parent, bg=C["bg"])
        self.sid = sid; self._build()

    def _build(self):
        s = get_student(self.sid)
        if not s: return
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM fee WHERE student_id=?", (self.sid,)); fee_cnt = c.fetchone()[0]
        c.execute("SELECT COALESCE(SUM(amount),0) FROM fee WHERE student_id=?", (self.sid,)); total_paid = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM complaint WHERE student_id=?", (self.sid,)); comp_cnt = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM complaint WHERE student_id=? AND status='Pending'", (self.sid,)); pend = c.fetchone()[0]
        conn.close()

        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=28, pady=(24,0))
        tk.Label(hdr, text=f"Welcome, {s['name'].split()[0]}! 👋", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(hdr, text=f"Student ID: {self.sid}  •  {s['course']}", bg=C["bg"], fg=C["text3"],
                 font=("Segoe UI", 11)).pack(anchor="w", pady=(4,0))

        stats = tk.Frame(self, bg=C["bg"])
        stats.pack(fill="x", padx=28, pady=16)
        for title, val, icon, color in [
            ("Room No",       s['room_no'] or "Not Assigned", "🛏", C["accent"]),
            ("Payments Made", fee_cnt,                        "💰", C["success"]),
            ("Total Paid",    f"₹{total_paid:,.0f}",          "📈", "#8B5CF6"),
            ("Complaints",    comp_cnt,                       "📢", C["warning"]),
            ("Pending Issues",pend,                           "🔴", C["danger"]),
        ]:
            card = tk.Frame(stats, bg=C["card"], padx=14, pady=14)
            card.pack(side="left", fill="both", expand=True, padx=(0,10))
            tk.Label(card, text=icon, bg=C["card"], font=("Segoe UI",20)).pack(anchor="w")
            tk.Label(card, text=str(val), bg=C["card"], fg=color, font=("Segoe UI",18,"bold")).pack(anchor="w")
            tk.Label(card, text=title, bg=C["card"], fg=C["text2"], font=("Segoe UI",9)).pack(anchor="w")

        # Recent fees
        mid = tk.Frame(self, bg=C["bg"])
        mid.pack(fill="both", expand=True, padx=28, pady=(0,16))
        for widget, query, cols, title in [
            ("left", "SELECT amount,month,payment_date,status FROM fee WHERE student_id=? ORDER BY id DESC LIMIT 5",
             ("Amount","Month","Date","Status"), "Recent Payments"),
            ("right", "SELECT issue,date,status FROM complaint WHERE student_id=? ORDER BY id DESC LIMIT 5",
             ("Issue","Date","Status"), "My Complaints"),
        ]:
            f = tk.Frame(mid, bg=C["card"], padx=14, pady=14)
            f.pack(side=widget, fill="both", expand=True, padx=(0,8) if widget=="left" else (8,0))
            tk.Label(f, text=title, bg=C["card"], fg=C["text"], font=("Segoe UI",12,"bold")).pack(anchor="w", pady=(0,8))
            conn = get_conn(); cur = conn.cursor()
            cur.execute(query, (self.sid,)); rows = cur.fetchall(); conn.close()
            tree = ttk.Treeview(f, columns=cols, height=5)
            style_tree(tree, cols)
            tree.pack(fill="both", expand=True)
            for row in rows: tree.insert("","end", values=row)

class StudentRoom(tk.Frame):
    def __init__(self, parent, sid):
        super().__init__(parent, bg=C["bg"])
        self.sid = sid; self._build()

    def _build(self):
        tk.Label(self, text="My Room", bg=C["bg"], fg=C["text"], font=("Segoe UI",18,"bold")).pack(padx=24,pady=(20,12),anchor="w")
        s = get_student(self.sid)
        if not s or not s["room_no"]:
            tk.Label(self, text="🛏  No room assigned yet.\nPlease contact the hostel administrator.",
                     bg=C["bg"], fg=C["text2"], font=("Segoe UI",13)).pack(pady=60)
            return
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT room_no,room_type,capacity,occupied,floor,status FROM room WHERE room_no=?", (s["room_no"],))
        room = c.fetchone()
        c.execute("SELECT student_id,name,course FROM student WHERE room_no=? AND student_id!=?", (s["room_no"],self.sid))
        roommates = c.fetchall(); conn.close()

        card = tk.Frame(self, bg=C["card"], padx=24, pady=24)
        card.pack(fill="x", padx=24, pady=(0,16))
        tk.Label(card, text=f"Room {room[0]}", bg=C["card"], fg=C["accent"], font=("Segoe UI",28,"bold")).pack(anchor="w")
        for label, val in [("Type",room[1]),("Floor",room[4] or "N/A"),("Capacity",room[2]),("Occupied",room[3]),("Status",room[5])]:
            r = tk.Frame(card, bg=C["card"]); r.pack(fill="x",pady=2)
            tk.Label(r, text=label+":", bg=C["card"], fg=C["text2"], font=("Segoe UI",11), width=12, anchor="w").pack(side="left")
            tk.Label(r, text=str(val), bg=C["card"], fg=C["text"], font=("Segoe UI",11,"bold")).pack(side="left")

        if roommates:
            tk.Label(self, text="Roommates", bg=C["bg"], fg=C["text"], font=("Segoe UI",13,"bold")).pack(padx=24,anchor="w",pady=(0,8))
            for rm in roommates:
                rf = tk.Frame(self, bg=C["card"], padx=16, pady=10); rf.pack(fill="x",padx=24,pady=3)
                tk.Label(rf, text=f"👤  {rm[1]}", bg=C["card"], fg=C["text"], font=("Segoe UI",11,"bold")).pack(anchor="w")
                tk.Label(rf, text=f"{rm[0]}  •  {rm[2]}", bg=C["card"], fg=C["text2"], font=("Segoe UI",10)).pack(anchor="w")

class StudentFees(tk.Frame):
    def __init__(self, parent, sid):
        super().__init__(parent, bg=C["bg"])
        self.sid = sid; self._build()

    def _build(self):
        tk.Label(self, text="Fee Status", bg=C["bg"], fg=C["text"], font=("Segoe UI",18,"bold")).pack(padx=24,pady=(20,12),anchor="w")
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id,amount,month,payment_date,status,receipt_no FROM fee WHERE student_id=? ORDER BY id DESC", (self.sid,))
        rows = c.fetchall()
        c.execute("SELECT COALESCE(SUM(amount),0) FROM fee WHERE student_id=?", (self.sid,)); total = c.fetchone()[0]
        conn.close()

        sum_f = tk.Frame(self, bg=C["card"], padx=20, pady=16)
        sum_f.pack(fill="x", padx=24, pady=(0,12))
        tk.Label(sum_f, text=f"Total Paid: ₹{total:,.2f}", bg=C["card"], fg=C["success"],
                 font=("Segoe UI",16,"bold")).pack(anchor="w")
        tk.Label(sum_f, text=f"{len(rows)} payment record(s)", bg=C["card"], fg=C["text2"],
                 font=("Segoe UI",10)).pack(anchor="w")

        cols = ("ID","Amount (₹)","Month","Date","Status","Receipt No")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=(0,16))
        tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(tree, cols)
        widths = [40,90,120,100,80,120]
        for col, w in zip(cols, widths): tree.column(col, width=w, anchor="center")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); tree.pack(fill="both", expand=True, padx=1, pady=1)
        for i, row in enumerate(rows):
            tree.insert("","end", values=row, tags=("even" if i%2==0 else "odd",))
        tree.tag_configure("even", background=C["card2"])
        tree.tag_configure("odd", background=C["card"])

class StudentComplaints(tk.Frame):
    def __init__(self, parent, sid):
        super().__init__(parent, bg=C["bg"])
        self.sid = sid; self._build()

    def _build(self):
        header = tk.Frame(self, bg=C["bg"])
        header.pack(fill="x", padx=24, pady=(20,0))
        tk.Label(header, text="My Complaints", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",18,"bold")).pack(side="left")
        styled_btn(header, "+ Submit Complaint", self._add_dialog).pack(side="right")

        cols = ("ID","Issue","Description","Date","Status")
        tree_f = tk.Frame(self, bg=C["card"])
        tree_f.pack(fill="both", expand=True, padx=24, pady=12)
        self.tree = ttk.Treeview(tree_f, columns=cols)
        style_tree(self.tree, cols)
        widths = [40,160,220,100,80]
        for col, w in zip(cols, widths): self.tree.column(col, width=w, anchor="w")
        sb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.tree.pack(fill="both", expand=True, padx=1, pady=1)
        self._load()

    def _load(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id,issue,description,date,status FROM complaint WHERE student_id=? ORDER BY id DESC", (self.sid,))
        for i, row in enumerate(c.fetchall()):
            tag = "solved" if row[4]=="Solved" else "pending"
            self.tree.insert("","end", values=row, tags=(tag,))
        self.tree.tag_configure("solved", foreground=C["success"])
        self.tree.tag_configure("pending", foreground=C["warning"])
        conn.close()

    def _add_dialog(self): ComplaintDialog(self, self.sid, self._load)

class ComplaintDialog(tk.Toplevel):
    def __init__(self, parent, sid, on_save):
        super().__init__(parent); self.sid = sid; self.on_save = on_save
        self.title("Submit Complaint"); self.geometry("420x360")
        self.configure(bg=C["bg"]); self.resizable(False,False); self.grab_set(); self._build()

    def _build(self):
        tk.Label(self, text="Submit a Complaint", bg=C["bg"], fg=C["text"], font=("Segoe UI",14,"bold")).pack(pady=(20,12),padx=20,anchor="w")
        f = tk.Frame(self, bg=C["bg"]); f.pack(fill="both", expand=True, padx=20)
        tk.Label(f, text="Issue Title *", bg=C["bg"], fg=C["text3"], font=("Segoe UI",9,"bold")).pack(anchor="w", pady=(8,0))
        _, self.issue_e = make_entry(f); self.issue_e.master.pack(fill="x", pady=(2,0))
        tk.Label(f, text="Description", bg=C["bg"], fg=C["text3"], font=("Segoe UI",9,"bold")).pack(anchor="w", pady=(8,0))
        self.desc_e = tk.Text(f, bg=C["input_bg"], fg=C["text"], insertbackground=C["text"],
                              relief="flat", font=("Segoe UI",10), height=5, bd=0)
        self.desc_e.pack(fill="x", pady=(2,0))
        tk.Frame(f, bg=C["border"], height=1).pack(fill="x")
        btn_f = tk.Frame(self, bg=C["bg"]); btn_f.pack(fill="x", padx=20, pady=(16,20))
        styled_btn(btn_f, "Submit", self._save).pack(side="right", padx=(8,0))
        styled_btn(btn_f, "Cancel", self.destroy, color=C["card"]).pack(side="right")

    def _save(self):
        issue = self.issue_e.get().strip()
        desc = self.desc_e.get("1.0","end").strip()
        if not issue: messagebox.showerror("Error","Issue title is required."); return
        conn = get_conn(); c = conn.cursor()
        c.execute("INSERT INTO complaint (student_id,issue,description,date) VALUES (?,?,?,?)",
                  (self.sid, issue, desc, date.today().isoformat()))
        conn.commit(); conn.close(); self.on_save(); self.destroy()

class StudentProfile(tk.Frame):
    def __init__(self, parent, sid):
        super().__init__(parent, bg=C["bg"])
        self.sid = sid; self._build()

    def _build(self):
        tk.Label(self, text="My Profile", bg=C["bg"], fg=C["text"], font=("Segoe UI",18,"bold")).pack(padx=24,pady=(20,12),anchor="w")
        s = get_student(self.sid)
        if not s: return

        card = tk.Frame(self, bg=C["card"], padx=28, pady=28)
        card.pack(fill="x", padx=24, pady=(0,16))
        tk.Label(card, text="👤", bg=C["card"], font=("Segoe UI",40)).pack(anchor="w")
        tk.Label(card, text=s["name"], bg=C["card"], fg=C["text"], font=("Segoe UI",18,"bold")).pack(anchor="w")
        tk.Label(card, text=f"ID: {s['student_id']}  •  {s['course']}", bg=C["card"], fg=C["text2"], font=("Segoe UI",11)).pack(anchor="w", pady=(2,16))
        for label, val in [("Phone",s["phone"]),("Email",s["email"] or "—"),("Room",s["room_no"] or "Not Assigned"),("Joined",s["join_date"] or "—")]:
            r = tk.Frame(card, bg=C["card"]); r.pack(fill="x", pady=3)
            tk.Label(r, text=label+":", bg=C["card"], fg=C["text2"], font=("Segoe UI",11), width=10, anchor="w").pack(side="left")
            tk.Label(r, text=str(val), bg=C["card"], fg=C["text"], font=("Segoe UI",11,"bold")).pack(side="left")

        tk.Label(self, text="Change Password", bg=C["bg"], fg=C["text"], font=("Segoe UI",13,"bold")).pack(padx=24,anchor="w",pady=(0,8))
        pw_card = tk.Frame(self, bg=C["card"], padx=24, pady=20)
        pw_card.pack(fill="x", padx=24)
        self.pw_entries = {}
        for lbl, key in [("Current Password","old"),("New Password","new"),("Confirm Password","confirm")]:
            tk.Label(pw_card, text=lbl, bg=C["card"], fg=C["text3"], font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(6,0))
            _, e = make_entry(pw_card, show="●"); e.master.pack(fill="x", pady=(2,0)); self.pw_entries[key] = e
        styled_btn(pw_card, "Update Password", self._change_pw).pack(anchor="w", pady=(16,0))

    def _change_pw(self):
        old = self.pw_entries["old"].get(); new = self.pw_entries["new"].get(); conf = self.pw_entries["confirm"].get()
        if not old or not new or not conf: messagebox.showerror("Error","Fill all fields."); return
        if new != conf: messagebox.showerror("Error","New passwords do not match."); return
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id FROM student WHERE student_id=? AND password=?", (self.sid, hash_pw(old)))
        if not c.fetchone(): conn.close(); messagebox.showerror("Error","Current password is incorrect."); return
        c.execute("UPDATE student SET password=? WHERE student_id=?", (hash_pw(new), self.sid))
        conn.commit(); conn.close()
        messagebox.showinfo("Success","Password updated successfully!")
        for e in self.pw_entries.values(): e.delete(0,"end")

# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = App()
    app.mainloop()
