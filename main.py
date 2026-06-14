"""
SoulSync × MindCheck — Hackathon Edition v2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Requirements:
    pip install customtkinter pillow matplotlib reportlab
Run:
    python soulsync_app.py
"""

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import math, random, hashlib, sqlite3, re, webbrowser, datetime, smtplib
from email.message import EmailMessage

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

try:
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, HRFlowable)
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors as rc
    from reportlab.lib.units import cm
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

# ── Appearance ───────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── Palette ───────────────────────────────────────────────────────────────────
BG      = "#070b12"
SURFACE = "#0d1422"
CARD    = "#111827"
BORDER  = "#1c2638"
ACCENT  = "#7c6af7"
ACCENT2 = "#06b6d4"
ACCENT3 = "#f472b6"
ACCENT4 = "#f59e0b"
TEXT    = "#e2e8f8"
MUTED   = "#4a5878"
GREEN   = "#34d399"
YELLOW  = "#fbbf24"
ORANGE  = "#fb923c"
RED     = "#f87171"

# ── Question Banks ────────────────────────────────────────────────────────────
GAD_Qs = [
    "Feeling nervous, anxious, or on edge?",
    "Not being able to stop or control worrying?",
    "Worrying too much about different things?",
    "Trouble relaxing?",
    "Being so restless that it is hard to sit still?",
    "Becoming easily annoyed or irritable?",
    "Feeling afraid, as if something awful might happen?",
]
PHQ_Qs = [
    "Little interest or pleasure in doing things?",
    "Feeling down, depressed, or hopeless?",
    "Trouble falling or staying asleep, or sleeping too much?",
    "Feeling tired or having little energy?",
    "Poor appetite or overeating?",
    "Feeling bad about yourself — or that you are a failure or have let yourself down?",
    "Trouble concentrating on things, such as reading or watching TV?",
    "Moving or speaking so slowly others could notice? Or being so fidgety/restless that you move a lot more than usual?",
    "Thoughts that you would be better off dead, or of hurting yourself in some way?",
]
PSS_Qs = [
    "In the last month, how often have you felt unable to control the important things in your life?",
    "In the last month, how often have you felt confident about your ability to handle your personal problems?",
    "In the last month, how often have you felt that things were going your way?",
    "In the last month, how often have you felt difficulties were piling up so high that you could not overcome them?",
]

FREQ_4 = ["Not at all", "Several days", "More than half the days", "Nearly every day"]
FREQ_5 = ["Never", "Almost never", "Sometimes", "Fairly often", "Very often"]

ALL_QUESTIONS = (
    [{"text": q, "scale": FREQ_4, "section": "GAD-7",
      "color": ACCENT,  "icon": "🧠", "idx": i} for i, q in enumerate(GAD_Qs)] +
    [{"text": q, "scale": FREQ_4, "section": "PHQ-9",
      "color": ACCENT2, "icon": "💙", "idx": i} for i, q in enumerate(PHQ_Qs)] +
    [{"text": q, "scale": FREQ_5, "section": "PSS-4",
      "color": ACCENT3, "icon": "🌊", "idx": i} for i, q in enumerate(PSS_Qs)]
)

THOUGHTS = [
    "You are stronger than your hardest days.",
    "Healing is not linear — and that's okay.",
    "Small steps still move you forward.",
    "You deserve peace and happiness.",
    "Your feelings are valid.",
    "Every breath is a fresh beginning.",
    "You matter more than you think.",
    "Growth takes time. Be gentle with yourself.",
    "Asking for help is a sign of courage.",
    "Today, you are enough.",
    "One day at a time.",
    "You have survived every difficult day so far.",
]

# ── Scoring ───────────────────────────────────────────────────────────────────
def eval_anxiety(s):
    if s <= 4:  return "Minimal Anxiety"
    if s <= 9:  return "Mild Anxiety"
    if s <= 14: return "Moderate Anxiety"
    return "Severe Anxiety"

def eval_depression(s):
    if s <= 4:  return "Minimal Depression"
    if s <= 9:  return "Mild Depression"
    if s <= 14: return "Moderate Depression"
    if s <= 19: return "Moderately Severe Depression"
    return "Severe Depression"

def eval_stress(s):
    if s <= 5:  return "Low Stress"
    if s <= 10: return "Moderate Stress"
    return "High Stress"

def pss4_score(a):
    return a[0] + (4 - a[1]) + (4 - a[2]) + a[3]

def sev_color(label):
    l = label.lower()
    if "minimal" in l or "low" in l: return GREEN
    if "mild" in l:                  return YELLOW
    if "moderately severe" in l:     return ORANGE
    if "moderate" in l:              return ORANGE
    return RED

def classify(phq, gad):
    if phq >= 20 or gad >= 15: return "Critical"
    if phq >= 15 or gad >= 10: return "Severe"
    if phq >= 10 or gad >= 7:  return "Moderate"
    if phq >= 5  or gad >= 5:  return "Mild"
    return "Minimal"

def generate_analysis(phq, gad):
    total = phq + gad
    if total <= 8:
        return ("Your responses suggest you are managing well overall. Low indicators for "
                "depression and anxiety. Continue nurturing the habits that support your wellbeing.")
    if total <= 16:
        return ("Mild symptoms of depression and/or anxiety are present. Mindfulness, exercise, "
                "and speaking with a trusted person can help.")
    if total <= 24:
        return ("Moderate symptoms are present. Depression and/or anxiety appear to be affecting "
                "your quality of life. Speaking with a mental health professional could provide real relief.")
    if total <= 34:
        return ("Moderately severe distress detected. Both scores are elevated. We strongly "
                "encourage connecting with a licensed therapist or psychiatrist soon.")
    return ("Significant and severe distress indicated. High levels of depression and anxiety can "
            "feel overwhelming — but you are not alone. Effective help is available. Please reach out today.")

def get_resources(severity):
    base = ("• Practice mindfulness meditation for 10 minutes daily\n"
            "• Maintain a consistent sleep schedule of 7–9 hours\n"
            "• Engage in at least 30 minutes of physical activity daily\n"
            "• Journaling: write 3 things you are grateful for each day")
    mild = ("\n• Consider speaking with a licensed therapist or counselor\n"
            "• Try deep breathing exercises (4-7-8 technique)\n"
            "• Connect with supportive friends or family members")
    moderate = ("\n• Seek professional mental health support soon\n"
                "• iCall (India): 9152987821 — free counseling\n"
                "• Vandrevala Foundation: 1860-2662-345 (24/7)\n"
                "• Consider cognitive behavioral therapy (CBT)")
    severe = ("\n• Please reach out to a mental health professional immediately\n"
              "• iCall Crisis Support: 9152987821\n"
              "• Vandrevala Foundation: 1860-2662-345 (24/7)\n"
              "• NIMHANS Helpline: 080-46110007")
    if severity in ("Critical", "Severe"): return base + mild + moderate + severe
    if severity == "Moderate":             return base + mild + moderate
    if severity == "Mild":                 return base + mild
    return base

ADVICE = {
    "Minimal Anxiety":              (GREEN,  "Levels appear manageable. Continue healthy routines."),
    "Mild Anxiety":                 (YELLOW, "Some anxiety present. Try mindfulness and less caffeine."),
    "Moderate Anxiety":             (ORANGE, "This level can interfere with daily life. Consider counselling."),
    "Severe Anxiety":               (RED,    "Significant anxiety. Consider consulting a professional."),
    "Minimal Depression":           (GREEN,  "No significant symptoms. Nurture social connections."),
    "Mild Depression":              (YELLOW, "Mild low mood. Monitor yourself and keep healthy rhythms."),
    "Moderate Depression":          (ORANGE, "These feelings deserve attention. A therapist can help."),
    "Moderately Severe Depression": (ORANGE, "This level warrants professional guidance."),
    "Severe Depression":            (RED,    "Please contact a mental health professional today."),
    "Low Stress":                   (GREEN,  "You're managing stress well. Keep up what's working."),
    "Moderate Stress":              (YELLOW, "Some stress present. Try deep breathing and journaling."),
    "High Stress":                  (RED,    "High stress. Rest, boundaries, and support matter."),
}

# ── DB + Helpers ──────────────────────────────────────────────────────────────
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

