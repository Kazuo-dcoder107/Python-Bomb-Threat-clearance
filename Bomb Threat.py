import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import sqlite3
import hashlib
from datetime import datetime, timedelta, timezone
import threading
import sys
from PIL import Image, ImageTk

# ==========================================
# 1. CONFIGURATION & HELPERS
# ==========================================

def get_ph_time():
    """Returns current time in Philippines (UTC+8)"""
    ph_tz = timezone(timedelta(hours=8))
    return datetime.now(ph_tz).strftime("%Y-%m-%d %I:%M:%S %p")

# --- Building Data ---
BUILDINGS = [
     {"name": "CIT Building", "rooms": ([("Classroom", f"Classroom {i+1}") for i in range(12)] + [("Laboratory", f"Laboratory {i+1}") for i in range(4)] + [("Faculty Room", f"Faculty Room {i+1}") for i in range(2)])},
     {"name": "CEAFA Building", "rooms": ([("Classroom", f"Classroom {i+1}") for i in range(14)] + [("Design Lab", f"Design Lab {i+1}") for i in range(4)] + [("Faculty Space", f"Faculty Space {i+1}") for i in range(2)])},
     {"name": "CAFED Building", "rooms": ([("Classroom", f"Classroom {i+1}") for i in range(8)] + [("Lab", f"Lab {i+1}") for i in range(2)] + [("Office", f"Office {i+1}") for i in range(2)])},
     {"name": "CITRANS", "rooms": ([("Classroom", f"Classroom {i+1}") for i in range(6)] + [("Automotive Lab", f"Automotive Lab {i+1}") for i in range(2)])},
     {"name": "Science Building", "rooms": ([("Lecture", f"Lecture {i+1}") for i in range(6)] + [("Lab", f"Lab {i+1}") for i in range(7)])},
     {"name": "Student Center", "rooms": ([("Meeting", f"Meeting {i+1}") for i in range(2)] + [("Activity", f"Activity {i+1}") for i in range(4)])},
     {"name": "University Gym", "rooms": [("Facility", "Bleachers"), ("Facility", "Locker Room"), ("Facility", "Court")]},
     {"name": "Library", "rooms": [("Area", "Study Area"), ("Area", "Archives"), ("Room", "Reading Room")]},
     {"name": "Admin Building", "rooms": ([("Office", f"Office {i+1}") for i in range(6)] + [("Dept", "Finance"), ("Dept", "Registrar")])}
]

# --- Color Palette ---
COLORS = {
    'bg_main': "#2c3e50",
    'bg_card': "#34495e",
    'accent': "#f1c40f",
    'safe': "#2ecc71",
    'danger': "#e74c3c",
    'threat': "#e67e22",
    'text': "#ecf0f1",
    'text_dark': "#95a5a6",
    'btn_hover': "#f39c12"
}

STATUS_LABELS = {
    'safe': 'Safe',
    'under_investigation': 'Under Investigation',
    'threat_confirmed': 'Threat Confirmed',
    'emergency': 'Emergency'
}

# ==========================================
# 2. MAIN SYSTEM CLASS
# ==========================================

