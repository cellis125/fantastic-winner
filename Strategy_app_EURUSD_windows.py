
import inspect
import multiprocessing
import os
import time
import tkinter as tk
from tkinter import messagebox

try:
    import psutil
except Exception:
    psutil = None

from backTest_single import individual_backTest
from backTest_quad_sensitivity import sensitivity_backTest_EURUSD

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def _find_project_root():
    candidates = [os.path.dirname(SCRIPT_DIR), SCRIPT_DIR, os.getcwd(), os.path.dirname(os.getcwd())]
    for base in candidates:
        if os.path.isdir(os.path.join(base, "Scripts")) and os.path.isdir(os.path.join(base, "Datasets")):
            return base
    return os.path.dirname(SCRIPT_DIR)

PROJECT_ROOT = _find_project_root()
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "Scripts")
DATASETS_DIR = os.path.join(PROJECT_ROOT, "Datasets")

EURUSD_STRATEGY_PATH = os.path.join(SCRIPTS_DIR, "EURUSD_strategy_picker.txt")
EURUSD_RATEF_PATH = os.path.join(SCRIPTS_DIR, "EURUSD_rateF.txt")
EURUSD_SENSITIVITY_PATH = os.path.join(SCRIPTS_DIR, "EURUSD_sensitivity.txt")
EURUSD_RAW_DATA_PATH = os.path.join(DATASETS_DIR, "EURUSD_raw_data.csv")

LIVE_SCRIPT_NAME = "main_automate.py"
POLL_INTERVAL_MS = 2000

STRATEGY_LABELS = {5: "Strategy 5", 6: "Strategy 6", 20: "Strategy 20", 21: "Strategy 21", 0: "Paused"}
STRATEGY_HELP = {
    5: "Reverse pair state",
    6: "Reverse pair state",
    20: "Standard pair state",
    21: "Standard pair state",
    0: "No live decision updates",
}

THEMES = {
    "light": {
        "bg": "#F4F6F8", "surface": "#FFFFFF", "surface_alt": "#F7F9FB", "surface_alt_2": "#EEF2F5",
        "border": "#D6DEE6", "border_soft": "#E5EBF0", "text": "#16202A", "text_soft": "#6A7785",
        "accent": "#4E7480", "accent_hover": "#446772", "accent_soft": "#EAF0F2", "accent_soft_text": "#294852",
        "success": "#4C8C6E", "danger": "#BF6B6B", "button_neutral": "#EEF2F5", "button_neutral_hover": "#E4EAF0",
        "entry_bg": "#FFFFFF", "entry_border": "#C8D2DC", "status_bg": "#EEF3F6", "status_fg": "#415564",
        "selected_card_bg": "#EDF3F5", "selected_card_border": "#6F8F99", "selected_title": "#284852",
        "selected_subtitle": "#5C747C", "indicator_ring": "#9AAAB6", "indicator_fill": "#4E7480",
    },
    "dark": {
        "bg": "#0F1418", "surface": "#161C22", "surface_alt": "#1B232B", "surface_alt_2": "#212A33",
        "border": "#2A3540", "border_soft": "#23303A", "text": "#E6ECF2", "text_soft": "#98A6B4",
        "accent": "#557A86", "accent_hover": "#4B6D77", "accent_soft": "#21343A", "accent_soft_text": "#D7E4E7",
        "success": "#5B9578", "danger": "#C97C7C", "button_neutral": "#202830", "button_neutral_hover": "#27313B",
        "entry_bg": "#121920", "entry_border": "#33424F", "status_bg": "#151C23", "status_fg": "#C2CDD7",
        "selected_card_bg": "#1D2B31", "selected_card_border": "#557A86", "selected_title": "#E5EDF1",
        "selected_subtitle": "#A8B9C2", "indicator_ring": "#667786", "indicator_fill": "#6A97A4",
    },
}

def ensure_file(path, default_value):
    if not os.path.exists(path):
        with open(path, "w") as file:
            file.write(str(default_value))

def load_int_file(file_path, default=0):
    try:
        with open(file_path, "r") as file:
            return int(file.read().strip())
    except (FileNotFoundError, ValueError):
        return default