def init_db():
    conn = sqlite3.connect("soulsync.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users
                 (user_code TEXT PRIMARY KEY, password TEXT, name TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS screenings
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_code TEXT, ts TEXT,
                  gad_score INTEGER, phq_score INTEGER, pss_score INTEGER,
                  gad_sev TEXT, phq_sev TEXT, pss_sev TEXT,
                  severity TEXT, analysis TEXT, recommendation TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_code TEXT, severity TEXT,
                  created_at TEXT DEFAULT (datetime('now','localtime')))""")
    conn.commit()
    conn.close()

def _center_win(win, w, h):
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

def _darken(hex_color, amt=40):
    h = hex_color.lstrip("#")
    if len(h) != 6: return hex_color
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f"#{max(0,r-amt):02x}{max(0,g-amt):02x}{max(0,b-amt):02x}"


# ═══════════════════════════════════════════════════════════════════════════════
#  PARTICLE BACKGROUND
# ═══════════════════════════════════════════════════════════════════════════════
class ParticleCanvas(tk.Canvas):
    def __init__(self, master, n=65, **kw):
        super().__init__(master, bg=BG, highlightthickness=0, **kw)
        self.particles = []
        self.running   = True
        self._n        = n
        self.bind("<Configure>", self._on_configure)
        self.after(50, self._animate)

    def _on_configure(self, e):
        if not self.particles:
            self._spawn(e.width, e.height)

    def _spawn(self, W, H):
        palette = [ACCENT, ACCENT2, ACCENT3, ACCENT4, "#ffffff", "#a78bfa", "#67e8f9"]
        for _ in range(self._n):
            x, y = random.uniform(0, W), random.uniform(0, H)
            r    = random.uniform(1.2, 5.0)
            dx   = random.uniform(-0.5, 0.5)
            dy   = random.uniform(-0.65, -0.05)
            col  = random.choice(palette)
            oid  = self.create_oval(x-r, y-r, x+r, y+r, fill=col, outline="")
            self.particles.append({"id": oid, "x": x, "y": y,
                                   "r": r, "dx": dx, "dy": dy})

    def _animate(self):
        if not self.running:
            return
        try:
            W = self.winfo_width()  or 1920
            H = self.winfo_height() or 1080
            for p in self.particles:
                p["x"] += p["dx"]
                p["y"] += p["dy"]
                if p["y"] < -10:  p["y"] = H + 10
                if p["x"] < -10:  p["x"] = W + 10
                if p["x"] > W+10: p["x"] = -10
                r = p["r"]
                self.coords(p["id"], p["x"]-r, p["y"]-r, p["x"]+r, p["y"]+r)
        except Exception:
            pass
        try:
            self.after(25, self._animate)
        except Exception:
            pass

    def stop(self):
        self.running = False


# ═══════════════════════════════════════════════════════════════════════════════
#  GLOW BUTTON
# ═══════════════════════════════════════════════════════════════════════════════
class GlowButton(ctk.CTkButton):
    def __init__(self, master, glow_color=ACCENT, **kw):
        kw.setdefault("corner_radius", 14)
        kw.setdefault("font", ("Inter", 14, "bold"))
        kw.setdefault("fg_color", glow_color)
        kw.setdefault("hover_color", _darken(glow_color, 40))
        kw.setdefault("text_color", "white")
        kw.setdefault("height", 48)
        super().__init__(master, **kw)


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════════════════════
class SoulSyncApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        init_db()
        self.title("SoulSync × MindCheck")
        self.state("zoomed")
        self.configure(fg_color=BG)
        self.bind("<F11>", self._toggle_fs)

        self.user_code = None
        self.user_name = "Friend"
        self.answers   = []
        self.q_index   = 0
        self._fs       = True
        self._ring_job = None

        self._show_splash()

    # ── Fullscreen ─────────────────────────────────────────────────────────
    def _toggle_fs(self, e=None):
        self._fs = not self._fs
        self.attributes("-fullscreen", self._fs)

    def _W(self): return self.winfo_width()  or self.winfo_screenwidth()
    def _H(self): return self.winfo_height() or self.winfo_screenheight()

    # ── Utilities ─────────────────────────────────────────────────────────
    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    def _bg(self, n=65):
        pc = ParticleCanvas(self, n=n)
        pc.place(x=0, y=0, relwidth=1, relheight=1)
        return pc

    def _slide_card(self, card, from_side="right"):
        """Ease a card in from right or left."""
        W = self._W()
        start = W if from_side == "right" else -W
        self._sc_step(card, float(start))

    def _sc_step(self, card, cur):
        target = self._W() // 2
        try:
            diff = target - cur
            if abs(diff) < 1.5:
                card.place(relx=0.5, rely=0.5, anchor="center")
                return
            new = cur + diff * 0.22
            card.place(relx=new / self._W(), rely=0.5, anchor="center")
            self.after(15, lambda: self._sc_step(card, new))
        except Exception:
            pass

    # ─────────────────────────────────────────────────────────────────────
    #  SPLASH
    # ─────────────────────────────────────────────────────────────────────
    def _show_splash(self):
        self._clear()
        self._bg(80)

        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ring_c = tk.Canvas(frame, width=170, height=170,
                           bg=BG, highlightthickness=0)
        ring_c.pack()
        self._ring_canvas = ring_c
        self._ring_angle  = 0.0
        self._pulse       = 0.0
        self._ring_job    = self.after(20, self._ring_tick)

        ctk.CTkLabel(frame, text="SoulSync",
                     font=("Inter", 64, "bold"), text_color=TEXT).pack(pady=(18, 2))
        ctk.CTkLabel(frame, text="×  MindCheck",
                     font=("Inter", 22), text_color=ACCENT).pack()
        ctk.CTkLabel(frame, text="Understand  •  Heal  •  Thrive",
                     font=("Inter", 15), text_color=MUTED).pack(pady=(6, 0))

        self._sbar = ctk.CTkProgressBar(frame, width=460, height=7,
                                         progress_color=ACCENT,
                                         fg_color=BORDER, corner_radius=3)
        self._sbar.pack(pady=36)
        self._sbar.set(0)

        self._splash_lbl = ctk.CTkLabel(frame, text="Initialising...",
                                         font=("Inter", 12), text_color=MUTED)
        self._splash_lbl.pack()

        self._sval = 0.0
        self._msgs = [
            (0.25, "Loading question banks..."),
            (0.55, "Preparing your space..."),
            (0.80, "Setting up database..."),
            (1.00, "Welcome ✦"),
        ]
        self.after(30, self._splash_tick)

    def _ring_tick(self):
        c = self._ring_canvas
        c.delete("all")
        cx, cy, R = 85, 85, 66
        c.create_oval(cx-R, cy-R, cx+R, cy+R, outline=BORDER, width=11)
        for i, (col, ext) in enumerate(
                [(ACCENT, 95), (ACCENT2, 72), (ACCENT3, 55)]):
            a = (self._ring_angle + i*120) % 360
            c.create_arc(cx-R, cy-R, cx+R, cy+R,
                         start=a, extent=ext,
                         outline=col, width=8, style="arc")
        self._pulse = (self._pulse + 3.5) % 360
        pr = 15 + 4.5 * math.sin(math.radians(self._pulse))
        c.create_oval(cx-pr, cy-pr, cx+pr, cy+pr, fill=ACCENT, outline="")
        c.create_text(cx, cy, text="✦", fill="white",
                      font=("Inter", int(max(8, pr * 0.85))))
        self._ring_angle = (self._ring_angle + 2.8) % 360
        try:
            self._ring_job = self.after(18, self._ring_tick)
        except Exception:
            pass

    def _splash_tick(self):
        self._sval += 0.016
        if self._sval > 1.0:
            self._sval = 1.0
        try:
            self._sbar.set(self._sval)
            for thr, msg in self._msgs:
                if self._sval >= thr:
                    self._splash_lbl.configure(text=msg)
        except Exception:
            pass
        if self._sval >= 1.0:
            self.after(350, self._show_auth)
            return
        self.after(24, self._splash_tick)

    # ─────────────────────────────────────────────────────────────────────
    #  AUTH
    # ─────────────────────────────────────────────────────────────────────
    def _show_auth(self):
        self._clear()
        if self._ring_job:
            try: self.after_cancel(self._ring_job)
            except Exception: pass
        self._bg(60)

        # Left branding
        left = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, width=500)
        left.place(x=0, y=0, relheight=1)
        left.pack_propagate(False)

        ctk.CTkFrame(left, fg_color=ACCENT, width=5).place(x=0, y=0, relheight=1)

        ctk.CTkLabel(left, text="✦", font=("Inter", 52), text_color=ACCENT).pack(pady=(100, 4))
        ctk.CTkLabel(left, text="SoulSync", font=("Inter", 58, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(left, text="× MindCheck", font=("Inter", 18), text_color=ACCENT).pack(pady=(0, 4))
        ctk.CTkLabel(left, text="Your private, clinically-validated\nmental wellness companion.",
                     font=("Inter", 14), text_color=MUTED, justify="center").pack(pady=(8, 44))

        for icon, title, col, desc in [
            ("🧠", "GAD-7", ACCENT,  "7 questions · Anxiety"),
            ("💙", "PHQ-9", ACCENT2, "9 questions · Depression"),
            ("🌊", "PSS-4", ACCENT3, "4 questions · Stress"),
        ]:
            pill = ctk.CTkFrame(left, fg_color=SURFACE, corner_radius=14)
            pill.pack(fill="x", padx=52, pady=5)
            ctk.CTkLabel(pill, text=icon, font=("Inter", 24), width=50).pack(
                side="left", padx=(18, 6), pady=14)
            info = ctk.CTkFrame(pill, fg_color="transparent")
            info.pack(side="left", pady=10)
            ctk.CTkLabel(info, text=title, font=("Inter", 14, "bold"),
                         text_color=col, anchor="w").pack(anchor="w")
            ctk.CTkLabel(info, text=desc, font=("Inter", 11),
                         text_color=MUTED, anchor="w").pack(anchor="w")

        ctk.CTkLabel(left, text="🔒  100% private  ·  runs locally  ·  no data sent",
                     font=("Inter", 11), text_color=MUTED).pack(pady=(36, 0))

        # Right form
        right_bg = ctk.CTkFrame(self, fg_color="transparent")
        right_bg.place(x=500, y=0, relwidth=1, relheight=1)

        form = ctk.CTkFrame(right_bg, fg_color=CARD, corner_radius=28,
                            width=470, height=570)
        form.place(relx=0.5, rely=0.5, anchor="center")
        form.pack_propagate(False)

        tabs = ctk.CTkFrame(form, fg_color=SURFACE, corner_radius=14)
        tabs.pack(pady=(38, 26), padx=40, fill="x")

        self._ltab = ctk.CTkButton(tabs, text="Login", height=42,
                                    corner_radius=10, fg_color=ACCENT,
                                    text_color="white", font=("Inter", 14, "bold"),
                                    command=self._switch_login)
        self._ltab.pack(side="left", expand=True, fill="x", padx=(4, 2), pady=4)

        self._stab = ctk.CTkButton(tabs, text="Sign Up", height=42,
                                    corner_radius=10, fg_color="transparent",
                                    text_color=MUTED, font=("Inter", 14),
                                    command=self._switch_signup)
        self._stab.pack(side="left", expand=True, fill="x", padx=(2, 4), pady=4)

        self._fname = ctk.CTkEntry(form, placeholder_text="Your name",
                                    width=370, height=52, corner_radius=14,
                                    font=("Inter", 14), fg_color=SURFACE,
                                    border_color=BORDER)

        self._fcode = ctk.CTkEntry(form, placeholder_text="6-digit user code",
                                    width=370, height=52, corner_radius=14,
                                    font=("Inter", 14), fg_color=SURFACE,
                                    border_color=BORDER)
        self._fcode.pack(pady=6)

        self._fpass = ctk.CTkEntry(form, placeholder_text="Password",
                                    width=370, height=52, corner_radius=14,
                                    show="●", font=("Inter", 14),
                                    fg_color=SURFACE, border_color=BORDER)
        self._fpass.pack(pady=6)

        self._auth_btn = GlowButton(form, text="Login  →", width=370,
                                     height=54, glow_color=ACCENT,
                                     command=self._login)
        self._auth_btn.pack(pady=(22, 8))

        self._auth_msg = ctk.CTkLabel(form, text="", font=("Inter", 12), text_color=RED)
        self._auth_msg.pack()

        self._fpass.bind("<Return>", lambda e: self._login())
        self._fcode.bind("<Return>", lambda e: self._fpass.focus())

    def _switch_login(self):
        self._ltab.configure(fg_color=ACCENT, text_color="white", font=("Inter", 14, "bold"))
        self._stab.configure(fg_color="transparent", text_color=MUTED, font=("Inter", 14))
        self._fname.pack_forget()
        self._auth_btn.configure(text="Login  →", command=self._login)
        self._auth_msg.configure(text="")

    def _switch_signup(self):
        self._stab.configure(fg_color=ACCENT, text_color="white", font=("Inter", 14, "bold"))
        self._ltab.configure(fg_color="transparent", text_color=MUTED, font=("Inter", 14))
        self._fname.pack(pady=6, before=self._fcode)
        self._auth_btn.configure(text="Create Account  →", command=self._signup)
        self._auth_msg.configure(text="")

    def _login(self):
        code = self._fcode.get().strip()
        pw   = hash_password(self._fpass.get())
        conn = sqlite3.connect("soulsync.db")
        row = conn.execute(
            "SELECT user_code FROM users WHERE user_code=? AND password=?",
            (code, pw)
        ).fetchone()
        conn.close()
        if row:
            self.user_code = code
            self.user_name = "Friend"
            self._show_dashboard()
        else:
            self._auth_msg.configure(text="⚠  Invalid credentials", text_color=RED)
            self._fpass.delete(0, "end")

    def _signup(self):
        name = self._fname.get().strip() or "Friend"
        code = self._fcode.get().strip()
        pw   = self._fpass.get()
        if not re.fullmatch(r"\d{6}", code):
            self._auth_msg.configure(text="⚠  Code must be exactly 6 digits", text_color=RED)
            return
        if len(pw) < 6:
            self._auth_msg.configure(text="⚠  Password too short (min 6 chars)", text_color=RED)
            return
        conn = sqlite3.connect("soulsync.db")
        try:
            conn.execute("INSERT INTO users VALUES(?,?,?)",
                         (code, hash_password(pw), name))
            conn.commit()
            self._auth_msg.configure(text="✓  Account created! Please log in.", text_color=GREEN)
            self._switch_login()
        except Exception:
            self._auth_msg.configure(text="⚠  User code already exists", text_color=RED)
        conn.close()

    # ─────────────────────────────────────────────────────────────────────
    #  DASHBOARD
    # ─────────────────────────────────────────────────────────────────────
    def _show_dashboard(self):
        self._clear()
        self._bg(55)

        outer = ctk.CTkFrame(self, fg_color="transparent")
        outer.place(x=0, y=0, relwidth=1, relheight=1)

        # Top bar
        topbar = ctk.CTkFrame(outer, fg_color=CARD, height=68, corner_radius=0)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        ctk.CTkLabel(topbar, text="✦ SoulSync × MindCheck",
                     font=("Inter", 22, "bold"), text_color=ACCENT).pack(side="left", padx=32, pady=18)

        rb = ctk.CTkFrame(topbar, fg_color="transparent")
        rb.pack(side="right", padx=24)
        now_str = datetime.datetime.now().strftime("%a, %d %b %Y")
        ctk.CTkLabel(rb, text=now_str, font=("Inter", 12), text_color=MUTED).pack(side="left", padx=12)
        GlowButton(rb, text="⚙", width=42, height=36, glow_color=SURFACE,
                   font=("Inter", 16), command=self._show_settings).pack(side="left", padx=4)
        GlowButton(rb, text="Logout", width=94, height=36, glow_color=MUTED,
                   font=("Inter", 12), command=self._show_auth).pack(side="left", padx=4)

        # Body
        body = ctk.CTkScrollableFrame(outer, fg_color="transparent",
                                       scrollbar_button_color=BORDER)
        body.pack(fill="both", expand=True, padx=56, pady=28)

        # Greeting row
        gr = ctk.CTkFrame(body, fg_color="transparent")
        gr.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(gr, text=f"Welcome back, {self.user_name} 👋",
                     font=("Inter", 36, "bold"), text_color=TEXT, anchor="w").pack(side="left")
        GlowButton(gr, text="▶  Start Assessment", width=230, height=54,
                   glow_color=ACCENT, font=("Inter", 15, "bold"),
                   command=self._start_assessment).pack(side="right")

        ctk.CTkLabel(body, text="Your private mental wellness dashboard  ·  GAD-7 · PHQ-9 · PSS-4",
                     font=("Inter", 14), text_color=MUTED, anchor="w").pack(fill="x", pady=(0, 22))

        # Feature cards row
        fc = ctk.CTkFrame(body, fg_color="transparent")
        fc.pack(fill="x", pady=(0, 22))
        fc.columnconfigure((0,1,2,3), weight=1, uniform="fc")
        for i, (icon, title, sub, desc, col) in enumerate([
            ("🧠", "GAD-7", "Anxiety",    "7 clinically-validated questions", ACCENT),
            ("💙", "PHQ-9", "Depression", "9 clinically-validated questions", ACCENT2),
            ("🌊", "PSS-4", "Stress",     "4 perceived-stress questions",     ACCENT3),
            ("📊", "Report","Analytics",  "Radar · Gauge · Trend charts",     ACCENT4),
        ]):
            c = ctk.CTkFrame(fc, fg_color=CARD, corner_radius=20)
            c.grid(row=0, column=i, padx=8, sticky="nsew")
            ctk.CTkFrame(c, fg_color=col, height=5, corner_radius=2).pack(fill="x")
            ctk.CTkLabel(c, text=icon, font=("Inter", 40)).pack(pady=(18, 4))
            ctk.CTkLabel(c, text=title, font=("Inter", 18, "bold"), text_color=col).pack()
            ctk.CTkLabel(c, text=sub, font=("Inter", 12, "bold"), text_color=TEXT).pack()
            ctk.CTkLabel(c, text=desc, font=("Inter", 10), text_color=MUTED).pack(pady=(2, 18))

        # DB history
        conn = sqlite3.connect("soulsync.db")
        history = conn.execute(
            "SELECT gad_score,phq_score,pss_score,gad_sev,phq_sev,pss_sev,"
            "ts,severity,analysis,recommendation FROM screenings "
            "WHERE user_code=? ORDER BY id DESC LIMIT 10",
            (self.user_code,)).fetchall()
        conn.close()

        if history:
            last = history[0]
            lc = ctk.CTkFrame(body, fg_color=CARD, corner_radius=20)
            lc.pack(fill="x", pady=(0, 16))

            top = ctk.CTkFrame(lc, fg_color="transparent")
            top.pack(fill="x", padx=28, pady=(20, 10))
            ctk.CTkLabel(top, text="📋  Last Assessment",
                         font=("Inter", 16, "bold"), text_color=TEXT, anchor="w").pack(side="left")
            ctk.CTkLabel(top, text=f"   {last[6]}",
                         font=("Inter", 12), text_color=MUTED).pack(side="left")
            sev_c = sev_color(last[7] or "Minimal")
            ctk.CTkLabel(top, text=f"Overall: {last[7] or 'N/A'}",
                         font=("Inter", 14, "bold"), text_color=sev_c).pack(side="right")

            sr = ctk.CTkFrame(lc, fg_color="transparent")
            sr.pack(fill="x", padx=28, pady=(0, 16))
            for val, maxv, sev, label, col in [
                (last[0], 21, last[3], "🧠  Anxiety",    ACCENT),
                (last[1], 27, last[4], "💙  Depression",  ACCENT2),
                (last[2], 16, last[5], "🌊  Stress",      ACCENT3),
            ]:
                sc = sev_color(sev)
                sc_card = ctk.CTkFrame(sr, fg_color=SURFACE, corner_radius=14)
                sc_card.pack(side="left", expand=True, fill="x", padx=7)
                ctk.CTkLabel(sc_card, text=label, font=("Inter", 12), text_color=col).pack(pady=(12,2))
                ctk.CTkLabel(sc_card, text=str(val), font=("Inter", 34, "bold"), text_color=sc).pack()
                ctk.CTkLabel(sc_card, text=f"/ {maxv}", font=("Inter", 11), text_color=MUTED).pack()
                ctk.CTkLabel(sc_card, text=sev, font=("Inter", 10), text_color=sc).pack(pady=(2,12))

            bb = ctk.CTkFrame(lc, fg_color="transparent")
            bb.pack(pady=(0, 18))
            GlowButton(bb, text="📈  View History", width=190, height=38,
                       glow_color=SURFACE, font=("Inter", 13),
                       command=lambda: self._show_history(history)).pack(side="left", padx=8)
            GlowButton(bb, text="📄  Download PDF", width=190, height=38,
                       glow_color=SURFACE, font=("Inter", 13),
                       command=lambda: self._generate_pdf_dialog(last)).pack(side="left", padx=8)
        else:
            ec = ctk.CTkFrame(body, fg_color=CARD, corner_radius=20)
            ec.pack(fill="x", pady=(0, 16))
            ctk.CTkLabel(ec, text="🌱", font=("Inter", 52)).pack(pady=(28, 4))
            ctk.CTkLabel(ec, text="No assessments yet",
                         font=("Inter", 20, "bold"), text_color=TEXT).pack()
            ctk.CTkLabel(ec, text="Take your first assessment to see your wellness scores.",
                         font=("Inter", 13), text_color=MUTED).pack(pady=(4, 28))

        # Quote
        qc = ctk.CTkFrame(body, fg_color=CARD, corner_radius=20)
        qc.pack(fill="x", pady=(0, 24))
        ctk.CTkLabel(qc, text="💬", font=("Inter", 28)).pack(pady=(20, 4))
        ctk.CTkLabel(qc, text=f'"{random.choice(THOUGHTS)}"',
                     font=("Inter", 16, "italic"), text_color=ACCENT,
                     wraplength=900, justify="center").pack(pady=(0, 20))

    # ─────────────────────────────────────────────────────────────────────
    #  SETTINGS
    # ─────────────────────────────────────────────────────────────────────
    def _show_settings(self):
        win = ctk.CTkToplevel(self)
        win.title("Settings")
        win.configure(fg_color=BG)
        win.grab_set()
        win.resizable(False, False)
        _center_win(win, 480, 360)

        ctk.CTkLabel(win, text="⚙  Settings",
                     font=("Inter", 20, "bold"), text_color=TEXT).pack(pady=(28, 16))
        card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=16)
        card.pack(fill="x", padx=36, pady=8)
        ctk.CTkLabel(card, text="Update display name",
                     font=("Inter", 13), text_color=MUTED, anchor="w").pack(fill="x", padx=22, pady=(18, 6))
        ne = ctk.CTkEntry(card, placeholder_text="New name",
                           width=400, height=46, corner_radius=12,
                           font=("Inter", 13), fg_color=SURFACE)
        ne.pack(padx=22)
        ne.insert(0, self.user_name)
        msg = ctk.CTkLabel(card, text="", font=("Inter", 12))
        msg.pack(pady=(8, 4))

        def _save():
            n = ne.get().strip()
            if n:
                self.user_name = n
                conn = sqlite3.connect("soulsync.db")
                conn.execute("UPDATE users SET name=? WHERE user_code=?",
                             (n, self.user_code))
                conn.commit(); conn.close()
                msg.configure(text="✓  Saved!", text_color=GREEN)
        GlowButton(card, text="Save", width=400, height=46,
                   glow_color=ACCENT, command=_save).pack(padx=22, pady=(4, 20))

        ctk.CTkLabel(win, text="Press F11 to toggle fullscreen",
                     font=("Inter", 11), text_color=MUTED).pack(pady=12)

    # ─────────────────────────────────────────────────────────────────────
    #  HISTORY WINDOW
    # ─────────────────────────────────────────────────────────────────────
    def _show_history(self, history):
        win = ctk.CTkToplevel(self)
        win.title("Assessment History")
        win.configure(fg_color=BG)
        win.grab_set()
        _center_win(win, 1080, 720)

        ctk.CTkLabel(win, text="📈  Assessment History",
                     font=("Inter", 24, "bold"), text_color=TEXT).pack(pady=(24, 2))
        ctk.CTkLabel(win, text=f"Last {len(history)} sessions  ·  {self.user_name}",
                     font=("Inter", 13), text_color=MUTED).pack(pady=(0, 14))

        rows = list(reversed(history))
        xs   = list(range(1, len(rows)+1))

        fig = Figure(figsize=(10, 4.8), facecolor=CARD)
        fig.patch.set_facecolor(CARD)
        ax = fig.add_subplot(111, facecolor=CARD)

        # Severity zones
        ax.axhspan(0,  5, alpha=0.06, color=GREEN,  zorder=0)
        ax.axhspan(5, 10, alpha=0.06, color=YELLOW, zorder=0)
        ax.axhspan(10, 20, alpha=0.05, color=ORANGE, zorder=0)
        ax.axhspan(20, 27, alpha=0.05, color=RED,    zorder=0)

        gad_vals = [r[0] for r in rows]
        phq_vals = [r[1] for r in rows]
        pss_vals = [r[2] for r in rows]

        ax.fill_between(xs, gad_vals, alpha=0.12, color=ACCENT)
        ax.fill_between(xs, phq_vals, alpha=0.12, color=ACCENT2)
        ax.fill_between(xs, pss_vals, alpha=0.12, color=ACCENT3)
        ax.plot(xs, gad_vals, "o-", color=ACCENT,  label="Anxiety (GAD-7)",    lw=2.5, ms=7, zorder=3)
        ax.plot(xs, phq_vals, "s-", color=ACCENT2, label="Depression (PHQ-9)", lw=2.5, ms=7, zorder=3)
        ax.plot(xs, pss_vals, "^-", color=ACCENT3, label="Stress (PSS-4)",     lw=2.5, ms=7, zorder=3)

        # Annotate last point
        for vals, col in [(gad_vals, ACCENT), (phq_vals, ACCENT2), (pss_vals, ACCENT3)]:
            if vals:
                ax.annotate(str(vals[-1]), (xs[-1], vals[-1]),
                            textcoords="offset points", xytext=(6, 4),
                            color=col, fontsize=10, fontweight="bold")

        ax.set_facecolor(CARD)
        ax.tick_params(colors=MUTED, labelsize=10)
        for sp in ax.spines.values(): sp.set_color(BORDER)
        ax.set_xlabel("Session", color=MUTED, fontsize=11)
        ax.set_ylabel("Score", color=MUTED, fontsize=11)
        ax.set_title(f"Wellness Trends — {self.user_name}", color=TEXT, fontsize=14, pad=12)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"#{i}" for i in xs], color=MUTED)
        ax.legend(facecolor=SURFACE, edgecolor=BORDER, labelcolor=MUTED, fontsize=10)
        ax.grid(axis="y", color=BORDER, linestyle="--", alpha=0.4)
        ax.set_ylim(0, 30)
        fig.tight_layout(pad=2.2)

        ch = FigureCanvasTkAgg(fig, master=win)
        ch.draw()
        ch.get_tk_widget().pack(padx=28, pady=(0, 12), fill="both", expand=True)

        # Session table
        tbl_frame = ctk.CTkScrollableFrame(win, fg_color="transparent", height=160)
        tbl_frame.pack(fill="x", padx=28, pady=(0, 18))

        hdr = ctk.CTkFrame(tbl_frame, fg_color=SURFACE, corner_radius=8)
        hdr.pack(fill="x", pady=(0, 2))
        for col_name in ["#", "Date", "GAD-7", "Anxiety Sev",
                          "PHQ-9", "Depression Sev", "PSS-4", "Stress Sev", "Overall"]:
            ctk.CTkLabel(hdr, text=col_name, font=("Inter", 11, "bold"),
                         text_color=MUTED, width=100).pack(side="left", padx=2)

        for i, r in enumerate(reversed(rows)):
            rf = ctk.CTkFrame(tbl_frame, fg_color=CARD if i%2==0 else SURFACE, corner_radius=6)
            rf.pack(fill="x", pady=1)
            vals = [str(len(rows)-i), r[6][:10] if r[6] else "-",
                    str(r[0]), r[3], str(r[1]), r[4], str(r[2]), r[5], r[7] or "-"]
            for j, v in enumerate(vals):
                tc = sev_color(v) if j in (3, 5, 7) else TEXT
                ctk.CTkLabel(rf, text=v, font=("Inter", 11),
                             text_color=tc, width=100).pack(side="left", padx=2)

    # ─────────────────────────────────────────────────────────────────────
    #  ASSESSMENT
    # ─────────────────────────────────────────────────────────────────────
    def _start_assessment(self):
        self.answers = []
        self.q_index = 0
        self._show_question()

    def _show_question(self):
        self._clear()

        if self.q_index >= len(ALL_QUESTIONS):
            self._finish()
            return

        q     = ALL_QUESTIONS[self.q_index]
        total = len(ALL_QUESTIONS)
        pct   = self.q_index / total
        col   = q["color"]
        scale = q["scale"]
        sect  = q["section"]

        self._bg(45)

        # Progress bar
        tk.Frame(self, bg=BORDER, height=6).place(x=0, y=0, relwidth=1)
        tk.Frame(self, bg=col, height=6).place(
            x=0, y=0, width=int(self._W() * max(0.01, pct)))

        # Section stepper
        stepper = ctk.CTkFrame(self, fg_color="transparent")
        stepper.place(relx=0.5, y=20, anchor="center")
        sect_map = [("🧠", "GAD-7", ACCENT), ("💙", "PHQ-9", ACCENT2), ("🌊", "PSS-4", ACCENT3)]
        for s_icon, s_name, s_col in sect_map:
            active = sect == s_name
            ctk.CTkLabel(stepper,
                         text=f"{'●' if active else '○'}  {s_icon} {s_name}",
                         font=("Inter", 12, "bold" if active else "normal"),
                         text_color=s_col if active else MUTED,
                         fg_color="transparent").pack(side="left", padx=14)

        # Counter
        ctk.CTkLabel(self, text=f"Q {self.q_index+1} / {total}",
                     font=("Inter", 13), text_color=MUTED,
                     fg_color="transparent").place(relx=0.97, y=22, anchor="e")

        # Section badge
        badge = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=10)
        badge.place(x=36, y=46)
        ctk.CTkLabel(badge, text=f"{q['icon']}  {sect}",
                     font=("Inter", 13, "bold"), text_color=col,
                     padx=14, pady=8).pack()

        # Card
        cW = min(960, int(self._W() * 0.72))
        cH = 540
        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=32,
                            width=cW, height=cH)
        card.place(relx=0.5,rely=0.5,anchor="center")  # off-screen, will slide in
        card.pack_propagate(False)

        # Card top strip
        ctk.CTkFrame(card, fg_color=col, height=6, corner_radius=3).pack(fill="x")

        # Sub-question number
        sub_qs = len(GAD_Qs) if sect == "GAD-7" else (len(PHQ_Qs) if sect == "PHQ-9" else len(PSS_Qs))
        num_lbl_f = ctk.CTkFrame(card, fg_color="transparent")
        num_lbl_f.pack(pady=(18, 0))
        ctk.CTkLabel(num_lbl_f,
                     text=f"Question {q['idx']+1} of {sub_qs}  —  {sect}",
                     font=("Inter", 11), text_color=MUTED,
                     fg_color=SURFACE, padx=14, pady=4,
                     corner_radius=8).pack()

        # Question text
        ctk.CTkLabel(card, text=q["text"],
                     font=("Inter", 24, "bold"), text_color=TEXT,
                     wraplength=cW - 90, justify="center").pack(pady=(18, 6))

        hint_map = {
            "GAD-7": "Over the last 2 weeks, how often have you been bothered by this?",
            "PHQ-9": "Over the last 2 weeks, how often have you been bothered by this?",
            "PSS-4": "In the last month, how often have you felt this way?"
        }
        ctk.CTkLabel(card, text=hint_map[sect],
                     font=("Inter", 12), text_color=MUTED).pack(pady=(0, 18))

        # Answer buttons
        for i, opt in enumerate(scale):
            self._make_answer_btn(card, opt, i, col, cW)

        # Quote
        ctk.CTkLabel(card, text=f'✦  "{random.choice(THOUGHTS)}"',
                     font=("Inter", 11, "italic"), text_color=MUTED,
                     wraplength=cW - 90, justify="center").pack(pady=(12, 0))

        # Slide card in
        self._sc_step(card, float(self._W()))

        # Back button
        if self.q_index > 0:
            GlowButton(self, text="← Back", width=120, height=40,
                       glow_color=SURFACE, font=("Inter", 13),
                       command=self._go_back).place(x=36, rely=0.93, anchor="w")

        # Quit button
        GlowButton(self, text="✕  Quit", width=104, height=36,
                   glow_color=SURFACE, font=("Inter", 12),
                   command=self._show_dashboard).place(relx=0.97, rely=0.95, anchor="e")

    def _make_answer_btn(self, parent, text, value, col, cW):
        safe = text.replace("\n", " ")

        def on_enter(e, b):
            b.configure(fg_color=_darken(col, 10), border_color=col)

        def on_leave(e, b):
            b.configure(fg_color=SURFACE, border_color=BORDER)

        btn = ctk.CTkButton(
            parent, text=safe,
            width=cW - 90, height=54, corner_radius=14,
            fg_color=SURFACE, hover_color=_darken(col, 10),
            text_color=TEXT, font=("Inter", 14),
            border_width=1, border_color=BORDER,
            anchor="center",
            command=lambda v=value: self._record_answer(v))
        btn.pack(padx=45, pady=4)
        btn.bind("<Enter>", lambda e, b=btn: on_enter(e, b))
        btn.bind("<Leave>", lambda e, b=btn: on_leave(e, b))

    def _record_answer(self, value):
        self.answers.append(value)
        self.q_index += 1
        self._show_question()

    def _go_back(self):
        if self.q_index > 0 and self.answers:
            self.q_index -= 1
            self.answers.pop()
            self._show_question()

    # ─────────────────────────────────────────────────────────────────────
    #  SCORE & SAVE
    # ─────────────────────────────────────────────────────────────────────
    def _finish(self):
        gad_ans = self.answers[:7]
        phq_ans = self.answers[7:16]
        pss_ans = self.answers[16:20]

        gad = sum(gad_ans)
        phq = sum(phq_ans)
        pss = pss4_score(pss_ans) if len(pss_ans) == 4 else sum(pss_ans)

        gad_sev  = eval_anxiety(gad)
        phq_sev  = eval_depression(phq)
        pss_sev  = eval_stress(pss)
        severity = classify(phq, gad)
        analysis = generate_analysis(phq, gad)
        rec      = get_resources(severity)
        crisis   = len(phq_ans) >= 9 and phq_ans[8] >= 2

        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        conn = sqlite3.connect("soulsync.db")
        conn.execute(
            "INSERT INTO screenings(user_code,ts,gad_score,phq_score,pss_score,"
            "gad_sev,phq_sev,pss_sev,severity,analysis,recommendation) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (self.user_code, ts, gad, phq, pss,
             gad_sev, phq_sev, pss_sev, severity, analysis, rec))
        conn.commit()

        if severity in ("Severe", "Critical"):
            conn.execute("INSERT INTO alerts(user_code,severity) VALUES(?,?)",
                         (self.user_code, severity))
            conn.commit()
        conn.close()

        self._show_results(gad, phq, pss, gad_sev, phq_sev, pss_sev,
                           severity, analysis, rec, crisis, ts)

    # ─────────────────────────────────────────────────────────────────────
    #  RESULTS
    # ─────────────────────────────────────────────────────────────────────
    def _show_results(self, gad, phq, pss, gad_sev, phq_sev, pss_sev,
                      severity, analysis, rec, crisis, ts):
        self._clear()
        self._bg(40)

        outer = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                        scrollbar_button_color=BORDER,
                                        scrollbar_fg_color=SURFACE)
        outer.place(x=0, y=0, relwidth=1, relheight=1)

        # Header
        ctk.CTkLabel(outer, text="✦  Your Results",
                     font=("Inter", 44, "bold"), text_color=TEXT).pack(pady=(38, 4))
        ctk.CTkLabel(outer, text=f"Completed {ts}  ·  GAD-7 · PHQ-9 · PSS-4",
                     font=("Inter", 13), text_color=MUTED).pack()

        ov_col = sev_color(severity)
        ctk.CTkLabel(outer, text=f"Overall Severity: {severity}",
                     font=("Inter", 20, "bold"), text_color=ov_col).pack(pady=(8, 0))

        # Crisis box
        if crisis:
            alert = ctk.CTkFrame(outer, fg_color="#1c0810", corner_radius=20)
            alert.pack(fill="x", padx=88, pady=(20, 8))
            ctk.CTkFrame(alert, fg_color=RED, height=4, corner_radius=2).pack(fill="x")
            ctk.CTkLabel(alert, text="🆘  Immediate Support Recommended",
                         font=("Inter", 18, "bold"), text_color=RED).pack(pady=(20, 6))
            ctk.CTkLabel(alert,
                         text="Your responses indicate frequent thoughts of self-harm. Please reach out right away.",
                         font=("Inter", 13), text_color=MUTED,
                         wraplength=800, justify="center").pack()
            crow = ctk.CTkFrame(alert, fg_color="transparent")
            crow.pack(pady=(12, 22))
            for lbl, url in [
                ("📞 iCall: 9152987821",       "tel:9152987821"),
                ("📞 Vandrevala: 1860-2662-345","tel:18602662345"),
                ("🌐 IASP Crisis Centres",      "https://www.iasp.info/resources/Crisis_Centres/"),
            ]:
                GlowButton(crow, text=lbl, width=250, height=42,
                           glow_color="#7a0028",
                           command=lambda u=url: webbrowser.open(u)).pack(side="left", padx=8)

        # Score cards
        sc_f = ctk.CTkFrame(outer, fg_color="transparent")
        sc_f.pack(fill="x", padx=88, pady=(20, 8))
        sc_f.columnconfigure((0, 1, 2), weight=1, uniform="sc")

        for i, (icon, label, sev, score, max_s, col) in enumerate([
            ("🧠", "Anxiety",    gad_sev, gad, 21, ACCENT),
            ("💙", "Depression", phq_sev, phq, 27, ACCENT2),
            ("🌊", "Stress",     pss_sev, pss, 16, ACCENT3),
        ]):
            sc = sev_color(sev)
            adv_col, adv_text = ADVICE.get(sev, (MUTED, ""))
            c = ctk.CTkFrame(sc_f, fg_color=CARD, corner_radius=24)
            c.grid(row=0, column=i, padx=10, sticky="nsew")
            ctk.CTkFrame(c, fg_color=col, height=6, corner_radius=3).pack(fill="x")
            ctk.CTkLabel(c, text=icon, font=("Inter", 46)).pack(pady=(22, 4))
            ctk.CTkLabel(c, text=label, font=("Inter", 14), text_color=MUTED).pack()
            ctk.CTkLabel(c, text=str(score), font=("Inter", 58, "bold"), text_color=sc).pack()
            ctk.CTkLabel(c, text=f"out of {max_s}", font=("Inter", 12), text_color=MUTED).pack()
            sp_f = ctk.CTkFrame(c, fg_color=SURFACE, corner_radius=12)
            sp_f.pack(padx=20, pady=(12, 6), fill="x")
            ctk.CTkLabel(sp_f, text=sev, font=("Inter", 14, "bold"), text_color=sc).pack(pady=(10, 2))
            ctk.CTkLabel(sp_f, text=adv_text, font=("Inter", 11), text_color=MUTED,
                         wraplength=230, justify="center").pack(pady=(2, 10))

        # Charts
        self._embed_charts(outer, gad, phq, pss, gad_sev, phq_sev, pss_sev)

        # AI Analysis
        ai_c = ctk.CTkFrame(outer, fg_color=CARD, corner_radius=20)
        ai_c.pack(fill="x", padx=88, pady=(8, 8))
        ctk.CTkFrame(ai_c, fg_color=ACCENT4, height=4, corner_radius=2).pack(fill="x")
        ctk.CTkLabel(ai_c, text="🤖  AI Emotional Analysis",
                     font=("Inter", 16, "bold"), text_color=ACCENT4, anchor="w").pack(fill="x", padx=26, pady=(18, 8))
        ctk.CTkLabel(ai_c, text=analysis, font=("Inter", 13), text_color=TEXT,
                     wraplength=1200, justify="left", anchor="w").pack(fill="x", padx=26, pady=(0, 20))

        # Recommendations
        rec_c = ctk.CTkFrame(outer, fg_color=CARD, corner_radius=20)
        rec_c.pack(fill="x", padx=88, pady=(0, 8))
        ctk.CTkFrame(rec_c, fg_color=ACCENT2, height=4, corner_radius=2).pack(fill="x")
        ctk.CTkLabel(rec_c, text="💡  Recommended Support & Resources",
                     font=("Inter", 16, "bold"), text_color=ACCENT2, anchor="w").pack(fill="x", padx=26, pady=(18, 8))
        ctk.CTkLabel(rec_c, text=rec, font=("Inter", 12), text_color=TEXT,
                     wraplength=1200, justify="left", anchor="w").pack(fill="x", padx=26, pady=(0, 22))

        # Actions
        act = ctk.CTkFrame(outer, fg_color="transparent")
        act.pack(pady=(14, 8))
        GlowButton(act, text="🏠  Dashboard",           width=188, height=54,
                   glow_color=ACCENT,  command=self._show_dashboard).pack(side="left", padx=7)
        GlowButton(act, text="↩  Retake",               width=160, height=54,
                   glow_color=SURFACE, command=self._start_assessment).pack(side="left", padx=7)
        GlowButton(act, text="📄  Download PDF",         width=200, height=54,
                   glow_color=ACCENT4,
                   command=lambda: self._generate_pdf_now(
                       gad, phq, pss, gad_sev, phq_sev, pss_sev,
                       severity, analysis, rec, ts)).pack(side="left", padx=7)
        GlowButton(act, text="📧  Email Report",          width=175, height=54,
                   glow_color=ACCENT2,
                   command=lambda: self._email_dialog(
                       gad, phq, pss, gad_sev, phq_sev, pss_sev,
                       severity, analysis, rec, ts)).pack(side="left", padx=7)

        # Disclaimer
        ctk.CTkLabel(outer,
                     text="⚠  This assessment is a screening tool, not a clinical diagnosis. "
                          "Results are for personal reflection only. Always consult a qualified professional.",
                     font=("Inter", 11), text_color=MUTED, justify="center").pack(pady=(10, 40))

    # ─────────────────────────────────────────────────────────────────────
    #  CHARTS
    # ─────────────────────────────────────────────────────────────────────
    def _embed_charts(self, parent, gad, phq, pss, gad_sev, phq_sev, pss_sev):
        frame = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=24)
        frame.pack(fill="x", padx=88, pady=(8, 8))
        ctk.CTkLabel(frame, text="📊  Score Analytics",
                     font=("Inter", 15, "bold"), text_color=TEXT, anchor="w").pack(
                     fill="x", padx=26, pady=(18, 0))

        fig = Figure(figsize=(14, 5.2), facecolor=CARD)
        fig.patch.set_facecolor(CARD)

        # ── Radar ────────────────────────────────────────────────────────────
        ax1 = fig.add_subplot(131, polar=True, facecolor=CARD)
        cats   = ["Anxiety\n(GAD-7)", "Depression\n(PHQ-9)", "Stress\n(PSS-4)"]
        normed = [gad/21, phq/27, pss/16]
        N      = 3
        angles = [n/N * 2*math.pi for n in range(N)] + [0]
        vals   = normed + [normed[0]]

        for z_thresh, z_col, z_a in [(1.0, RED, 0.07), (0.7, ORANGE, 0.07), (0.4, YELLOW, 0.07)]:
            ax1.fill(angles, [z_thresh]*4, color=z_col, alpha=z_a)
        ax1.plot(angles, vals, color=ACCENT, linewidth=2.5, zorder=5)
        ax1.fill(angles, vals, color=ACCENT, alpha=0.28, zorder=4)
        ax1.scatter(angles[:-1], normed,
                    color=[ACCENT, ACCENT2, ACCENT3], s=55, zorder=6)
        ax1.set_xticks(angles[:-1])
        ax1.set_xticklabels(cats, color=MUTED, size=9)
        ax1.set_yticklabels([])
        ax1.set_ylim(0, 1)
        ax1.spines["polar"].set_color(BORDER)
        ax1.grid(color=BORDER, linewidth=0.7)
        ax1.set_title("Wellness Radar", color=TEXT, pad=16, fontsize=11)
        ax1.set_facecolor(CARD)

        # ── Donut gauges ──────────────────────────────────────────────────────
        ax2 = fig.add_subplot(132, facecolor=CARD)
        ax2.set_aspect("equal")
        ax2.axis("off")
        ax2.set_title("Score Gauges", color=TEXT, fontsize=11, pad=8)
        gauge_data = [
            (gad, 21, ACCENT,  "Anxiety",    gad_sev),
            (phq, 27, ACCENT2, "Depression", phq_sev),
            (pss, 16, ACCENT3, "Stress",     pss_sev),
        ]
        for j, (val, mx, col, lbl, sev) in enumerate(gauge_data):
            cx = 0.17 + j * 0.33
            cy = 0.50
            frac = val / mx
            sc = sev_color(sev)
            theta1, theta2 = 90, 90 - frac * 360
            bg_w = mpatches.Wedge((cx, cy), 0.135, 0, 360, width=0.042,
                                   transform=ax2.transAxes, facecolor=BORDER, zorder=2)
            fg_w = mpatches.Wedge((cx, cy), 0.135, theta2, theta1, width=0.042,
                                   transform=ax2.transAxes, facecolor=col, zorder=3)
            ax2.add_patch(bg_w)
            ax2.add_patch(fg_w)
            ax2.text(cx, cy+0.025, f"{val}", ha="center", va="center",
                     color=sc, fontsize=13, fontweight="bold", transform=ax2.transAxes)
            ax2.text(cx, cy-0.115, lbl, ha="center", va="center",
                     color=MUTED, fontsize=9, transform=ax2.transAxes)
            ax2.text(cx, cy-0.20, sev.split()[0], ha="center", va="center",
                     color=sc, fontsize=8, fontweight="bold", transform=ax2.transAxes)

        # ── Horizontal breakdown with thresholds ──────────────────────────────
        ax3 = fig.add_subplot(133, facecolor=CARD)
        y_pos  = [2, 1, 0]
        scores = [gad, phq, pss]
        maxes  = [21,  27,  16]
        cols   = [ACCENT, ACCENT2, ACCENT3]
        sevs   = [gad_sev, phq_sev, pss_sev]
        ylbls  = ["Anxiety\n(GAD-7)", "Depression\n(PHQ-9)", "Stress\n(PSS-4)"]

        for y, sc, mx, col, sev, yl in zip(y_pos, scores, maxes, cols, sevs, ylbls):
            ax3.barh(y, mx, color=BORDER, height=0.52, zorder=1)
            ax3.barh(y, sc, color=col,   height=0.52, zorder=2)
            ax3.scatter(sc, y, color=sev_color(sev), s=70, zorder=4)
            ax3.text(mx + 0.4, y, f"{sc}/{mx}",
                     va="center", color=sev_color(sev), fontsize=11, fontweight="bold")
            thresholds = (
                [4, 9, 14] if mx == 21 else
                [4, 9, 14, 19] if mx == 27 else [5, 10]
            )
            span = 1 / (len(y_pos) + 0.5)
            for t in thresholds:
                ax3.axvline(t, ymin=(y-0.3+0.5)/(len(y_pos)+0.5),
                            ymax=(y+0.6+0.5)/(len(y_pos)+0.5),
                            color=MUTED, lw=0.7, ls=":", alpha=0.6)

        ax3.set_yticks(y_pos)
        ax3.set_yticklabels(ylbls, color=MUTED, fontsize=9)
        ax3.set_facecolor(CARD)
        ax3.tick_params(colors=MUTED, labelsize=9)
        for sp in ax3.spines.values(): sp.set_color(BORDER)
        ax3.set_title("Score Breakdown", color=TEXT, fontsize=11, pad=8)
        ax3.set_xlim(0, 33)
        ax3.xaxis.set_visible(False)

        fig.tight_layout(pad=2.4)
        ch = FigureCanvasTkAgg(fig, master=frame)
        ch.draw()
        ch.get_tk_widget().pack(fill="both", expand=True, padx=14, pady=(8, 18))

    # ─────────────────────────────────────────────────────────────────────
    #  PDF
    # ─────────────────────────────────────────────────────────────────────
    def _generate_pdf_dialog(self, last_row):
        gad, phq, pss = last_row[0], last_row[1], last_row[2]
        gad_sev, phq_sev, pss_sev = last_row[3], last_row[4], last_row[5]
        ts   = last_row[6] if last_row[6] else datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        sev  = last_row[7] if len(last_row) > 7 else classify(phq, gad)
        ana  = last_row[8] if len(last_row) > 8 else generate_analysis(phq, gad)
        rec  = last_row[9] if len(last_row) > 9 else get_resources(sev)
        self._generate_pdf_now(gad, phq, pss, gad_sev, phq_sev, pss_sev, sev, ana, rec, ts)

    def _generate_pdf_now(self, gad, phq, pss, gad_sev, phq_sev, pss_sev,
                           severity, analysis, recommendation, ts):
        if not HAS_REPORTLAB:
            messagebox.showerror("Missing Library",
                                  "reportlab is not installed.\nRun: pip install reportlab")
            return
        fname = f"SoulSync_Report_{self.user_code}_{ts[:10].replace('-','')}.pdf"
        try:
            _build_pdf(fname, self.user_name, self.user_code, ts,
                       gad, phq, pss, gad_sev, phq_sev, pss_sev,
                       severity, analysis, recommendation)
            messagebox.showinfo("Report Saved",
                                 f"PDF report saved:\n{fname}")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e))

    # ─────────────────────────────────────────────────────────────────────
    #  EMAIL
    # ─────────────────────────────────────────────────────────────────────
    def _email_dialog(self, gad, phq, pss, gad_sev, phq_sev, pss_sev,
                      severity, analysis, rec, ts):
        win = ctk.CTkToplevel(self)
        win.title("Email Report")
        win.configure(fg_color=BG)
        win.grab_set()
        win.resizable(False, False)
        _center_win(win, 540, 460)

        ctk.CTkLabel(win, text="📧  Send Report by Email",
                     font=("Inter", 22, "bold"), text_color=TEXT).pack(pady=(30, 4))
        ctk.CTkLabel(win, text="The PDF report will be generated and attached automatically.",
                     font=("Inter", 12), text_color=MUTED).pack(pady=(0, 18))

        card = ctk.CTkFrame(win, fg_color=CARD, corner_radius=18)
        card.pack(fill="x", padx=42, pady=8)

        fields = {}
        for ph, key, show in [
            ("Your Gmail address (sender)", "sender",  ""),
            ("Gmail App Password",           "apppass", "●"),
            ("Recipient email address",       "to",     ""),
        ]:
            e = ctk.CTkEntry(card, placeholder_text=ph, width=440,
                              height=50, corner_radius=12, font=("Inter", 13),
                              fg_color=SURFACE, show=show)
            e.pack(padx=24, pady=6)
            fields[key] = e

        msg_lbl = ctk.CTkLabel(card, text="", font=("Inter", 12), text_color=MUTED)
        msg_lbl.pack(pady=(4, 0))

        def _send():
            sender  = fields["sender"].get().strip()
            apppass = fields["apppass"].get().strip()
            to      = fields["to"].get().strip()
            if not all([sender, apppass, to]):
                msg_lbl.configure(text="⚠  Please fill all fields", text_color=RED); return
            if not HAS_REPORTLAB:
                msg_lbl.configure(text="⚠  reportlab not installed — run: pip install reportlab",
                                   text_color=RED); return
            fname = f"SoulSync_Report_{self.user_code}.pdf"
            try:
                _build_pdf(fname, self.user_name, self.user_code, ts,
                           gad, phq, pss, gad_sev, phq_sev, pss_sev,
                           severity, analysis, rec)
            except Exception as e:
                msg_lbl.configure(text=f"PDF error: {e}", text_color=RED); return
            try:
                m = EmailMessage()
                m["Subject"] = f"SoulSync Mental Health Report — {self.user_name}"
                m["From"]    = sender
                m["To"]      = to
                m.set_content("Your SoulSync mental health report is attached.")
                with open(fname, "rb") as f:
                    m.add_attachment(f.read(), maintype="application",
                                     subtype="pdf", filename=fname)
                with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                    smtp.login(sender, apppass)
                    smtp.send_message(m)
                msg_lbl.configure(text="✓  Email sent successfully!", text_color=GREEN)
            except Exception as e:
                msg_lbl.configure(text=f"Email error: {e}", text_color=RED)

        GlowButton(card, text="Send Email  →", width=440, height=52,
                   glow_color=ACCENT2, command=_send).pack(padx=24, pady=(14, 22))

        ctk.CTkLabel(win,
                     text="Tip: Use a Gmail App Password, not your main password.\n"
                          "Enable 2FA, then create one at: myaccount.google.com/apppasswords",
                     font=("Inter", 10), text_color=MUTED, justify="center").pack(pady=10)


# ═══════════════════════════════════════════════════════════════════════════════
#  PDF BUILDER
# ═══════════════════════════════════════════════════════════════════════════════
def _build_pdf(fname, name, code, ts, gad, phq, pss,
               gad_sev, phq_sev, pss_sev, severity, analysis, recommendation):
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, HRFlowable)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors as rc
    from reportlab.lib.units import cm

    doc   = SimpleDocTemplate(fname, pagesize=A4,
                               leftMargin=2*cm, rightMargin=2*cm,
                               topMargin=2.2*cm, bottomMargin=2.2*cm)
    elems = []

    AC  = rc.HexColor("#7c6af7")
    AC2 = rc.HexColor("#06b6d4")
    AC3 = rc.HexColor("#f472b6")
    DARK = rc.HexColor("#1e293b")
    GREY = rc.HexColor("#94a3b8")

    t_title = ParagraphStyle("T", fontSize=26, textColor=AC,
                              fontName="Helvetica-Bold", spaceAfter=3)
    t_sub   = ParagraphStyle("S", fontSize=11, textColor=GREY,
                              fontName="Helvetica",      spaceAfter=2)
    t_head  = ParagraphStyle("H", fontSize=14, textColor=AC,
                              fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6)
    t_body  = ParagraphStyle("B", fontSize=11, textColor=DARK,
                              fontName="Helvetica",      spaceAfter=4, leading=17)
    t_sev   = ParagraphStyle("SEV", fontSize=17, fontName="Helvetica-Bold", spaceAfter=14)

    elems.append(Paragraph("SoulSync × MindCheck", t_title))
    elems.append(Paragraph("Mental Health Assessment Report", t_sub))
    elems.append(Paragraph(f"Name: {name}  ·  Code: {code}  ·  Date: {ts}", t_sub))
    elems.append(HRFlowable(width="100%", thickness=2, color=AC, spaceAfter=14))

    sev_col_map = {"Minimal": "#34d399", "Low": "#34d399", "Mild": "#fbbf24",
                   "Moderate": "#fb923c", "Severe": "#f87171", "Critical": "#f87171"}
    sev_c = rc.HexColor(sev_col_map.get(severity.split()[0], "#f87171"))
    t_sev.textColor = sev_c
    elems.append(Paragraph(f"Overall Severity: {severity}", t_sev))

    elems.append(Paragraph("Assessment Scores", t_head))
    tdata = [
        ["Scale", "Score", "Max", "Severity Level"],
        ["GAD-7 — Anxiety",     str(gad), "21", gad_sev],
        ["PHQ-9 — Depression",  str(phq), "27", phq_sev],
        ["PSS-4 — Stress",      str(pss), "16", pss_sev],
    ]
    tbl = Table(tdata, colWidths=[7.5*cm, 2.5*cm, 2.5*cm, 6*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), AC),
        ("TEXTCOLOR",     (0,0), (-1,0), rc.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 11),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [rc.HexColor("#f8fafc"), rc.white]),
        ("GRID",          (0,0), (-1,-1), 0.5, rc.HexColor("#e2e8f0")),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 9),
        ("BOTTOMPADDING", (0,0), (-1,-1), 9),
    ]))
    elems.append(tbl)
    elems.append(Spacer(1, 18))

    elems.append(Paragraph("AI Emotional Analysis", t_head))
    elems.append(Paragraph(analysis, t_body))
    elems.append(Spacer(1, 10))

    elems.append(Paragraph("Recommended Support & Resources", t_head))
    for line in recommendation.split("\n"):
        if line.strip():
            elems.append(Paragraph(line, t_body))
    elems.append(Spacer(1, 22))

    elems.append(HRFlowable(width="100%", thickness=1,
                              color=rc.HexColor("#e2e8f0"), spaceAfter=8))
    t_disc = ParagraphStyle("D", fontSize=9, textColor=GREY,
                             fontName="Helvetica-Oblique")
    elems.append(Paragraph(
        "This assessment is a screening tool, not a clinical diagnosis. "
        "Results are intended to help you reflect — always consult a "
        "qualified professional for medical advice.", t_disc))

    doc.build(elems)


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = SoulSyncApp()
    app.mainloop()