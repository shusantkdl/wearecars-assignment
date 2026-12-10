"""
WeAreCars - Car Rental Management System
=========================================
A standalone Windows Forms-style desktop application built with tkinter
for WeAreCars, a car rental company based in Sunderland.

Author  : Graduate Software Developer
Version : 1.1.0  (added JSON persistence)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import uuid
import json
import os


# ─────────────────────────────────────────────────────────────────
#  JSON PERSISTENCE
# ─────────────────────────────────────────────────────────────────
DATA_FILE = "bookings.json"


def load_bookings() -> list[dict]:
    """Load bookings from the JSON file.  Returns an empty list if none found."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_bookings() -> None:
    """Persist the global bookings list to the JSON file."""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(bookings, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        messagebox.showerror("Save Error",
                             f"Could not save bookings:\n{exc}")


# ─────────────────────────────────────────────────────────────────
#  GLOBAL DATA STORE  (loaded from JSON on startup)
# ─────────────────────────────────────────────────────────────────
bookings: list[dict] = load_bookings()

# ─────────────────────────────────────────────────────────────────
#  COLOUR / STYLE PALETTE
# ─────────────────────────────────────────────────────────────────
C = {
    "bg"        : "#0F172A",
    "panel"     : "#1E293B",
    "accent"    : "#3B82F6",
    "accent2"   : "#22C55E",
    "text"      : "#F1F5F9",
    "muted"     : "#94A3B8",
    "entry_bg"  : "#334155",
    "success"   : "#22C55E",
    "danger"    : "#EF4444",
    "row_even"  : "#1E293B",
    "row_odd"   : "#172033",
    "border"    : "#334155",
}

FONT_TITLE  = ("Segoe UI", 24, "bold")
FONT_HEAD   = ("Segoe UI", 12, "bold")
FONT_LABEL  = ("Segoe UI", 10)
FONT_ENTRY  = ("Segoe UI", 10)
FONT_BTN    = ("Segoe UI", 10, "bold")
FONT_SMALL  = ("Segoe UI", 9)
FONT_MONO   = ("Consolas", 10)

# ─────────────────────────────────────────────────────────────────
#  PRICING CONSTANTS
# ─────────────────────────────────────────────────────────────────
BASE_RATE = 25          # £ per day
CAR_SURCHARGE = {
    "City Car"   : 0,
    "Family Car" : 50,
    "Sports Car" : 75,
    "SUV"        : 65,
}
FUEL_SURCHARGE = {
    "Petrol"       : 0,
    "Diesel"       : 0,
    "Hybrid"       : 30,
    "Full Electric": 50,
}
EXTRA_MILEAGE_PER_DAY  = 10   # £ per day
EXTRA_BREAKDOWN_PER_DAY = 2    # £ per day

# ─────────────────────────────────────────────────────────────────
#  Car brands/models available for each car type (for future expansion)
# ─────────────────────────────────────────────────────────────────
CAR_BRANDS = {
    "City Car": ["Toyota Yaris", "Honda Jazz", "Hyundai i10"],
    "Family Car": ["Toyota Corolla", "Ford Focus", "Volkswagen Passat"],
    "Sports Car": ["BMW M4", "Audi R8", "Porsche 911"],
    "SUV": ["Range Rover Evoque", "Nissan Qashqai", "Kia Sportage"],
}

# ═══════════════════════════════════════════════════════════════════
#  HELPER UTILITIES
# ═══════════════════════════════════════════════════════════════════

def styled_button(parent, text, command, bg=None, fg=None, width=16, **kw):
    """Return a uniformly styled tk.Button."""
    return tk.Button(
        parent, text=text, command=command,
        bg=bg or C["accent"], fg=fg or C["text"],
        font=FONT_BTN, relief="flat", cursor="hand2",
        padx=12, pady=6, width=width,
        activebackground=C["accent2"], activeforeground=C["bg"],
        **kw
    )


def label_entry(parent, label_text, row, col=0, show=None, width=28):
    """
    Create a Label + Entry pair in a grid.
    Returns the Entry widget so callers can read / set its value.
    """
    tk.Label(parent, text=label_text, bg=C["panel"], fg=C["text"],
             font=FONT_LABEL, anchor="w").grid(
        row=row, column=col, sticky="w", padx=(0, 8), pady=4)
    e = tk.Entry(parent, bg=C["entry_bg"], fg=C["text"],
                 insertbackground=C["text"], relief="flat",
                 font=FONT_ENTRY, width=width, show=show or "")
    e.grid(row=row, column=col + 1, sticky="ew", pady=4)
    return e


def section_header(parent, text):
    """Return a styled section-header Label."""
    return tk.Label(
        parent, text=text, bg=C["panel"], fg=C["accent2"],
        font=FONT_HEAD, anchor="w"
    )


def calculate_total(days: int, car_type: str, fuel_type: str,
                    unlimited_mileage: bool, breakdown_cover: bool) -> float:
    """
    Calculate the total rental cost from the chosen options.

    Formula:
        total = (BASE_RATE × days)
              + CAR_SURCHARGE[car_type]
              + FUEL_SURCHARGE[fuel_type]
              + (EXTRA_MILEAGE_PER_DAY  × days  if unlimited_mileage)
              + (EXTRA_BREAKDOWN_PER_DAY × days  if breakdown_cover)
    """
    total  = BASE_RATE * days
    total += CAR_SURCHARGE.get(car_type, 0)
    total += FUEL_SURCHARGE.get(fuel_type, 0)
    if unlimited_mileage:
        total += EXTRA_MILEAGE_PER_DAY * days
    if breakdown_cover:
        total += EXTRA_BREAKDOWN_PER_DAY * days
    return float(total)

class ConfirmBookingDialog(tk.Toplevel):
    """
    A themed, grid-aligned booking confirmation dialog.

    Usage:
        dlg = ConfirmBookingDialog(parent, summary_rows, total)
        parent.wait_window(dlg)
        if dlg.confirmed:
            ...
    """

    def __init__(self, parent, summary_rows: list[tuple[str, str]], total: float):
        """
        Parameters
        ----------
        parent       : tk widget (the Dashboard window)
        summary_rows : list of (label, value) tuples, e.g.
                       [("Customer", "Jane Smith"), ("Car Type", "SUV"), ...]
        total        : float — the calculated rental total
        """
        super().__init__(parent)
        self.confirmed = False

        self.title("Confirm Booking")
        self.resizable(False, False)
        self.configure(bg=C["bg"])

        # ── Accent top bar (matches the app header) ────────────
        tk.Frame(self, bg=C["accent"], height=5).pack(fill="x")

        # ── Title row ──────────────────────────────────────────
        title_bar = tk.Frame(self, bg=C["bg"], pady=12)
        title_bar.pack(fill="x", padx=24)
        tk.Label(title_bar, text="🚗  Confirm Booking",
                 font=("Georgia", 14, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(side="left")

        # ── Summary card ───────────────────────────────────────
        card = tk.Frame(self, bg=C["panel"],
                        padx=24, pady=20,
                        highlightbackground=C["border"],
                        highlightthickness=1)
        card.pack(padx=24, fill="x")

        section_header(card, "Booking Summary").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        # Render each label/value pair in a two-column grid so
        # colons and values line up perfectly.
        for i, (lbl, val) in enumerate(summary_rows, start=1):
            tk.Label(card, text=lbl,
                     bg=C["panel"], fg=C["muted"],
                     font=FONT_LABEL, anchor="w",
                     width=18).grid(
                row=i, column=0, sticky="w", padx=(0, 4), pady=3)

            tk.Label(card, text=val,
                     bg=C["panel"], fg=C["text"],
                     font=FONT_LABEL, anchor="w").grid(
                row=i, column=1, sticky="w", pady=3)

        # Divider
        sep_row = len(summary_rows) + 1
        tk.Frame(card, bg=C["border"], height=1).grid(
            row=sep_row, column=0, columnspan=2,
            sticky="ew", pady=(10, 8))

        # Total cost highlighted in accent colour
        tk.Label(card, text="Total Cost",
                 bg=C["panel"], fg=C["muted"],
                 font=("Segoe UI", 11, "bold"), anchor="w",
                 width=18).grid(
            row=sep_row + 1, column=0, sticky="w", pady=4)
        tk.Label(card, text=f"£{total:.2f}",
                 bg=C["panel"], fg=C["accent2"],
                 font=("Georgia", 14, "bold"), anchor="w").grid(
            row=sep_row + 1, column=1, sticky="w", pady=4)

        card.columnconfigure(1, weight=1)

        # ── Question label ─────────────────────────────────────
        tk.Label(self,
                 text="Do you want to confirm this booking?",
                 bg=C["bg"], fg=C["muted"],
                 font=FONT_LABEL).pack(pady=(14, 4), padx=24, anchor="w")

        # ── Buttons ────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=C["bg"])
        btn_row.pack(pady=(4, 20), padx=24, anchor="w")

        styled_button(btn_row, "✔  Yes, Confirm",
                      self._on_yes,
                      bg=C["success"], width=18).pack(
            side="left", padx=(0, 10))
        styled_button(btn_row, "✖  Cancel",
                      self._on_no,
                      bg=C["danger"], width=12).pack(side="left")

        # ── Centre on parent ───────────────────────────────────
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        dw = self.winfo_width()
        dh = self.winfo_height()
        x  = px + (pw - dw) // 2
        y  = py + (ph - dh) // 2
        self.geometry(f"+{x}+{y}")

        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_no)

    def _on_yes(self):
        self.confirmed = True
        self.destroy()

    def _on_no(self):
        self.confirmed = False
        self.destroy()


# ═══════════════════════════════════════════════════════════════════
#  1.  SPLASH SCREEN  (displayed for 3 seconds on startup)
# ═══════════════════════════════════════════════════════════════════

class SplashScreen(tk.Toplevel):
    """
    Full-screen splash shown for SPLASH_DURATION ms before the
    login window appears.  Mimics a branded loading screen.
    """
    SPLASH_DURATION = 3000   # milliseconds

    def __init__(self, master):
        super().__init__(master)
        self.overrideredirect(True)          # borderless window

        # ── Centre the splash ──────────────────────────────────
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = 520, 360
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        self.configure(bg=C["bg"])

        # ── Brand logo area ────────────────────────────────────
        tk.Label(self, text="🚗", font=("Segoe UI Emoji", 52),
                 bg=C["bg"], fg=C["accent"]).pack(pady=(45, 0))

        tk.Label(self, text="WeAreCars", font=("Georgia", 32, "bold"),
                 bg=C["bg"], fg=C["text"]).pack()

        tk.Label(self, text="Rental Management System",
                 font=("Segoe UI", 13), bg=C["bg"],
                 fg=C["muted"]).pack(pady=(4, 0))

        tk.Label(
            self,
            text="Login with staff credentials to manage car rental bookings.",
            font=("Segoe UI", 10),
            bg=C["bg"],
            fg=C["muted"]
        ).pack(pady=(8, 0))

        # Decorative horizontal rule
        tk.Frame(self, height=2, bg=C["accent"],
                 width=260).pack(pady=18)

        # Loading bar (simple animated strip)
        self._bar_frame = tk.Frame(self, bg=C["entry_bg"],
                                   width=300, height=8)
        self._bar_frame.pack()
        self._bar = tk.Frame(self._bar_frame, bg=C["accent"],
                             height=8, width=0)
        self._bar.place(x=0, y=0)

        tk.Label(self, text="Version 1.1  ·  © 2025 WeAreCars Ltd",
                 font=FONT_SMALL, bg=C["bg"],
                 fg=C["muted"]).pack(side="bottom", pady=16)

        # ── Animate the loading bar then close ─────────────────
        self._progress = 0
        self._animate()

    def _animate(self):
        """Incrementally widen the loading bar over SPLASH_DURATION."""
        target_width = 300
        steps = 60                              # animation frames
        step_ms = self.SPLASH_DURATION // steps
        step_px = target_width / steps

        if self._progress < steps:
            self._progress += 1
            self._bar.config(width=int(self._progress * step_px))
            self.after(step_ms, self._animate)
        else:
            self.destroy()                      # close splash


# ═══════════════════════════════════════════════════════════════════
#  2.  LOGIN WINDOW
# ═══════════════════════════════════════════════════════════════════

class LoginWindow(tk.Toplevel):
    """
    Staff login screen.
    Fixed credentials: sta001 / givemethekeys123
    Includes show/hide password toggle.
    """

    VALID_USERNAME = "sta001"
    VALID_PASSWORD = "givemethekeys123"

    def __init__(self, master, on_success):
        super().__init__(master)
        self.title("WeAreCars – Staff Login")
        self.resizable(False, False)
        self.configure(bg=C["bg"])
        self.on_success = on_success

        # ── Centre window ──────────────────────────────────────
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = 420, 480
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        self.protocol("WM_DELETE_WINDOW", self.master.destroy)

        self._build_ui()
        self.grab_set()              # modal behaviour

    def _build_ui(self):
        """Construct all login UI elements."""
        # Header
        hdr = tk.Frame(self, bg=C["accent"], height=6)
        hdr.pack(fill="x")

        tk.Label(self, text="🚗  WeAreCars", font=("Georgia", 22, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(pady=(28, 2))
        tk.Label(self, text="Staff Login Portal",
                 font=("Segoe UI", 11), bg=C["bg"],
                 fg=C["muted"]).pack(pady=(0, 24))

        # Form card
        card = tk.Frame(self, bg=C["panel"],
                        padx=34, pady=28,
                        highlightbackground=C["border"],
                        highlightthickness=1)
        card.pack(padx=36, fill="x")

        # ── Username ──────────────────────────────────────────
        tk.Label(card, text="Username", bg=C["panel"],
                 fg=C["text"], font=FONT_LABEL).pack(anchor="w")
        self.username_var = tk.StringVar()
        tk.Entry(card, textvariable=self.username_var,
                 bg=C["entry_bg"], fg=C["text"],
                 insertbackground=C["text"], relief="flat",
                 font=FONT_ENTRY, width=30).pack(fill="x", pady=(4, 14))

        # ── Password ──────────────────────────────────────────
        tk.Label(card, text="Password", bg=C["panel"],
                 fg=C["text"], font=FONT_LABEL).pack(anchor="w")

        pw_row = tk.Frame(card, bg=C["panel"])
        pw_row.pack(fill="x", pady=(4, 6))

        self.password_var = tk.StringVar()
        self.pw_entry = tk.Entry(
            pw_row, textvariable=self.password_var,
            bg=C["entry_bg"], fg=C["text"],
            insertbackground=C["text"], relief="flat",
            font=FONT_ENTRY, show="•"    # masked by default
        )
        self.pw_entry.pack(side="left", fill="x", expand=True)

        # Show / hide password toggle button
        self._show_pw = False
        self.eye_btn = tk.Button(
            pw_row, text="👁", bg=C["entry_bg"], fg=C["muted"],
            relief="flat", cursor="hand2", font=("Segoe UI Emoji", 11),
            command=self._toggle_password,
            activebackground=C["entry_bg"]
        )
        self.eye_btn.pack(side="right", padx=(4, 0))

        # ── Error label ───────────────────────────────────────
        self.err_var = tk.StringVar()
        tk.Label(card, textvariable=self.err_var,
                 bg=C["panel"], fg=C["danger"],
                 font=FONT_SMALL).pack(pady=(6, 0))

        # ── Login button ──────────────────────────────────────
        styled_button(card, "Login", self._attempt_login,
                      width=32).pack(pady=(14, 0), fill="x")

        # Bind Enter key
        self.bind("<Return>", lambda _: self._attempt_login())

        tk.Label(self, text="Contact your administrator if you cannot log in.",
                 font=FONT_SMALL, bg=C["bg"],
                 fg=C["muted"]).pack(pady=14)

    def _toggle_password(self):
        """Toggle password masking on / off."""
        self._show_pw = not self._show_pw
        self.pw_entry.config(show="" if self._show_pw else "•")
        self.eye_btn.config(fg=C["accent2"] if self._show_pw else C["muted"])

    def _attempt_login(self):
        """Validate credentials; open dashboard on success."""
        user = self.username_var.get().strip()
        pw   = self.password_var.get().strip()

        if not user or not pw:
            self.err_var.set("⚠ Please enter both username and password.")
            return

        if user == self.VALID_USERNAME and pw == self.VALID_PASSWORD:
            self.destroy()
            self.on_success()
        else:
            self.err_var.set("✗ Invalid credentials. Please try again.")
            self.password_var.set("")
            self.pw_entry.focus_set()


# ═══════════════════════════════════════════════════════════════════
#  3.  DASHBOARD  (main application window after login)
# ═══════════════════════════════════════════════════════════════════

class Dashboard(tk.Toplevel):
    """
    Main application window.
    Left sidebar holds navigation; right panel shows active view.
    Views: Dashboard Overview | Add Booking | View Bookings |
           Update Booking | Delete Booking
    """

    def __init__(self, master):
        super().__init__(master)
        self.title("WeAreCars – Dashboard")
        self.configure(bg=C["bg"])

        try:
            self.state("zoomed")               # maximise on Windows
        except tk.TclError:
            self.geometry("1200x750")          # fallback size for other systems

        self.protocol("WM_DELETE_WINDOW", self.master.destroy)

        self._active_view = None           # currently displayed frame
        self._build_layout()
        self._show_overview()              # default landing view

    # ─────────────────────────────────────────────────────────────
    #  LAYOUT SKELETON
    # ─────────────────────────────────────────────────────────────

    def _build_layout(self):
        """Create persistent sidebar + main content area."""
        # Top header bar
        hdr = tk.Frame(self, bg=C["accent"], height=50)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="🚗  WeAreCars  |  Rental Management System",
                 font=("Georgia", 14, "bold"),
                 bg=C["accent"], fg=C["text"]).pack(side="left", padx=20)

        self._clock_var = tk.StringVar()
        tk.Label(hdr, textvariable=self._clock_var,
                 font=FONT_SMALL, bg=C["accent"],
                 fg=C["text"]).pack(side="right", padx=20)
        self._tick_clock()

        # Body (sidebar + content)
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True)

        # ── Sidebar ───────────────────────────────────────────
        sidebar = tk.Frame(body, bg=C["panel"], width=210)
        sidebar.pack(fill="y", side="left")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="NAVIGATION",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["panel"], fg=C["muted"],
                 anchor="w").pack(fill="x", padx=18, pady=(24, 8))

        nav_items = [
            ("📊  Overview",       self._show_overview),
            ("➕  Add Booking",    self._show_add_booking),
            ("📋  View Bookings",  self._show_view_bookings),
            ("✏️  Update Booking", self._show_update_booking),
            ("🗑  Delete Booking", self._show_delete_booking),
        ]
        self._nav_buttons = []
        for label, cmd in nav_items:
            b = tk.Button(
                sidebar, text=label, command=cmd,
                bg=C["panel"], fg=C["text"],
                font=("Segoe UI", 10), relief="flat",
                anchor="w", padx=18, pady=10, cursor="hand2",
                activebackground=C["accent"],
                activeforeground=C["text"]
            )
            b.pack(fill="x")
            self._nav_buttons.append(b)

        # Logout at bottom of sidebar
        tk.Frame(sidebar, bg=C["border"], height=1).pack(
            fill="x", padx=12, pady=10)
        styled_button(sidebar, "🔒  Logout", self.master.destroy,
                      bg=C["danger"], width=22).pack(padx=12, pady=4)

        # ── Main content area ─────────────────────────────────
        self.content = tk.Frame(body, bg=C["bg"])
        self.content.pack(fill="both", expand=True, padx=24, pady=20)

    def _tick_clock(self):
        """Update the clock label every second."""
        now = datetime.datetime.now().strftime("%A %d %b %Y   %H:%M:%S")
        self._clock_var.set(now)
        self.after(1000, self._tick_clock)

    def _clear_content(self):
        """Destroy all widgets in the content area."""
        for w in self.content.winfo_children():
            w.destroy()

    # ─────────────────────────────────────────────────────────────
    #  VIEW: OVERVIEW / DASHBOARD
    # ─────────────────────────────────────────────────────────────

    def _show_overview(self):
        self._clear_content()

        tk.Label(self.content, text="Dashboard Overview",
                 font=FONT_TITLE, bg=C["bg"], fg=C["text"]).pack(
            anchor="w", pady=(0, 20))

        kpi_row = tk.Frame(self.content, bg=C["bg"])
        kpi_row.pack(fill="x")

        total_bookings = len(bookings)
        total_revenue  = sum(b["total"] for b in bookings)
        avg_value      = (total_revenue / total_bookings
                          if total_bookings else 0)

        kpis = [
            ("Total Bookings",  str(total_bookings), "📁"),
            ("Total Revenue",   f"£{total_revenue:,.2f}", "💷"),
            ("Avg Booking",     f"£{avg_value:,.2f}", "📈"),
        ]
        for title, value, icon in kpis:
            card = tk.Frame(kpi_row, bg=C["panel"],
                            padx=24, pady=20,
                            highlightbackground=C["border"],
                            highlightthickness=1)
            card.pack(side="left", expand=True, fill="both",
                      padx=(0, 16))
            tk.Label(card, text=icon, font=("Segoe UI Emoji", 26),
                     bg=C["panel"], fg=C["accent"]).pack(anchor="w")
            tk.Label(card, text=value,
                     font=("Georgia", 20, "bold"),
                     bg=C["panel"], fg=C["text"]).pack(anchor="w",
                                                       pady=(4, 2))
            tk.Label(card, text=title, font=FONT_SMALL,
                     bg=C["panel"], fg=C["muted"]).pack(anchor="w")

        analytics_frame = tk.Frame(self.content, bg=C["panel"],
                                   padx=24, pady=20,
                                   highlightbackground=C["border"],
                                   highlightthickness=1)
        analytics_frame.pack(fill="x", pady=(22, 0))

        tk.Label(analytics_frame,
                 text="Analytics — Bookings by Car Type",
                 font=FONT_HEAD, bg=C["panel"],
                 fg=C["accent2"]).pack(anchor="w", pady=(0, 14))

        if not bookings:
            tk.Label(analytics_frame,
                     text="No bookings yet.  Add a booking to see analytics.",
                     font=FONT_LABEL, bg=C["panel"],
                     fg=C["muted"]).pack(anchor="w")
        else:
            counts = {ct: 0 for ct in CAR_SURCHARGE}
            rev_by_type = {ct: 0.0 for ct in CAR_SURCHARGE}
            for b in bookings:
                ct = b.get("car_type", "")
                if ct in counts:
                    counts[ct] += 1
                    rev_by_type[ct] += b["total"]

            max_count = max(counts.values()) or 1
            bar_max_px = 300

            for car_type, count in counts.items():
                row = tk.Frame(analytics_frame, bg=C["panel"])
                row.pack(fill="x", pady=3)

                tk.Label(row, text=f"{car_type:<14}",
                         font=FONT_MONO, bg=C["panel"],
                         fg=C["text"], width=14,
                         anchor="w").pack(side="left")

                bar_w = int((count / max_count) * bar_max_px) or 4
                tk.Frame(row, bg=C["accent"],
                         height=18, width=bar_w).pack(
                    side="left", padx=(8, 8))

                tk.Label(row,
                         text=f"{count} booking(s)   "
                              f"£{rev_by_type[car_type]:,.2f}",
                         font=FONT_SMALL, bg=C["panel"],
                         fg=C["muted"]).pack(side="left")

        recent_frame = tk.Frame(self.content, bg=C["panel"],
                                padx=24, pady=20,
                                highlightbackground=C["border"],
                                highlightthickness=1)
        recent_frame.pack(fill="both", expand=True, pady=(16, 0))

        tk.Label(recent_frame, text="Recent Bookings (last 5)",
                 font=FONT_HEAD, bg=C["panel"],
                 fg=C["accent2"]).pack(anchor="w", pady=(0, 10))

        cols = ("ID", "Customer", "Car Type", "Days", "Total")
        tree = ttk.Treeview(recent_frame, columns=cols,
                            show="headings", height=5)
        self._style_treeview(tree, cols,
                             widths=(120, 180, 120, 60, 80))
        tree.pack(fill="x")

        for b in reversed(bookings[-5:]):
            tree.insert("", "end", values=(
                b["id"][:8] + "…",
                f"{b['first_name']} {b['surname']}",
                b["car_type"], b["days"], f"£{b['total']:.2f}"
            ))

    # ─────────────────────────────────────────────────────────────
    #  VIEW: ADD BOOKING
    # ─────────────────────────────────────────────────────────────

    def _show_add_booking(self):
        self._clear_content()

        tk.Label(self.content, text="Add New Booking",
                 font=FONT_TITLE, bg=C["bg"],
                 fg=C["text"]).pack(anchor="w", pady=(0, 16))

        canvas = tk.Canvas(self.content, bg=C["bg"],
                           highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.content, orient="vertical",
                                  command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        form_outer = tk.Frame(canvas, bg=C["bg"])
        canvas.create_window((0, 0), window=form_outer,
                             anchor="nw")
        form_outer.bind("<Configure>",
                        lambda e: canvas.configure(
                            scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            -1 * (e.delta // 120), "units"))

        left  = tk.Frame(form_outer, bg=C["panel"],
                         padx=24, pady=20,
                         highlightbackground=C["border"],
                         highlightthickness=1)
        right = tk.Frame(form_outer, bg=C["panel"],
                         padx=24, pady=20,
                         highlightbackground=C["border"],
                         highlightthickness=1)
        left.pack(side="left", fill="both",
                  expand=True, padx=(0, 10))
        right.pack(side="left", fill="both",
                   expand=True)

        section_header(left, "Customer Details").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self._fn  = label_entry(left, "First Name *",  1)
        self._sn  = label_entry(left, "Surname *",     2)
        self._adr = label_entry(left, "Address *",     3)
        self._age = label_entry(left, "Age *",         4)

        tk.Label(left, text="Valid Driving Licence *",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).grid(
            row=5, column=0, sticky="w", pady=4)
        self._licence = tk.StringVar(value="")
        lic_frame = tk.Frame(left, bg=C["panel"])
        lic_frame.grid(row=5, column=1, sticky="w")
        for val, lbl in [("Yes", "Yes"), ("No", "No")]:
            tk.Radiobutton(
                lic_frame, text=lbl, variable=self._licence,
                value=val, bg=C["panel"], fg=C["text"],
                selectcolor=C["entry_bg"], font=FONT_LABEL,
                activebackground=C["panel"]
            ).pack(side="left", padx=4)

        left.columnconfigure(1, weight=1)

        section_header(right, "Rental Options").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        tk.Label(right, text="Number of Days * (1–28)",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self._days = tk.Spinbox(
            right, from_=1, to=28, width=6,
            bg=C["entry_bg"], fg=C["text"],
            buttonbackground=C["entry_bg"],
            relief="flat", font=FONT_ENTRY
        )
        self._days.grid(row=1, column=1, sticky="w", pady=4)

        tk.Label(right, text="Car Type *",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).grid(
            row=2, column=0, sticky="w", padx=(0, 8), pady=4)
        self._car_type = ttk.Combobox(
            right, values=list(CAR_SURCHARGE.keys()),
            state="readonly", width=20
        )
        self._car_type.grid(row=2, column=1, sticky="w", pady=4)
        self._car_type.bind("<<ComboboxSelected>>",
                            lambda _: self._update_cost_preview())

        tk.Label(right, text="Fuel Type *",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).grid(
            row=3, column=0, sticky="w", padx=(0, 8), pady=4)
        self._fuel_type = ttk.Combobox(
            right, values=list(FUEL_SURCHARGE.keys()),
            state="readonly", width=20
        )
        self._fuel_type.grid(row=3, column=1, sticky="w", pady=4)
        self._fuel_type.bind("<<ComboboxSelected>>",
                             lambda _: self._update_cost_preview())

        section_header(right, "Optional Extras").grid(
            row=4, column=0, columnspan=2, sticky="w",
            pady=(16, 6))
        self._unlimited_mileage = tk.BooleanVar()
        self._breakdown_cover   = tk.BooleanVar()

        tk.Checkbutton(
            right,
            text=f"Unlimited Mileage  (+£{EXTRA_MILEAGE_PER_DAY}/day)",
            variable=self._unlimited_mileage,
            bg=C["panel"], fg=C["text"], selectcolor=C["entry_bg"],
            activebackground=C["panel"], font=FONT_LABEL,
            command=self._update_cost_preview
        ).grid(row=5, column=0, columnspan=2, sticky="w")

        tk.Checkbutton(
            right,
            text=f"Breakdown Cover  (+£{EXTRA_BREAKDOWN_PER_DAY}/day)",
            variable=self._breakdown_cover,
            bg=C["panel"], fg=C["text"], selectcolor=C["entry_bg"],
            activebackground=C["panel"], font=FONT_LABEL,
            command=self._update_cost_preview
        ).grid(row=6, column=0, columnspan=2, sticky="w")

        self._cost_preview = tk.StringVar(value="Select options to see cost…")
        tk.Label(right, textvariable=self._cost_preview,
                 bg=C["panel"], fg=C["accent2"],
                 font=("Georgia", 12, "bold"),
                 justify="left").grid(
            row=7, column=0, columnspan=2,
            sticky="w", pady=(16, 0))

        right.columnconfigure(1, weight=1)

        self._days.bind("<KeyRelease>",
                        lambda _: self._update_cost_preview())
        self._days.config(command=self._update_cost_preview)

        btn_row = tk.Frame(form_outer, bg=C["bg"])
        btn_row.pack(pady=20, fill="x")
        styled_button(btn_row, "✔  Confirm Booking",
                      self._submit_booking,
                      bg=C["success"], width=24).pack(
            side="left", padx=(0, 10))
        styled_button(btn_row, "✖  Clear Form",
                      self._show_add_booking,
                      bg=C["danger"], width=14).pack(side="left")

    def _update_cost_preview(self):
        """Recalculate and display the live cost breakdown."""
        try:
            days = int(self._days.get())
            if not (1 <= days <= 28):
                raise ValueError
        except ValueError:
            self._cost_preview.set("Enter valid days (1–28) to see cost.")
            return

        car   = self._car_type.get()
        fuel  = self._fuel_type.get()
        if not car or not fuel:
            self._cost_preview.set("Select car type and fuel type.")
            return

        um = self._unlimited_mileage.get()
        bc = self._breakdown_cover.get()

        base     = BASE_RATE * days
        car_s    = CAR_SURCHARGE[car]
        fuel_s   = FUEL_SURCHARGE[fuel]
        mile_s   = EXTRA_MILEAGE_PER_DAY * days if um else 0
        break_s  = EXTRA_BREAKDOWN_PER_DAY * days if bc else 0
        total    = base + car_s + fuel_s + mile_s + break_s

        lines = [
            f"  Base rate :  £{BASE_RATE}/day × {days} days = £{base:.2f}",
            f"  Car type  :  {car} = +£{car_s:.2f}",
            f"  Fuel type :  {fuel} = +£{fuel_s:.2f}",
        ]
        if um:
            lines.append(f"  Unltd. mileage: +£{mile_s:.2f}")
        if bc:
            lines.append(f"  Breakdown cover: +£{break_s:.2f}")
        lines.append(f"\n  ─────────────────────────")
        lines.append(f"  TOTAL  :  £{total:.2f}")

        self._cost_preview.set("\n".join(lines))

    def _submit_booking(self):
        """
        Validate all fields, calculate the final total,
        show the themed ConfirmBookingDialog, persist the booking.
        """
        errors = []

        first_name = self._fn.get().strip()
        surname    = self._sn.get().strip()
        address    = self._adr.get().strip()
        age_str    = self._age.get().strip()
        licence    = self._licence.get()
        days_str   = self._days.get().strip()
        car_type   = self._car_type.get()
        fuel_type  = self._fuel_type.get()
        unlimited  = self._unlimited_mileage.get()
        breakdown  = self._breakdown_cover.get()

        if not first_name:
            errors.append("Customer First Name is required.")
        elif not first_name.isalpha():
            errors.append("Customer First Name must contain alphabets only.")

        if not surname:
            errors.append("Customer Surname is required.")
        elif not surname.isalpha():
            errors.append("Customer Surname must contain alphabets only.")

        if not address:
            errors.append("Customer Address is required.")

        try:
            age = int(age_str)
            if age < 17:
                errors.append("Customer must be at least 17 years old.")
        except ValueError:
            errors.append("Customer Age must be a whole number.")

        if not licence:
            errors.append("Please indicate whether the customer "
                          "holds a valid driving licence.")
        elif licence == "No":
            messagebox.showwarning(
                "Booking Cannot Proceed",
                "The customer does not hold a valid driving licence.\n"
                "The booking cannot be processed.",
                parent=self
            )
            return

        try:
            days = int(days_str)
            if not (1 <= days <= 28):
                errors.append("Number of days must be between 1 and 28.")
        except ValueError:
            errors.append("Number of days must be a whole number.")

        if not car_type:
            errors.append("Please select a car type.")
        if not fuel_type:
            errors.append("Please select a fuel type.")

        if errors:
            messagebox.showerror(
                "Validation Errors",
                "\n".join(f"• {e}" for e in errors),
                parent=self
            )
            return

        total = calculate_total(days, car_type, fuel_type,
                                unlimited, breakdown)

        extras_list = []
        if unlimited:
            extras_list.append("Unlimited Mileage")
        if breakdown:
            extras_list.append("Breakdown Cover")

        # ── Build the aligned summary rows for the custom dialog ──
        summary_rows = [
            ("Customer",  f"{first_name} {surname}"),
            ("Address",   address),
            ("Age",       str(age)),
            ("Licence",   "Valid"),
            ("Car Type",  car_type),
            ("Fuel Type", fuel_type),
            ("Days",      str(days)),
            ("Extras",    ", ".join(extras_list) if extras_list else "None"),
        ]

        # ── Show themed confirmation dialog ───────────────────
        dlg = ConfirmBookingDialog(self, summary_rows, total)
        self.wait_window(dlg)

        if not dlg.confirmed:
            return

        booking_id = str(uuid.uuid4())
        bookings.append({
            "id"                       : booking_id,
            "first_name"               : first_name,
            "surname"                  : surname,
            "address"                  : address,
            "age"                      : age,
            "has_valid_driving_licence": True,
            "days"                     : days,
            "car_type"                 : car_type,
            "fuel_type"                : fuel_type,
            "unlimited_mileage"        : unlimited,
            "breakdown_cover"          : breakdown,
            "total"                    : total,
            "date"                     : datetime.date.today().isoformat(),
        })

        save_bookings()   # ← persist to JSON

        messagebox.showinfo(
            "Booking Confirmed",
            f"Booking added successfully!\n"
            f"Booking ID: {booking_id[:8].upper()}",
            parent=self
        )
        self._show_add_booking()

    # ─────────────────────────────────────────────────────────────
    #  VIEW: VIEW BOOKINGS
    # ─────────────────────────────────────────────────────────────

    def _show_view_bookings(self):
        """Display a table of all current bookings."""
        self._clear_content()

        tk.Label(self.content, text="View All Bookings",
                 font=FONT_TITLE, bg=C["bg"],
                 fg=C["text"]).pack(anchor="w", pady=(0, 16))

        tk.Label(self.content,
                 text=f"Total bookings on record: {len(bookings)}",
                 font=FONT_LABEL, bg=C["bg"],
                 fg=C["muted"]).pack(anchor="w", pady=(0, 8))

        cols = ("ID", "First Name", "Surname", "Car Type",
                "Fuel", "Days", "Extras", "Total", "Date")
        widths = (90, 110, 110, 110, 100, 50, 200, 80, 100)

        frame = tk.Frame(self.content, bg=C["bg"])
        frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(frame, columns=cols, show="headings")
        self._style_treeview(tree, cols, widths)

        vsb = ttk.Scrollbar(frame, orient="vertical",   command=tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        tree.pack(fill="both", expand=True)

        if not bookings:
            tree.insert("", "end",
                        values=("—", "No bookings found",
                                "", "", "", "", "", "", ""))
        else:
            for b in bookings:
                extras = []
                if b["unlimited_mileage"]:
                    extras.append("Unlimited Mileage")
                if b["breakdown_cover"]:
                    extras.append("Breakdown Cover")
                tree.insert("", "end", values=(
                    b["id"][:8].upper(),
                    b["first_name"], b["surname"],
                    b["car_type"], b["fuel_type"],
                    b["days"],
                    ", ".join(extras) or "None",
                    f"£{b['total']:.2f}",
                    b["date"],
                ))

    # ─────────────────────────────────────────────────────────────
    #  VIEW: UPDATE BOOKING
    # ─────────────────────────────────────────────────────────────

    def _show_update_booking(self):
        """Allow staff to select and modify an existing booking."""
        self._clear_content()

        tk.Label(self.content, text="Update Booking",
                 font=FONT_TITLE, bg=C["bg"],
                 fg=C["text"]).pack(anchor="w", pady=(0, 16))

        if not bookings:
            tk.Label(self.content,
                     text="No bookings found.  Please add a booking first.",
                     font=FONT_LABEL, bg=C["bg"],
                     fg=C["muted"]).pack(anchor="w")
            return

        top = tk.Frame(self.content, bg=C["panel"],
                       padx=20, pady=16,
                       highlightbackground=C["border"],
                       highlightthickness=1)
        top.pack(fill="x", pady=(0, 16))

        tk.Label(top, text="Select Booking to Update:",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).pack(side="left", padx=(0, 10))

        booking_labels = [
            f"{b['id'][:8].upper()}  —  {b['first_name']} {b['surname']}"
            for b in bookings
        ]
        self._sel_update = ttk.Combobox(
            top, values=booking_labels, state="readonly", width=40)
        self._sel_update.pack(side="left")

        styled_button(top, "Load", self._load_for_update,
                      width=10).pack(side="left", padx=10)

        self._update_form_frame = tk.Frame(
            self.content, bg=C["panel"],
            padx=24, pady=20,
            highlightbackground=C["border"],
            highlightthickness=1)
        self._update_form_frame.pack(fill="x")

    def _load_for_update(self):
        """Populate the update form with the selected booking."""
        idx = self._sel_update.current()
        if idx < 0:
            messagebox.showwarning("Select Booking",
                                   "Please select a booking first.",
                                   parent=self)
            return

        b = bookings[idx]
        ff = self._update_form_frame
        for w in ff.winfo_children():
            w.destroy()

        section_header(ff, f"Editing Booking: "
                           f"{b['id'][:8].upper()}  —  "
                           f"{b['first_name']} {b['surname']}").grid(
            row=0, column=0, columnspan=4,
            sticky="w", pady=(0, 12))

        tk.Label(ff, text="Days (1–28):", bg=C["panel"],
                 fg=C["text"], font=FONT_LABEL).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        self._u_days = tk.Spinbox(
            ff, from_=1, to=28, width=6,
            bg=C["entry_bg"], fg=C["text"],
            buttonbackground=C["entry_bg"],
            relief="flat", font=FONT_ENTRY
        )
        self._u_days.delete(0, "end")
        self._u_days.insert(0, str(b["days"]))
        self._u_days.grid(row=1, column=1, sticky="w", pady=6)

        tk.Label(ff, text="Car Type:", bg=C["panel"],
                 fg=C["text"], font=FONT_LABEL).grid(
            row=2, column=0, sticky="w", padx=(0, 8), pady=6)
        self._u_car = ttk.Combobox(
            ff, values=list(CAR_SURCHARGE.keys()),
            state="readonly", width=18)
        self._u_car.set(b["car_type"])
        self._u_car.grid(row=2, column=1, sticky="w", pady=6)

        tk.Label(ff, text="Fuel Type:", bg=C["panel"],
                 fg=C["text"], font=FONT_LABEL).grid(
            row=3, column=0, sticky="w", padx=(0, 8), pady=6)
        self._u_fuel = ttk.Combobox(
            ff, values=list(FUEL_SURCHARGE.keys()),
            state="readonly", width=18)
        self._u_fuel.set(b["fuel_type"])
        self._u_fuel.grid(row=3, column=1, sticky="w", pady=6)

        self._u_um = tk.BooleanVar(value=b["unlimited_mileage"])
        self._u_bc = tk.BooleanVar(value=b["breakdown_cover"])
        tk.Checkbutton(
            ff, text="Unlimited Mileage",
            variable=self._u_um, bg=C["panel"], fg=C["text"],
            selectcolor=C["entry_bg"],
            activebackground=C["panel"], font=FONT_LABEL
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=4)
        tk.Checkbutton(
            ff, text="Breakdown Cover",
            variable=self._u_bc, bg=C["panel"], fg=C["text"],
            selectcolor=C["entry_bg"],
            activebackground=C["panel"], font=FONT_LABEL
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=4)

        self._update_idx = idx

        styled_button(ff, "💾  Save Changes",
                      self._save_update,
                      bg=C["success"], width=20).grid(
            row=6, column=0, columnspan=2,
            sticky="w", pady=(16, 0))

        ff.columnconfigure(1, weight=1)

    def _save_update(self):
        """Recalculate total, persist the update, and save to JSON."""
        try:
            days = int(self._u_days.get())
            if not (1 <= days <= 28):
                raise ValueError
        except ValueError:
            messagebox.showerror("Validation",
                                 "Days must be between 1 and 28.",
                                 parent=self)
            return

        car  = self._u_car.get()
        fuel = self._u_fuel.get()
        if not car or not fuel:
            messagebox.showerror("Validation",
                                 "Please select car and fuel type.",
                                 parent=self)
            return

        um = self._u_um.get()
        bc = self._u_bc.get()

        new_total = calculate_total(days, car, fuel, um, bc)

        confirm = messagebox.askyesno(
            "Confirm Update",
            f"Update booking?\n\n"
            f"Days : {days}  |  Car: {car}  |  Fuel: {fuel}\n"
            f"New Total: £{new_total:.2f}",
            parent=self
        )
        if not confirm:
            return

        b = bookings[self._update_idx]
        b["days"]              = days
        b["car_type"]          = car
        b["fuel_type"]         = fuel
        b["unlimited_mileage"] = um
        b["breakdown_cover"]   = bc
        b["total"]             = new_total

        save_bookings()

        messagebox.showinfo("Updated",
                            "Booking updated successfully!",
                            parent=self)
        self._show_update_booking()

    # ─────────────────────────────────────────────────────────────
    #  VIEW: DELETE BOOKING
    # ─────────────────────────────────────────────────────────────

    def _show_delete_booking(self):
        """Allow staff to select and delete a booking."""
        self._clear_content()

        tk.Label(self.content, text="Delete Booking",
                 font=FONT_TITLE, bg=C["bg"],
                 fg=C["text"]).pack(anchor="w", pady=(0, 16))

        if not bookings:
            tk.Label(self.content,
                     text="No bookings on record.",
                     font=FONT_LABEL, bg=C["bg"],
                     fg=C["muted"]).pack(anchor="w")
            return

        card = tk.Frame(self.content, bg=C["panel"],
                        padx=24, pady=24,
                        highlightbackground=C["border"],
                        highlightthickness=1)
        card.pack(fill="x")

        tk.Label(card, text="Select a booking to delete:",
                 bg=C["panel"], fg=C["text"],
                 font=FONT_LABEL).pack(anchor="w", pady=(0, 8))

        booking_labels = [
            f"{b['id'][:8].upper()}  —  "
            f"{b['first_name']} {b['surname']}  "
            f"({b['car_type']},  £{b['total']:.2f})"
            for b in bookings
        ]
        self._sel_delete = ttk.Combobox(
            card, values=booking_labels,
            state="readonly", width=55)
        self._sel_delete.pack(anchor="w", pady=(0, 16))

        styled_button(card, "🗑  Delete Booking",
                      self._confirm_delete,
                      bg=C["danger"], width=20).pack(anchor="w")

    def _confirm_delete(self):
        """Ask for confirmation, remove the booking, and save to JSON."""
        idx = self._sel_delete.current()
        if idx < 0:
            messagebox.showwarning("Select Booking",
                                   "Please select a booking to delete.",
                                   parent=self)
            return

        b = bookings[idx]
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete this booking?\n\n"
            f"Customer  : {b['first_name']} {b['surname']}\n"
            f"Car Type  : {b['car_type']}\n"
            f"Total     : £{b['total']:.2f}\n\n"
            "This action cannot be undone.",
            parent=self
        )
        if confirm:
            bookings.pop(idx)
            save_bookings()
            messagebox.showinfo("Deleted",
                                "Booking deleted successfully.",
                                parent=self)
            self._show_delete_booking()

    # ─────────────────────────────────────────────────────────────
    #  SHARED UTILITY: style ttk.Treeview
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    def _style_treeview(tree: ttk.Treeview,
                        cols: tuple, widths: tuple):
        """Apply WeAreCars colour theme to a Treeview widget."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=C["row_even"],
                        fieldbackground=C["row_even"],
                        foreground=C["text"],
                        rowheight=26,
                        font=FONT_SMALL)
        style.configure("Treeview.Heading",
                        background=C["accent"],
                        foreground=C["text"],
                        font=("Segoe UI", 10, "bold"),
                        relief="flat")
        style.map("Treeview",
                  background=[("selected", C["accent"])],
                  foreground=[("selected", C["text"])])

        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="w")

        tree.tag_configure("odd",  background=C["row_odd"])
        tree.tag_configure("even", background=C["row_even"])


# ═══════════════════════════════════════════════════════════════════
#  APPLICATION ENTRY POINT
# ═══════════════════════════════════════════════════════════════════

def main():
    root = tk.Tk()
    root.withdraw()

    def open_login():
        def open_dashboard():
            Dashboard(root)
        LoginWindow(root, on_success=open_dashboard)

    SplashScreen(root)
    root.after(SplashScreen.SPLASH_DURATION + 100, open_login)

    root.mainloop()


if __name__ == "__main__":
    main()