def load_float_file(file_path, default=1.0):
    try:
        with open(file_path, "r") as file:
            return float(file.read().strip())
    except (FileNotFoundError, ValueError):
        return default

def write_int_file(file_path, value):
    with open(file_path, "w") as file:
        file.write(str(int(value)))

def write_float_file(file_path, value):
    with open(file_path, "w") as file:
        file.write(str(float(value)))

def safe_mtime(path):
    try:
        return os.path.getmtime(path)
    except FileNotFoundError:
        return None

def is_script_running(script_name):
    if psutil is None:
        return False
    script_name = script_name.lower()
    for proc in psutil.process_iter(["name", "cmdline"]):
        try:
            cmdline = proc.info.get("cmdline") or []
            joined = " ".join(cmdline).lower()
            if script_name in joined:
                return True
        except Exception:
            pass
    return False

def _run_individual_backTest_with_optional_sensitivity(*args):
    try:
        sig = inspect.signature(individual_backTest)
        if len(sig.parameters) >= 5 or "sensitivity" in sig.parameters:
            return individual_backTest(*args)
        return individual_backTest(*args[:4])
    except Exception:
        return individual_backTest(*args[:4])

def run_in_process(target, *args):
    process = multiprocessing.Process(target=target, args=args)
    process.start()

class ActionButton(tk.Frame):
    def __init__(self, parent, text, command, multiline=False):
        super().__init__(parent, highlightthickness=1, bd=0, relief="flat", cursor="hand2")
        self.command = command
        self.base_bg = "#FFFFFF"
        self.hover_bg = "#F0F0F0"
        self.border = "#CCCCCC"
        self.fg = "#111111"
        self.label = tk.Label(self, text=text, justify="center", anchor="center", padx=12, pady=9,
                              cursor="hand2", font=("Segoe UI", 10, "bold"))
        self.label.pack(fill="both", expand=True)
        for widget in (self, self.label):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<Button-1>", self._on_press)
            widget.bind("<ButtonRelease-1>", self._on_release)
    def set_text(self, text):
        self.label.config(text=text)
    def set_palette(self, bg, fg, hover_bg, border):
        self.base_bg = bg
        self.hover_bg = hover_bg
        self.border = border
        self.fg = fg
        self._apply_current_style(self.base_bg, self.fg)
    def _apply_current_style(self, bg, fg):
        self.configure(bg=bg, highlightbackground=self.border, highlightcolor=self.border)
        self.label.configure(bg=bg, fg=fg)
    def _on_enter(self, _event):
        self._apply_current_style(self.hover_bg, self.fg)
    def _on_leave(self, _event):
        self._apply_current_style(self.base_bg, self.fg)
    def _on_press(self, _event):
        self._apply_current_style(self.hover_bg, self.fg)
    def _on_release(self, event):
        widget = event.widget.winfo_containing(event.x_root, event.y_root)
        inside = widget is not None and (widget == self or widget == self.label or str(widget).startswith(str(self)))
        self._apply_current_style(self.hover_bg if inside else self.base_bg, self.fg)
        if inside and callable(self.command):
            self.command()

class StrategyManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("EURUSD Strategy Manager")
        self.root.geometry("1120x700")
        self.root.minsize(980, 650)

        ensure_file(EURUSD_STRATEGY_PATH, 0)
        ensure_file(EURUSD_RATEF_PATH, 100)
        ensure_file(EURUSD_SENSITIVITY_PATH, 1.0)

        self.theme_name = "dark"
        self.theme = THEMES[self.theme_name]
        self.strategy_var = tk.IntVar(value=load_int_file(EURUSD_STRATEGY_PATH, 0))
        self.ratef_var = tk.StringVar(value=str(load_int_file(EURUSD_RATEF_PATH, 100)))
        self.sensitivity_var = tk.StringVar(value=str(load_float_file(EURUSD_SENSITIVITY_PATH, 1.0)))
        self.status_message_var = tk.StringVar(value="Ready.")
        self.current_strategy_text = tk.StringVar()
        self.current_strategy_subtext = tk.StringVar()
        self.ratef_text = tk.StringVar()
        self.sensitivity_text = tk.StringVar()
        self.last_data_text = tk.StringVar()
        self.engine_status_text = tk.StringVar()
        self.cards = []; self.section_titles = []; self.section_subtitles = []
        self.primary_buttons = []; self.secondary_buttons = []; self.success_buttons = []; self.ghost_buttons = []
        self.entries = []; self.entry_shells = []; self.badges = []; self.summary_boxes = []
        self.summary_titles = []; self.summary_values = []
        self.strategy_cards = {}; self.strategy_titles = {}; self.strategy_subtitles = {}; self.strategy_indicators = {}
        self.summary_grid = None; self.strategy_grid = None; self.strategy_side = None; self.quick_row = None; self.engine_row = None
        self.mtimes = {}; self.engine_running = False
        self._build_ui(); self.apply_theme(); self.refresh_state(force=True); self.schedule_poll()

    def _build_ui(self):
        self.root.grid_columnconfigure(0, weight=1); self.root.grid_rowconfigure(1, weight=1)
        self.header_frame = tk.Frame(self.root); self.header_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 10)); self.header_frame.grid_columnconfigure(0, weight=1)
        title_wrap = tk.Frame(self.header_frame); title_wrap.grid(row=0, column=0, sticky="w")
        t1 = tk.Label(title_wrap, text="EURUSD Strategy Manager", font=("Segoe UI", 19, "bold"), anchor="w"); t1.grid(row=0, column=0, sticky="w"); self.section_titles.append(t1)
        t2 = tk.Label(title_wrap, text="Manage the live strategy, review current parameters, and launch analysis from a cleaner control panel.", font=("Segoe UI", 10), anchor="w", justify="left")
        t2.grid(row=1, column=0, sticky="w", pady=(4, 0)); self.section_subtitles.append(t2)
        self.theme_button = ActionButton(self.header_frame, text="", command=self.toggle_theme); self.theme_button.grid(row=0, column=1, rowspan=2, sticky="e"); self.ghost_buttons.append(self.theme_button)

        self.content_frame = tk.Frame(self.root); self.content_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 12))
        self.content_frame.grid_columnconfigure(0, weight=3, uniform="content_col"); self.content_frame.grid_columnconfigure(1, weight=2, uniform="content_col")
        self.content_frame.grid_rowconfigure(0, weight=0); self.content_frame.grid_rowconfigure(1, weight=1)
        self.live_frame = self._card(self.content_frame); self.live_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.actions_frame = self._card(self.content_frame); self.actions_frame.grid(row=0, column=1, sticky="nsew", pady=(0, 10))
        self.strategy_frame = self._card(self.content_frame); self.strategy_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.analysis_frame = self._card(self.content_frame); self.analysis_frame.grid(row=1, column=1, sticky="nsew")
        self._build_live_card(); self._build_actions_card(); self._build_strategy_card(); self._build_analysis_card()

        self.footer_frame = tk.Frame(self.root); self.footer_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 16)); self.footer_frame.grid_columnconfigure(0, weight=1)
        self.status_message_label = tk.Label(self.footer_frame, textvariable=self.status_message_var, anchor="w", justify="left", font=("Segoe UI", 10), padx=12, pady=9)
        self.status_message_label.grid(row=0, column=0, sticky="ew"); self.badges.append(self.status_message_label)

    def _build_live_card(self):
        self.live_frame.grid_columnconfigure(0, weight=1)
        t = tk.Label(self.live_frame, text="Live state", font=("Segoe UI", 13, "bold"), anchor="w"); t.grid(row=0, column=0, sticky="w"); self.section_titles.append(t)
        s = tk.Label(self.live_frame, text="See what is live before you make a change.", font=("Segoe UI", 10), anchor="w"); s.grid(row=1, column=0, sticky="w", pady=(4, 12)); self.section_subtitles.append(s)
        self.summary_grid = tk.Frame(self.live_frame); self.summary_grid.grid(row=2, column=0, sticky="ew")
        self.summary_grid.grid_columnconfigure(0, weight=1, uniform="summary_col"); self.summary_grid.grid_columnconfigure(1, weight=1, uniform="summary_col")
        self._summary_box(self.summary_grid, 0, 0, "Current strategy", self.current_strategy_text)
        self._summary_box(self.summary_grid, 0, 1, "RateF", self.ratef_text)
        self._summary_box(self.summary_grid, 1, 0, "Sensitivity", self.sensitivity_text)
        self._summary_box(self.summary_grid, 1, 1, "Data feed", self.last_data_text)
        self.engine_row = tk.Frame(self.live_frame); self.engine_row.grid(row=3, column=0, sticky="ew", pady=(12, 0)); self.engine_row.grid_columnconfigure(2, weight=1)
        el = tk.Label(self.engine_row, text="Live engine", font=("Segoe UI", 10, "bold"), anchor="w"); el.grid(row=0, column=0, sticky="w"); self.section_titles.append(el)
        self.status_canvas = tk.Canvas(self.engine_row, width=16, height=16, highlightthickness=0, bd=0); self.status_canvas.grid(row=0, column=1, sticky="w", padx=(10, 6))
        self.status_dot = self.status_canvas.create_oval(2, 2, 14, 14, fill=self.theme["danger"], outline="")
        ev = tk.Label(self.engine_row, textvariable=self.engine_status_text, font=("Segoe UI", 10), anchor="w"); ev.grid(row=0, column=2, sticky="w"); self.section_subtitles.append(ev)
        sn = tk.Label(self.live_frame, textvariable=self.current_strategy_subtext, font=("Segoe UI", 10), justify="left", anchor="w", wraplength=640)
        sn.grid(row=4, column=0, sticky="w", pady=(10, 0)); self.section_subtitles.append(sn)

    def _build_actions_card(self):
        self.actions_frame.grid_columnconfigure(0, weight=1); self.actions_frame.grid_columnconfigure(1, weight=1)
        t = tk.Label(self.actions_frame, text="Parameters", font=("Segoe UI", 13, "bold"), anchor="w"); t.grid(row=0, column=0, columnspan=2, sticky="w"); self.section_titles.append(t)
        s = tk.Label(self.actions_frame, text="Adjust parameters, then apply them.", font=("Segoe UI", 10), anchor="w"); s.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 12)); self.section_subtitles.append(s)
        l1 = tk.Label(self.actions_frame, text="RateF", font=("Segoe UI", 10, "bold"), anchor="w"); l1.grid(row=2, column=0, sticky="w"); self.section_titles.append(l1)
        sh1, e1 = self._entry_field(self.actions_frame, self.ratef_var); sh1.grid(row=3, column=0, sticky="ew", padx=(0, 8), pady=(4, 10)); self.entry_shells.append(sh1); self.entries.append(e1)
        b1 = ActionButton(self.actions_frame, text="Apply RateF", command=self.apply_ratef); b1.grid(row=3, column=1, sticky="ew", pady=(4, 10)); self.primary_buttons.append(b1)
        l2 = tk.Label(self.actions_frame, text="Sensitivity", font=("Segoe UI", 10, "bold"), anchor="w"); l2.grid(row=4, column=0, sticky="w"); self.section_titles.append(l2)
        sh2, e2 = self._entry_field(self.actions_frame, self.sensitivity_var); sh2.grid(row=5, column=0, sticky="ew", padx=(0, 8), pady=(4, 10)); self.entry_shells.append(sh2); self.entries.append(e2)
        b2 = ActionButton(self.actions_frame, text="Apply Sensitivity", command=self.apply_sensitivity); b2.grid(row=5, column=1, sticky="ew", pady=(4, 10)); self.primary_buttons.append(b2)
        lp = tk.Label(self.actions_frame, text="RateF presets", font=("Segoe UI", 10, "bold"), anchor="w"); lp.grid(row=6, column=0, columnspan=2, sticky="w", pady=(2, 8)); self.section_titles.append(lp)
        self.quick_row = tk.Frame(self.actions_frame); self.quick_row.grid(row=7, column=0, columnspan=2, sticky="ew")
        for col in range(3): self.quick_row.grid_columnconfigure(col, weight=1, uniform="preset_col")
        for idx, preset in enumerate((100, 200, 400)):
            btn = ActionButton(self.quick_row, text=f"Preset {preset}", command=lambda p=preset: self.set_ratef_preset(p))
            btn.grid(row=0, column=idx, sticky="ew", padx=(0, 6) if idx < 2 else (0, 0)); self.secondary_buttons.append(btn)

    def _build_strategy_card(self):
        self.strategy_frame.grid_columnconfigure(0, weight=3, uniform="strategy_cols"); self.strategy_frame.grid_columnconfigure(1, weight=2, uniform="strategy_cols")
        self.strategy_frame.grid_rowconfigure(2, weight=1)
        t = tk.Label(self.strategy_frame, text="Live strategy control", font=("Segoe UI", 13, "bold"), anchor="w"); t.grid(row=0, column=0, columnspan=2, sticky="w"); self.section_titles.append(t)
        s = tk.Label(self.strategy_frame, text="Pick the strategy the live engine should follow. The selected option is written directly to the strategy file.", font=("Segoe UI", 10), justify="left", anchor="w", wraplength=560)
        s.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 12)); self.section_subtitles.append(s)
        self.strategy_grid = tk.Frame(self.strategy_frame); self.strategy_grid.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        self.strategy_grid.grid_columnconfigure(0, weight=1, uniform="strategy_grid"); self.strategy_grid.grid_columnconfigure(1, weight=1, uniform="strategy_grid")
        for idx, strategy in enumerate((5, 6, 20, 21, 0)):
            row = idx // 2; col = idx % 2; columnspan = 1; padx = (0, 8) if col == 0 else (8, 0)
            if strategy == 0: row = 2; col = 0; columnspan = 2; padx = (0, 0)
            card = tk.Frame(self.strategy_grid, padx=10, pady=9, cursor="hand2", highlightthickness=1, bd=0)
            card.grid(row=row, column=col, columnspan=columnspan, sticky="nsew", padx=padx, pady=(0, 8)); card.grid_columnconfigure(1, weight=1)
            self.cards.append(card); self.strategy_cards[strategy] = card
            indicator = tk.Canvas(card, width=18, height=18, highlightthickness=0, bd=0, cursor="hand2"); indicator.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 10))
            ring = indicator.create_oval(2, 2, 16, 16, width=2); dot = indicator.create_oval(6, 6, 12, 12, width=0); self.strategy_indicators[strategy] = (indicator, ring, dot)
            tl = tk.Label(card, text=STRATEGY_LABELS[strategy], font=("Segoe UI", 10, "bold"), anchor="w", cursor="hand2"); tl.grid(row=0, column=1, sticky="w"); self.strategy_titles[strategy] = tl
            sl = tk.Label(card, text=STRATEGY_HELP[strategy], font=("Segoe UI", 9), anchor="w", cursor="hand2"); sl.grid(row=1, column=1, sticky="w", pady=(4, 0)); self.strategy_subtitles[strategy] = sl
            for widget in (card, tl, sl, indicator): widget.bind("<Button-1>", lambda _event, s=strategy: self.select_strategy_card(s))
        self.strategy_side = tk.Frame(self.strategy_frame); self.strategy_side.grid(row=2, column=1, sticky="nsew"); self.strategy_side.grid_columnconfigure(0, weight=1)
        st = tk.Label(self.strategy_side, text="Selected strategy", font=("Segoe UI", 10, "bold"), anchor="w"); st.grid(row=0, column=0, sticky="w"); self.section_titles.append(st)
        self.selected_strategy_badge = tk.Label(self.strategy_side, text="", font=("Segoe UI", 15, "bold"), padx=12, pady=10, anchor="w")
        self.selected_strategy_badge.grid(row=1, column=0, sticky="ew", pady=(6, 10)); self.badges.append(self.selected_strategy_badge)
        ab = ActionButton(self.strategy_side, text="Apply selected strategy", command=self.apply_strategy_selection); ab.grid(row=2, column=0, sticky="ew"); self.primary_buttons.append(ab)
        bb = ActionButton(self.strategy_side, text="Backtest selected strategy", command=self.backtest_selected_strategy); bb.grid(row=3, column=0, sticky="ew", pady=(8, 0)); self.secondary_buttons.append(bb)

    def _build_analysis_card(self):
        self.analysis_frame.grid_columnconfigure(0, weight=1, uniform="analysis_cols"); self.analysis_frame.grid_columnconfigure(1, weight=1, uniform="analysis_cols")
        t = tk.Label(self.analysis_frame, text="Backtests and analysis", font=("Segoe UI", 13, "bold"), anchor="w"); t.grid(row=0, column=0, columnspan=2, sticky="w"); self.section_titles.append(t)
        s = tk.Label(self.analysis_frame, text="Launch browser-based analysis from the latest EURUSD data and current parameter files.", font=("Segoe UI", 10), justify="left", anchor="w", wraplength=320)
        s.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 12)); self.section_subtitles.append(s)
        ex = ActionButton(self.analysis_frame, text="Open sensitivity viewer in browser\n(base rateF 100)", command=self.open_sensitivity_explorer, multiline=True)
        ex.grid(row=2, column=0, columnspan=2, sticky="ew"); self.success_buttons.append(ex)
        vn = tk.Label(self.analysis_frame, text="Interactive Plotly slider opens in your browser using the latest EURUSD_raw_data.csv.", font=("Segoe UI", 9), justify="left", anchor="w", wraplength=320)
        vn.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0)); self.section_subtitles.append(vn)
        positions = [(4, 0), (4, 1), (5, 0), (5, 1)]
        for (row, col), strategy in zip(positions, (5, 6, 20, 21)):
            btn = ActionButton(self.analysis_frame, text=f"Backtest {strategy}", command=lambda s=strategy: self.backtest_strategy(s))
            btn.grid(row=row, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0), pady=(10, 0) if row == 4 else (6, 0)); self.secondary_buttons.append(btn)

    def _summary_box(self, parent, row, column, title, value_var):
        box = tk.Frame(parent, padx=12, pady=10)
        box.grid(row=row, column=column, sticky="nsew", padx=(0, 4) if column == 0 else (4, 0), pady=(0, 4) if row == 0 else (0, 0)); self.summary_boxes.append(box)
        tt = tk.Label(box, text=title, font=("Segoe UI", 9, "bold"), anchor="w"); tt.pack(anchor="w"); self.summary_titles.append(tt)
        vv = tk.Label(box, textvariable=value_var, font=("Segoe UI", 11, "bold"), anchor="w"); vv.pack(anchor="w", pady=(6, 0)); self.summary_values.append(vv)

    def _card(self, parent):
        card = tk.Frame(parent, padx=14, pady=14); self.cards.append(card); return card

    def _entry_field(self, parent, variable):
        shell = tk.Frame(parent, highlightthickness=1, bd=0); entry = tk.Entry(shell, textvariable=variable, relief="flat", bd=0, font=("Segoe UI", 10))
        entry.pack(fill="x", expand=True, padx=10, pady=7); return shell, entry

    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"; self.theme = THEMES[self.theme_name]; self.apply_theme(); self.refresh_state(force=True)

    def apply_theme(self):
        t = self.theme; self.theme_button.set_text("Switch to dark" if self.theme_name == "light" else "Switch to light")
        self.root.configure(bg=t["bg"]); self.header_frame.configure(bg=t["bg"]); self.content_frame.configure(bg=t["bg"]); self.footer_frame.configure(bg=t["bg"])
        for child in self.header_frame.winfo_children():
            if isinstance(child, tk.Frame): child.configure(bg=t["bg"])
        for card in self.cards: card.configure(bg=t["surface"], highlightthickness=1, highlightbackground=t["border"], highlightcolor=t["border"], bd=0, relief="flat")
        for frame in (self.summary_grid, self.strategy_grid, self.strategy_side, self.quick_row, self.engine_row):
            if frame is not None: frame.configure(bg=t["surface"])
        for label in self.section_titles: label.configure(bg=label.master.cget("bg"), fg=t["text"])
        for label in self.section_subtitles: label.configure(bg=label.master.cget("bg"), fg=t["text_soft"])
        for box in self.summary_boxes: box.configure(bg=t["surface_alt"], highlightthickness=1, highlightbackground=t["border_soft"], highlightcolor=t["border_soft"], bd=0, relief="flat")
        for label in self.summary_titles: label.configure(bg=label.master.cget("bg"), fg=t["text_soft"])
        for label in self.summary_values: label.configure(bg=label.master.cget("bg"), fg=t["text"])
        for shell in self.entry_shells: shell.configure(bg=t["entry_bg"], highlightbackground=t["entry_border"], highlightcolor=t["entry_border"])
        for entry in self.entries:
            entry.configure(bg=t["entry_bg"], fg=t["text"], insertbackground=t["text"], highlightthickness=0, disabledbackground=t["entry_bg"], disabledforeground=t["text"], selectbackground=t["accent"], selectforeground="#FFFFFF")
        self._style_button_group(self.primary_buttons, t["accent"], "#FFFFFF", t["accent_hover"])
        self._style_button_group(self.secondary_buttons, t["button_neutral"], t["text"], t["button_neutral_hover"])
        self._style_button_group(self.success_buttons, t["accent"], "#FFFFFF", t["accent_hover"])
        self._style_button_group(self.ghost_buttons, t["surface_alt"], t["text"], t["surface_alt_2"])
        for badge in self.badges: badge.configure(bg=t["accent_soft"], fg=t["accent_soft_text"], bd=0, relief="flat", highlightthickness=0)
        if self.status_canvas is not None: self.status_canvas.configure(bg=self.status_canvas.master.cget("bg"))
        self.status_message_label.configure(bg=t["status_bg"], fg=t["status_fg"]); self.highlight_strategy_cards()

    def _style_button_group(self, buttons, bg, fg, active_bg):
        for button in buttons: button.set_palette(bg=bg, fg=fg, hover_bg=active_bg, border=self.theme["border"])

    def set_status_message(self, message): self.status_message_var.set(message)

    def apply_strategy_selection(self):
        strategy = int(self.strategy_var.get()); write_int_file(EURUSD_STRATEGY_PATH, strategy); self.refresh_state(force=True); self.set_status_message(f"Live strategy set to {STRATEGY_LABELS.get(strategy, strategy)}.")

    def select_strategy_card(self, strategy):
        self.strategy_var.set(strategy); self.highlight_strategy_cards()

    def apply_ratef(self):
        raw = self.ratef_var.get().strip()
        try:
            value = int(raw)
            if value <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid RateF", "RateF must be a positive whole number."); return
        write_int_file(EURUSD_RATEF_PATH, value); self.refresh_state(force=True); self.set_status_message(f"RateF updated to {value}.")

    def set_ratef_preset(self, preset): self.ratef_var.set(str(preset)); self.apply_ratef()

    def apply_sensitivity(self):
        raw = self.sensitivity_var.get().strip()
        try: value = float(raw)
        except ValueError:
            messagebox.showerror("Invalid Sensitivity", "Sensitivity must be a number, for example 1.0 or 2.0."); return
        write_float_file(EURUSD_SENSITIVITY_PATH, value); self.refresh_state(force=True); self.set_status_message(f"Sensitivity updated to {value}.")

    def backtest_strategy(self, strategy):
        ratef = load_int_file(EURUSD_RATEF_PATH, 100); sensitivity = load_float_file(EURUSD_SENSITIVITY_PATH, 1.0)
        self.set_status_message(f"Launching backtest for strategy {strategy} with rateF {ratef} and sensitivity {sensitivity}.")
        run_in_process(_run_individual_backTest_with_optional_sensitivity, 1, strategy, ratef, "EURUSD", sensitivity)

    def backtest_selected_strategy(self):
        strategy = int(self.strategy_var.get())
        if strategy == 0:
            messagebox.showinfo("Paused", "The selected live strategy is Pause. Pick a live strategy before launching a strategy backtest."); return
        self.backtest_strategy(strategy)

    def open_sensitivity_explorer(self):
        write_int_file(EURUSD_RATEF_PATH, 100); self.ratef_var.set("100"); self.refresh_state(force=True)
        self.set_status_message("Opening the browser-based sensitivity viewer with base rateF 100."); run_in_process(sensitivity_backTest_EURUSD)

    def refresh_state(self, force=False):
        current_mtimes = {"strategy": safe_mtime(EURUSD_STRATEGY_PATH), "ratef": safe_mtime(EURUSD_RATEF_PATH), "sensitivity": safe_mtime(EURUSD_SENSITIVITY_PATH), "raw": safe_mtime(EURUSD_RAW_DATA_PATH)}
        if not force and current_mtimes == self.mtimes: return
        self.mtimes = current_mtimes
        strategy = load_int_file(EURUSD_STRATEGY_PATH, 0); ratef = load_int_file(EURUSD_RATEF_PATH, 100); sensitivity = load_float_file(EURUSD_SENSITIVITY_PATH, 1.0)
        self.engine_running = is_script_running(LIVE_SCRIPT_NAME)
        self.strategy_var.set(strategy); self.ratef_var.set(str(ratef)); self.sensitivity_var.set(str(sensitivity))
        self.current_strategy_text.set(STRATEGY_LABELS.get(strategy, f"Strategy {strategy}")); self.current_strategy_subtext.set(f"Selected file value: {strategy} · {STRATEGY_HELP.get(strategy, 'No description available.')}")
        self.ratef_text.set(str(ratef)); self.sensitivity_text.set(str(sensitivity)); self.last_data_text.set(self._format_data_age(EURUSD_RAW_DATA_PATH))
        self.engine_status_text.set("Running" if self.engine_running else ("Status unavailable" if psutil is None else "Not running"))
        self.selected_strategy_badge.config(text=STRATEGY_LABELS.get(strategy, f"Strategy {strategy}")); self.highlight_strategy_cards()

    def highlight_strategy_cards(self):
        t = self.theme; selected = int(self.strategy_var.get())
        for strategy, card in self.strategy_cards.items():
            selected_now = strategy == selected
            bg = t["selected_card_bg"] if selected_now else t["surface_alt"]; border = t["selected_card_border"] if selected_now else t["border_soft"]
            title_fg = t["selected_title"] if selected_now else t["text"]; subtitle_fg = t["selected_subtitle"] if selected_now else t["text_soft"]
            card.configure(bg=bg, highlightbackground=border, highlightcolor=border)
            self.strategy_titles[strategy].configure(bg=bg, fg=title_fg); self.strategy_subtitles[strategy].configure(bg=bg, fg=subtitle_fg)
            indicator, ring, dot = self.strategy_indicators[strategy]; indicator.configure(bg=bg)
            indicator.itemconfig(ring, outline=t["indicator_fill"] if selected_now else t["indicator_ring"])
            indicator.itemconfig(dot, fill=t["indicator_fill"] if selected_now else bg, outline=t["indicator_fill"] if selected_now else bg)
        if self.selected_strategy_badge is not None: self.selected_strategy_badge.configure(bg=t["accent_soft"], fg=t["accent_soft_text"])
        if self.status_canvas is not None and self.status_dot is not None: self.status_canvas.itemconfig(self.status_dot, fill=t["success"] if self.engine_running else t["danger"])

    def schedule_poll(self):
        self.refresh_state(force=False); self.root.after(POLL_INTERVAL_MS, self.schedule_poll)

    @staticmethod
    def _format_data_age(path):
        mtime = safe_mtime(path)
        if mtime is None: return "No data file"
        delta_seconds = max(0, int(time.time() - mtime))
        if delta_seconds < 60: return f"{delta_seconds}s ago"
        if delta_seconds < 3600: return f"{delta_seconds // 60}m ago"
        return time.strftime("%b %d, %H:%M:%S", time.localtime(mtime))

if __name__ == "__main__":
    multiprocessing.freeze_support()
    root = tk.Tk()
    app = StrategyManagerApp(root)
    root.mainloop()