class CampusSafeSystem:
    #constructor
    def __init__(self, root):
        self.root = root
        self.root.title("OPLAN CAMPUS SAFE - Command Center")
        self.root.geometry("1300x850")
        self.root.configure(bg=COLORS['bg_main'])
        
        self.db_lock = threading.Lock()
        self.init_database()
        self.setup_styles()
        
        self.current_user = None
        self.active_user_id = None
        self.show_login_screen()

    def get_connection(self):
        return sqlite3.connect('campus_safe_system.db', timeout=20.0, check_same_thread=False)

    def init_database(self):
        try:
            with self.db_lock:
                conn = self.get_connection()
                c = conn.cursor()
                
                c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    username TEXT UNIQUE, 
                    password TEXT, 
                    role TEXT
                )''')
                
                c.execute('''CREATE TABLE IF NOT EXISTS rooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    room_name TEXT, 
                    building TEXT, 
                    category TEXT, 
                    status TEXT DEFAULT 'under_investigation', 
                    last_updated TEXT
                )''')
                
                c.execute('''CREATE TABLE IF NOT EXISTS active_users (id INTEGER PRIMARY KEY, username TEXT, login_time TEXT)''')
                c.execute('''CREATE TABLE IF NOT EXISTS login_history (id INTEGER PRIMARY KEY, username TEXT, action TEXT, timestamp TEXT)''')
                
                try:
                    hashed = hashlib.sha256("admin123".encode()).hexdigest()
                    c.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', ('admin', hashed, 'admin'))
                except sqlite3.IntegrityError: pass

                c.execute('SELECT COUNT(*) FROM rooms')
                if c.fetchone()[0] == 0:
                    for b in BUILDINGS:
                        for r_type, r_name in b["rooms"]:
                            c.execute('INSERT INTO rooms (room_name, building, category, status, last_updated) VALUES (?, ?, ?, ?, ?)',
                                      (r_name, b["name"], r_type, 'under_investigation', get_ph_time()))
                
                conn.commit()
                conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"DB Init failed: {e}")
            sys.exit(1)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook", background=COLORS['bg_main'], borderwidth=0)
        style.configure("TNotebook.Tab", background=COLORS['bg_card'], foreground=COLORS['text'], 
                       padding=[20, 10], font=('Segoe UI', 11, 'bold'))
        style.map("TNotebook.Tab", background=[("selected", COLORS['accent'])], 
                 foreground=[("selected", COLORS['bg_main'])])
        style.configure("Treeview", background=COLORS['bg_card'], foreground=COLORS['text'], 
                       fieldbackground=COLORS['bg_card'], rowheight=30, font=('Segoe UI', 10))
        style.configure("Treeview.Heading", background=COLORS['bg_main'], foreground=COLORS['accent'], 
                       font=('Segoe UI', 11, 'bold'))
        style.map("Treeview", background=[('selected', COLORS['accent'])], foreground=[('selected', 'black')])

    def show_login_screen(self):
        for w in self.root.winfo_children(): w.destroy()

        bg = tk.Frame(self.root, bg=COLORS['bg_main'])
        bg.pack(fill='both', expand=True)

        # LEFT IMAGE SLOT
        left_img_frame = tk.Frame(bg, bg=COLORS['bg_card'], width=200, height=500)
        left_img_frame.place(x=50, y=175)
        tk.Label(left_img_frame, text="🖼️\nLogo/Image", bg=COLORS['bg_card'], 
                 fg=COLORS['text_dark'], font=("Segoe UI", 12)).pack(expand=True)

        # CENTER CARD
        card = tk.Frame(bg, bg=COLORS['bg_card'], bd=1, relief='solid')
        card.place(relx=0.5, rely=0.5, anchor='center', width=450, height=550)

        tk.Label(card, text="🛡️ CAMPUS SAFE", font=("Segoe UI", 24, "bold"), 
                bg=COLORS['bg_card'], fg=COLORS['accent']).pack(pady=(50, 5))
        tk.Label(card, text="Security Access Required", font=("Segoe UI", 12), 
                 bg=COLORS['bg_card'], fg=COLORS['text_dark']).pack(pady=(0, 40))

        tk.Label(card, text="USERNAME", font=("Segoe UI", 10, "bold"), 
                 bg=COLORS['bg_card'], fg=COLORS['text']).pack(anchor='w', padx=50)
        self.entry_user = tk.Entry(card, font=("Segoe UI", 12), bg=COLORS['bg_main'], 
                                   fg='white', insertbackground='white', bd=0)
        self.entry_user.pack(fill='x', padx=50, pady=(5, 20), ipady=8)
        self.entry_user.focus()

        tk.Label(card, text="PASSWORD", font=("Segoe UI", 10, "bold"), 
                 bg=COLORS['bg_card'], fg=COLORS['text']).pack(anchor='w', padx=50)
        self.entry_pass = tk.Entry(card, font=("Segoe UI", 12), bg=COLORS['bg_main'], 
                                   fg='white', insertbackground='white', bd=0, show="●")
        self.entry_pass.pack(fill='x', padx=50, pady=(5, 30), ipady=8)

        tk.Button(card, text="LOGIN ACCESS", font=("Segoe UI", 12, "bold"), 
                 bg=COLORS['accent'], fg='#2c3e50', command=self.login).pack(fill='x', padx=50, ipady=5)
    
        tk.Button(card, text="Register User", font=("Segoe UI", 10), 
                 bg=COLORS['bg_card'], fg=COLORS['text_dark'], bd=0, 
                 command=self.show_register).pack(pady=20)

        # RIGHT IMAGE SLOT
        right_img_frame = tk.Frame(bg, bg=COLORS['bg_card'], width=200, height=500)
        right_img_frame.place(x=1050, y=175)
        tk.Label(right_img_frame, text="🖼️\nLogo/Image", bg=COLORS['bg_card'], 
                 fg=COLORS['text_dark'], font=("Segoe UI", 12)).pack(expand=True)
    
        # SEE PROPONENTS BUTTON (below right image)
        tk.Button(bg, text="👥 See Proponents", font=("Segoe UI", 11, "bold"), 
                 bg=COLORS['accent'], fg='#2c3e50', command=self.show_proponents,
                 cursor="hand2").place(x=1050, y=690, width=200)

        self.root.bind('<Return>', lambda e: self.login())

    def show_register(self):
        for w in self.root.winfo_children(): w.destroy()
        card = tk.Frame(self.root, bg=COLORS['bg_card'])
        card.place(relx=0.5, rely=0.5, anchor='center', width=450, height=600)
        tk.Label(card, text="REGISTER", font=("Segoe UI", 20, "bold"), bg=COLORS['bg_card'], fg=COLORS['accent']).pack(pady=30)
        
        def mk_in(txt, show=None):
            tk.Label(card, text=txt, bg=COLORS['bg_card'], fg='white').pack(anchor='w', padx=50)
            e = tk.Entry(card, bg=COLORS['bg_main'], fg='white', show=show, font=("Segoe UI", 11))
            e.pack(fill='x', padx=50, pady=(0,15), ipady=5)
            return e
            
        u, p, c = mk_in("Username"), mk_in("Password", "●"), mk_in("Confirm", "●")
        tk.Label(card, text="Role", bg=COLORS['bg_card'], fg='white').pack(anchor='w', padx=50)
        rv = tk.StringVar(value="security")
        tk.Radiobutton(card, text="Security", variable=rv, value="security", bg=COLORS['bg_card'], fg='white', selectcolor=COLORS['bg_main']).pack()
        tk.Radiobutton(card, text="Admin", variable=rv, value="admin", bg=COLORS['bg_card'], fg='white', selectcolor=COLORS['bg_main']).pack()

        def reg():
            if not u.get() or not p.get(): return messagebox.showerror("Error", "Fill all fields")
            if p.get() != c.get(): return messagebox.showerror("Error", "Passwords mismatch")
            try:
                with self.db_lock:
                    conn = self.get_connection()
                    conn.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', 
                                (u.get(), hashlib.sha256(p.get().encode()).hexdigest(), rv.get()))
                    conn.commit()
                    conn.close()
                messagebox.showinfo("Success", "Registered!")
                self.show_login_screen()
            except: messagebox.showerror("Error", "Username taken")

        tk.Button(card, text="CREATE ACCOUNT", bg=COLORS['accent'], fg='black', font=("bold"), command=reg).pack(fill='x', padx=50, pady=20)
        tk.Button(card, text="Back", bg=COLORS['bg_card'], fg='white', bd=0, command=self.show_login_screen).pack()

    def show_proponents(self):
        #Display proponents information window
        prop_window = tk.Toplevel(self.root)
        prop_window.title("System Proponents")
        prop_window.geometry("1200x750")
        prop_window.configure(bg=COLORS['bg_main'])
        prop_window.resizable(False, False)
    
        # Header
        header_frame = tk.Frame(prop_window, bg=COLORS['bg_card'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        tk.Label(header_frame, text="👥 SYSTEM PROPONENTS", font=("Segoe UI", 22, "bold"),
                 bg=COLORS['bg_card'], fg=COLORS['accent']).pack(expand=True)
    
        # Main container with scroll
        canvas = tk.Canvas(prop_window, bg=COLORS['bg_main'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(prop_window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['bg_main'])
    
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
    
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
    
        # Proponents Data - 6 people
        proponents = [
            {
                "name": "Juan Dela Cruz",
                "program": "BS Computer Science",
                "contribution": "System Design & Backend Development",
                "contact": "+63 912 345 6789"
            },
            {
                "name": "Maria Santos",
                "program": "BS Information Technology",
                "contribution": "Frontend Development & UI/UX Design",
                "contact": "+63 923 456 7890"
            },
            {
                "name": "Pedro Reyes",
                "program": "BS Computer Engineering",
                "contribution": "Database Architecture & Testing",
                "contact": "+63 934 567 8901"
            },
            {
                "name": "Ana Garcia",
                "program": "BS Computer Science",
                "contribution": "Security Implementation & Documentation",
                "contact": "+63 945 678 9012"
            },
            {
                "name": "Carlos Mendoza",
                "program": "BS Information Technology",
                "contribution": "System Integration & Deployment",
                "contact": "+63 956 789 0123"
            },
            {
                "name": "Rosa Lopez",
                "program": "BS Computer Engineering",
                "contribution": "Quality Assurance & User Training",
                "contact": "+63 967 890 1234"
            }
        ]
    
        # Create grid layout - 2 rows, 3 columns
        for idx, prop in enumerate(proponents):
            row = idx // 3  # 0 or 1
            col = idx % 3   # 0, 1, or 2
        
            # Card for each proponent
            card = tk.Frame(scrollable_frame, bg=COLORS['bg_card'], relief='solid', bd=2, 
                           width=360, height=280)
            card.grid(row=row, column=col, padx=15, pady=15, sticky='nsew')
            card.grid_propagate(False)
        
            # Image slot at top
            img_frame = tk.Frame(card, bg=COLORS['bg_main'], width=120, height=120)
            img_frame.pack(pady=(15, 10))
            img_frame.pack_propagate(False)
            tk.Label(img_frame, text="👤\nPhoto", bg=COLORS['bg_main'], 
                    fg=COLORS['text_dark'], font=("Segoe UI", 11)).pack(expand=True)
        
            # Information below image
            info_frame = tk.Frame(card, bg=COLORS['bg_card'])
            info_frame.pack(fill='both', expand=True, padx=15, pady=(0, 15))
        
            # Name
            tk.Label(info_frame, text=prop["name"], font=("Segoe UI", 13, "bold"),
                    bg=COLORS['bg_card'], fg=COLORS['accent'], anchor='center').pack(fill='x')
        
            # Program
            tk.Label(info_frame, text=f"📚 {prop['program']}", font=("Segoe UI", 9),
                    bg=COLORS['bg_card'], fg=COLORS['text'], anchor='center').pack(fill='x', pady=3)
        
            # Contribution
            tk.Label(info_frame, text=f"💼 {prop['contribution']}", 
                    font=("Segoe UI", 8), bg=COLORS['bg_card'], fg=COLORS['text_dark'],
                    anchor='center', wraplength=320).pack(fill='x', pady=3)
        
            # Contact
            tk.Label(info_frame, text=f"📞 {prop['contact']}", font=("Segoe UI", 8),
                    bg=COLORS['bg_card'], fg=COLORS['text_dark'], anchor='center').pack(fill='x', pady=3)
    
        # Configure grid weights for responsiveness
        for i in range(3):
            scrollable_frame.grid_columnconfigure(i, weight=1)
    
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y", pady=10)
    
        # Close button at bottom
        btn_frame = tk.Frame(prop_window, bg=COLORS['bg_main'])
        btn_frame.pack(fill='x', pady=10)
        tk.Button(btn_frame, text="✖ Close", font=("Segoe UI", 12, "bold"),
                 bg=COLORS['danger'], fg='white', command=prop_window.destroy,
                 cursor="hand2").pack(pady=5)
        
    def login(self):
        u, p = self.entry_user.get(), self.entry_pass.get()
        try:
            with self.db_lock:
                conn = self.get_connection()
                cur = conn.cursor()
                cur.execute("SELECT id, username, password, role FROM users WHERE username=?", (u,))
                row = cur.fetchone()
                conn.close()
            
            if row and row[2] == hashlib.sha256(p.encode()).hexdigest():
                self.current_user = {'id': row[0], 'username': row[1], 'role': row[3]}
                self.log("LOGIN")
                self.show_dashboard()
            else:
                messagebox.showerror("Error", "Invalid credentials")
        except Exception as e: messagebox.showerror("Error", str(e))

    def log(self, action):
        t = get_ph_time()
        try:
            with self.db_lock:
                conn = self.get_connection()
                conn.execute("INSERT INTO login_history (username, action, timestamp) VALUES (?, ?, ?)", 
                            (self.current_user['username'], action, t))
                if action == "LOGIN":
                    conn.execute("INSERT INTO active_users (username, login_time) VALUES (?, ?)", (self.current_user['username'], t))
                    self.active_user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                elif action == "LOGOUT" and self.active_user_id:
                    conn.execute("DELETE FROM active_users WHERE id=?", (self.active_user_id,))
                conn.commit()
                conn.close()
        except: pass

    def show_dashboard(self):
        self.root.unbind('<Return>')
        for w in self.root.winfo_children(): w.destroy()
        h = tk.Frame(self.root, bg=COLORS['bg_card'], height=70)
        h.pack(fill='x')
        tk.Label(h, text="🛡️ CAMPUS SAFE MONITOR", font=("Segoe UI", 18, "bold"), bg=COLORS['bg_card'], fg=COLORS['accent']).pack(side='left', padx=20, pady=15)
        tk.Button(h, text="LOGOUT", bg=COLORS['danger'], fg='white', font=("bold"), command=self.logout).pack(side='right', padx=20)
        tk.Label(h, text=f"{self.current_user['username'].upper()} ({self.current_user['role'].upper()})", 
                 bg=COLORS['bg_card'], fg='white', font=("Segoe UI", 11)).pack(side='right', padx=10)
        nb = ttk.Notebook(self.root)
        nb.pack(fill='both', expand=True, padx=10, pady=10)
        self.build_ops_tab(tk.Frame(nb, bg=COLORS['bg_main']), nb)
        self.build_dash_tab(tk.Frame(nb, bg=COLORS['bg_main']), nb)
        if self.current_user['role'] == 'admin':
            self.build_logs_tab(tk.Frame(nb, bg=COLORS['bg_main']), nb)

    def build_ops_tab(self, parent, nb):
        nb.add(parent, text="  🏢 OPERATIONS  ")
        lp = tk.Frame(parent, bg=COLORS['bg_card'], width=340)
        lp.pack(side='left', fill='y', padx=5, pady=5)
        lp.pack_propagate(False)
        tk.Label(lp, text="ROOM CONTROLS", font=("Segoe UI", 12, "bold"), bg=COLORS['bg_card'], fg=COLORS['accent']).pack(pady=20)
        tk.Label(lp, text="1. Select Building", bg=COLORS['bg_card'], fg=COLORS['text_dark']).pack(anchor='w', padx=20)
        self.cb_b = ttk.Combobox(lp, values=[b['name'] for b in BUILDINGS], state='readonly', font=("Segoe UI", 11))
        self.cb_b.pack(fill='x', padx=20, pady=(5, 15))
        self.cb_b.bind("<<ComboboxSelected>>", self.update_room_list)
        tk.Label(lp, text="2. Select Room", bg=COLORS['bg_card'], fg=COLORS['text_dark']).pack(anchor='w', padx=20)
        self.cb_r = ttk.Combobox(lp, state='readonly', font=("Segoe UI", 11))
        self.cb_r.pack(fill='x', padx=20, pady=(5, 15))
        tk.Label(lp, text="3. Manual Update (Selected Room)", bg=COLORS['bg_card'], fg=COLORS['text_dark']).pack(anchor='w', padx=20)
        bf = tk.Frame(lp, bg=COLORS['bg_card'])
        bf.pack(fill='x', padx=20, pady=5)

        def btn(txt, col, stat):
            tk.Button(bf, text=txt, bg=col, fg='black' if stat != 'emergency' else 'white', 
                     font=("Segoe UI", 10, "bold"), command=lambda: self.update_single(stat)).pack(fill='x', pady=3)

        btn("✅ MARK SAFE", COLORS['safe'], 'safe')
        btn("⚠️ INVESTIGATION", COLORS['accent'], 'under_investigation')
        btn("🟧 THREAT CONFIRMED", COLORS['threat'], 'threat_confirmed')
        btn("🚨 EMERGENCY", COLORS['danger'], 'emergency')

        tk.Label(lp, text="4. Batch Actions (Whole Building)", bg=COLORS['bg_card'], fg=COLORS['text_dark']).pack(anchor='w', padx=20, pady=(20, 5))
        self.btn_all_safe = tk.Button(lp, text="✅ MARK BUILDING SAFE", bg=COLORS['safe'], fg="black", 
                                     font=("Segoe UI", 9, "bold"), state='disabled', command=lambda: self.batch_update('safe'))
        self.btn_all_safe.pack(fill='x', padx=20, pady=2)
        self.btn_reset = tk.Button(lp, text="⚠️ RESET TO INVESTIGATION", bg="#7f8c8d", fg="white", 
                                  font=("Segoe UI", 9), state='disabled', command=lambda: self.batch_update('under_investigation'))
        self.btn_reset.pack(fill='x', padx=20, pady=2)

        rp = tk.Frame(parent, bg=COLORS['bg_main'])
        rp.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        cols = ("Room", "Category", "Status", "Last Update")
        self.tree = ttk.Treeview(rp, columns=cols, show='headings')
        for c in cols: self.tree.heading(c, text=c)
        self.tree.column("Room", width=150)
        self.tree.column("Status", width=150)
        self.tree.column("Last Update", width=180)
        sb = ttk.Scrollbar(rp, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        self.tree.tag_configure('safe', foreground='#2ecc71', font=('Segoe UI', 10, 'bold'))
        self.tree.tag_configure('under_investigation', foreground='#f1c40f', font=('Segoe UI', 10))
        self.tree.tag_configure('threat_confirmed', foreground='#e67e22', font=('Segoe UI', 10, 'bold'))
        self.tree.tag_configure('emergency', foreground='#ffffff', background='#e74c3c', font=('Segoe UI', 10, 'bold'))
        self.refresh_tree()

    def update_room_list(self, e):
        b = self.cb_b.get()
        if b:
            self.btn_all_safe.config(state='normal')
            self.btn_reset.config(state='normal')
            with self.db_lock:
                conn = self.get_connection()
                rooms = conn.execute("SELECT room_name FROM rooms WHERE building=? ORDER BY room_name", (b,)).fetchall()
                conn.close()
            self.cb_r['values'] = [r[0] for r in rooms]
            if rooms: self.cb_r.current(0)
            self.refresh_tree(filter_b=b)

    def refresh_tree(self, filter_b=None):
        for i in self.tree.get_children(): 
            self.tree.delete(i)
        with self.db_lock:
            conn = self.get_connection()
            if filter_b:
                rows = conn.execute("SELECT room_name, category, status, last_updated FROM rooms WHERE building=? ORDER BY room_name", (filter_b,)).fetchall()
            else:
                rows = conn.execute("SELECT room_name, category, status, last_updated FROM rooms ORDER BY building, room_name").fetchall()
            conn.close()
        for r in rows:
            self.tree.insert('', 'end', values=(r[0], r[1], STATUS_LABELS.get(r[2], r[2]), r[3]), tags=(r[2],))

    def update_single(self, status):
        b, r = self.cb_b.get(), self.cb_r.get()
        if not b or not r: 
            return messagebox.showwarning("Selection Required", "Please select both Building and Room")
        try:
            ph_time = get_ph_time()
            with self.db_lock:
                conn = self.get_connection()
                conn.execute("UPDATE rooms SET status=?, last_updated=? WHERE building=? AND room_name=?", 
                            (status, ph_time, b, r))
                conn.commit()
                conn.close()
            self.log(f"UPDATE: {b} - {r} -> {STATUS_LABELS.get(status, status)}")
            self.refresh_tree(filter_b=b)
            self.refresh_stats()
            self.check_notifications(status, r)
            messagebox.showinfo("Status Updated", f"Room '{r}' updated to:\n{STATUS_LABELS.get(status, status)}")
        except Exception as e: 
            messagebox.showerror("Update Error", f"Failed to update room status:\n{str(e)}")

    def batch_update(self, status):
        b = self.cb_b.get()
        if not b:
            return messagebox.showwarning("Selection Required", "Please select a Building")
        action_name = STATUS_LABELS.get(status, status)
        if messagebox.askyesno("Confirm Batch Update", f"Set ALL rooms in '{b}' to:\n{action_name}\n\nContinue?"):
            try:
                ph_time = get_ph_time()
                with self.db_lock:
                    conn = self.get_connection()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE rooms SET status=?, last_updated=? WHERE building=?", (status, ph_time, b))
                    affected = cursor.rowcount
                    conn.commit()
                    conn.close()
                self.log(f"BATCH UPDATE: {b} ({affected} rooms) -> {action_name}")
                self.refresh_tree(filter_b=b)
                self.refresh_stats()
                self.check_notifications(status, f"{b} (All Rooms)")
                messagebox.showinfo("Batch Update Complete", f"Updated {affected} rooms in '{b}' to:\n{action_name}")
            except Exception as e:
                messagebox.showerror("Batch Update Error", f"Failed to update building:\n{str(e)}")

    def check_notifications(self, recent_status, room_info):
        if recent_status == 'emergency':
            messagebox.showwarning("🚨 EMERGENCY ALERT 🚨", 
                                   f"EMERGENCY status set for:\n{room_info}\n\n⚠️ Immediate action required!\n⚠️ Initiate emergency protocols!")
            return
        if recent_status == 'threat_confirmed':
            messagebox.showwarning("⚠️ THREAT CONFIRMED ⚠️", f"Threat confirmed at:\n{room_info}\n\nSecurity response needed.")
            return
        if recent_status == 'safe':
            with self.db_lock:
                conn = self.get_connection()
                unsafe_count = conn.execute("SELECT COUNT(*) FROM rooms WHERE status != 'safe'").fetchone()[0]
                conn.close()
            if unsafe_count == 0:
                messagebox.showinfo("✅ ALL CLEAR", "🎉 CAMPUS STATUS: ALL CLEAR\n\nAll rooms are now marked as SAFE.")

    def build_dash_tab(self, parent, nb):
        nb.add(parent, text="  📊 OVERVIEW  ")
        tk.Label(parent, text="REAL-TIME STATUS OVERVIEW", font=("Segoe UI", 16, "bold"), bg=COLORS['bg_main'], fg='white').pack(pady=20)
        stats_frame = tk.Frame(parent, bg=COLORS['bg_main'])
        stats_frame.pack(pady=10)
        safe_card = tk.Frame(stats_frame, bg=COLORS['bg_card'], relief='solid', bd=2)
        safe_card.grid(row=0, column=0, padx=20, pady=10, ipadx=30, ipady=20)
        self.lbl_s = tk.Label(safe_card, text="0", font=("Arial", 50, "bold"), fg=COLORS['safe'], bg=COLORS['bg_card'])
        self.lbl_s.pack()
        tk.Label(safe_card, text="✅ Safe Rooms", font=("Segoe UI", 12), fg='white', bg=COLORS['bg_card']).pack()
        inv_card = tk.Frame(stats_frame, bg=COLORS['bg_card'], relief='solid', bd=2)
        inv_card.grid(row=0, column=1, padx=20, pady=10, ipadx=30, ipady=20)
        self.lbl_inv = tk.Label(inv_card, text="0", font=("Arial", 50, "bold"), fg=COLORS['accent'], bg=COLORS['bg_card'])
        self.lbl_inv.pack()
        tk.Label(inv_card, text="⚠️ Under Investigation", font=("Segoe UI", 12), fg='white', bg=COLORS['bg_card']).pack()
        threat_card = tk.Frame(stats_frame, bg=COLORS['bg_card'], relief='solid', bd=2)
        threat_card.grid(row=1, column=0, padx=20, pady=10, ipadx=30, ipady=20)
        self.lbl_threat = tk.Label(threat_card, text="0", font=("Arial", 50, "bold"), fg=COLORS['threat'], bg=COLORS['bg_card'])
        self.lbl_threat.pack()
        tk.Label(threat_card, text="🟧 Threat Confirmed", font=("Segoe UI", 12), fg='white', bg=COLORS['bg_card']).pack()
        emerg_card = tk.Frame(stats_frame, bg=COLORS['bg_card'], relief='solid', bd=2)
        emerg_card.grid(row=1, column=1, padx=20, pady=10, ipadx=30, ipady=20)
        self.lbl_emerg = tk.Label(emerg_card, text="0", font=("Arial", 50, "bold"), fg=COLORS['danger'], bg=COLORS['bg_card'])
        self.lbl_emerg.pack()
        tk.Label(emerg_card, text="🚨 Emergency", font=("Segoe UI", 12), fg='white', bg=COLORS['bg_card']).pack()
        tk.Button(parent, text="🔄 Refresh Stats", command=self.refresh_stats, bg=COLORS['accent'], fg='black', font=("Segoe UI", 11, "bold")).pack(pady=30)
        self.refresh_stats()

    def refresh_stats(self):
        with self.db_lock:
            conn = self.get_connection()
            s = conn.execute("SELECT COUNT(*) FROM rooms WHERE status='safe'").fetchone()[0]
            inv = conn.execute("SELECT COUNT(*) FROM rooms WHERE status='under_investigation'").fetchone()[0]
            threat = conn.execute("SELECT COUNT(*) FROM rooms WHERE status='threat_confirmed'").fetchone()[0]
            emerg = conn.execute("SELECT COUNT(*) FROM rooms WHERE status='emergency'").fetchone()[0]
            conn.close()
        self.lbl_s.config(text=str(s))
        self.lbl_inv.config(text=str(inv))
        self.lbl_threat.config(text=str(threat))
        self.lbl_emerg.config(text=str(emerg))

    def build_logs_tab(self, parent, nb):
        nb.add(parent, text="  📜 LOGS  ")
        t = scrolledtext.ScrolledText(parent, bg="#222", fg="#0f0", font=("Consolas", 10))
        t.pack(fill='both', expand=True, padx=20, pady=20)
        def load():
            t.delete(1.0, tk.END)
            with self.db_lock:
                conn = self.get_connection()
                logs = conn.execute("SELECT timestamp, username, action FROM login_history ORDER BY id DESC LIMIT 100").fetchall()
                conn.close()
            for l in logs: t.insert(tk.END, f"[{l[0]}] {l[1]}: {l[2]}\n")
        tk.Button(parent, text="Refresh Logs", command=load, bg=COLORS['accent'], fg='black', font=("bold")).pack(pady=10)
        load()

    def logout(self):
        self.log("LOGOUT")
        self.current_user = None
        self.show_login_screen()

if __name__ == "__main__":
    root = tk.Tk()
    app = CampusSafeSystem(root)
    root.mainloop()