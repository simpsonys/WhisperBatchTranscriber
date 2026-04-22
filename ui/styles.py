from tkinter import ttk
from core.config import (
    BG_COLOR, FG_COLOR, FG_MUTED,
    BUTTON_BG, BUTTON_FG, ACCENT_COLOR, ACCENT_PURPLE, BORDER_COLOR, FIELD_BG,
    BTN_SUCCESS_BG, BTN_SUCCESS_FG, BTN_SUCCESS_ACTIVE,
    BTN_DANGER_BG, BTN_DANGER_FG, BTN_DANGER_ACTIVE,
    BTN_PRIMARY_BG, BTN_PRIMARY_FG, BTN_PRIMARY_ACTIVE,
)

def setup_dark_theme() -> None:
    style = ttk.Style()
    style.theme_use("clam")

    # TFrame / TLabel
    style.configure("TFrame",
        background=BG_COLOR,
        darkcolor=BG_COLOR,
        lightcolor=BG_COLOR,
    )
    style.configure("TLabel",
        background=BG_COLOR,
        foreground=FG_COLOR,
        font=("Segoe UI", 9),
    )
    style.configure("Muted.TLabel",
        background=BG_COLOR,
        foreground=FG_MUTED,
        font=("Segoe UI", 9),
    )

    # LabelFrame — darkcolor/lightcolor 로 Windows 회색 3D 음영 제거
    style.configure("TLabelFrame",
        background=BG_COLOR,
        foreground=ACCENT_COLOR,
        bordercolor=BORDER_COLOR,
        darkcolor=BG_COLOR,
        lightcolor=BG_COLOR,
        borderwidth=1,
        relief="solid",
    )
    style.configure("TLabelFrame.Label",
        background=BG_COLOR,
        foreground=ACCENT_COLOR,
        font=("Segoe UI", 9, "bold"),
        padding=(4, 0),
    )

    # TButton — 기본
    style.configure("TButton",
        background=BUTTON_BG,
        foreground=BUTTON_FG,
        bordercolor=BORDER_COLOR,
        darkcolor=BUTTON_BG,
        lightcolor=BUTTON_BG,
        borderwidth=1,
        relief="flat",
        padding=(10, 6),
        font=("Segoe UI", 9),
    )
    style.map("TButton",
        background=[("active", "#2d333b"), ("pressed", "#1c2128")],
        foreground=[("active", FG_COLOR)],
        bordercolor=[("active", ACCENT_COLOR)],
        darkcolor=[("active", "#2d333b")],
        lightcolor=[("active", "#2d333b")],
    )

    # Success.TButton — Start
    style.configure("Success.TButton",
        background=BTN_SUCCESS_BG,
        foreground=BTN_SUCCESS_FG,
        bordercolor=BTN_SUCCESS_FG,
        darkcolor=BTN_SUCCESS_BG,
        lightcolor=BTN_SUCCESS_BG,
        borderwidth=1,
        relief="flat",
        padding=(10, 6),
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Success.TButton",
        background=[("active", BTN_SUCCESS_ACTIVE), ("pressed", "#196c2e")],
        foreground=[("active", "#ffffff")],
        darkcolor=[("active", BTN_SUCCESS_ACTIVE)],
        lightcolor=[("active", BTN_SUCCESS_ACTIVE)],
    )

    # Danger.TButton — Stop
    style.configure("Danger.TButton",
        background=BTN_DANGER_BG,
        foreground=BTN_DANGER_FG,
        bordercolor=BTN_DANGER_FG,
        darkcolor=BTN_DANGER_BG,
        lightcolor=BTN_DANGER_BG,
        borderwidth=1,
        relief="flat",
        padding=(10, 6),
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Danger.TButton",
        background=[("active", BTN_DANGER_ACTIVE), ("pressed", "#b91c1c")],
        foreground=[("active", "#ffffff")],
        darkcolor=[("active", BTN_DANGER_ACTIVE)],
        lightcolor=[("active", BTN_DANGER_ACTIVE)],
    )

    # Primary.TButton — Save / Load
    style.configure("Primary.TButton",
        background=BTN_PRIMARY_BG,
        foreground=BTN_PRIMARY_FG,
        bordercolor=BTN_PRIMARY_FG,
        darkcolor=BTN_PRIMARY_BG,
        lightcolor=BTN_PRIMARY_BG,
        borderwidth=1,
        relief="flat",
        padding=(10, 6),
        font=("Segoe UI", 9),
    )
    style.map("Primary.TButton",
        background=[("active", BTN_PRIMARY_ACTIVE), ("pressed", "#1158c7")],
        foreground=[("active", "#ffffff")],
        darkcolor=[("active", BTN_PRIMARY_ACTIVE)],
        lightcolor=[("active", BTN_PRIMARY_ACTIVE)],
    )

    # TCombobox
    style.configure("TCombobox",
        fieldbackground=FIELD_BG,
        background=BUTTON_BG,
        foreground=FG_COLOR,
        arrowcolor=ACCENT_COLOR,
        bordercolor=BORDER_COLOR,
        darkcolor=FIELD_BG,
        lightcolor=FIELD_BG,
        borderwidth=1,
        padding=4,
        font=("Segoe UI", 9),
    )
    style.map("TCombobox",
        fieldbackground=[("readonly", FIELD_BG)],
        background=[("readonly", BUTTON_BG)],
        foreground=[("readonly", FG_COLOR)],
        bordercolor=[("focus", ACCENT_COLOR)],
    )

    # TEntry
    style.configure("TEntry",
        fieldbackground=FIELD_BG,
        foreground=FG_COLOR,
        insertcolor=FG_COLOR,
        bordercolor=BORDER_COLOR,
        darkcolor=FIELD_BG,
        lightcolor=FIELD_BG,
        borderwidth=1,
        relief="flat",
        padding=4,
        font=("Segoe UI", 9),
    )
    style.map("TEntry",
        bordercolor=[("focus", ACCENT_COLOR)],
    )

    # TCheckbutton — background를 BG_COLOR로 통일
    style.configure("TCheckbutton",
        background=BG_COLOR,
        foreground=FG_COLOR,
        indicatorcolor=FIELD_BG,
        indicatorbackground=FIELD_BG,
        font=("Segoe UI", 9),
    )
    style.map("TCheckbutton",
        background=[("active", BG_COLOR)],
        foreground=[("active", ACCENT_COLOR)],
        indicatorcolor=[("selected", ACCENT_COLOR)],
    )

    # Treeview
    style.configure("Treeview",
        background=FIELD_BG,
        foreground=FG_COLOR,
        fieldbackground=FIELD_BG,
        bordercolor=BORDER_COLOR,
        darkcolor=FIELD_BG,
        lightcolor=FIELD_BG,
        borderwidth=0,
        rowheight=26,
        font=("Segoe UI", 9),
    )
    style.configure("Treeview.Heading",
        background=BG_COLOR,
        foreground=ACCENT_PURPLE,
        bordercolor=BORDER_COLOR,
        darkcolor=BG_COLOR,
        lightcolor=BG_COLOR,
        borderwidth=1,
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        padding=(6, 6),
    )
    style.map("Treeview",
        background=[("selected", "#1f3452")],
        foreground=[("selected", ACCENT_COLOR)],
    )
    style.map("Treeview.Heading",
        background=[("active", BORDER_COLOR)],
        foreground=[("active", FG_COLOR)],
        darkcolor=[("active", BORDER_COLOR)],
        lightcolor=[("active", BORDER_COLOR)],
    )

    # TScrollbar
    style.configure("TScrollbar",
        background=BUTTON_BG,
        troughcolor=BG_COLOR,
        bordercolor=BG_COLOR,
        darkcolor=BG_COLOR,
        lightcolor=BG_COLOR,
        arrowcolor=FG_MUTED,
        borderwidth=0,
        width=8,
    )
    style.map("TScrollbar",
        background=[("active", BORDER_COLOR)],
        arrowcolor=[("active", ACCENT_COLOR)],
    )

    # TProgressbar
    style.configure("TProgressbar",
        background=ACCENT_COLOR,
        troughcolor=FIELD_BG,
        bordercolor=BG_COLOR,
        darkcolor=ACCENT_COLOR,
        lightcolor=ACCENT_COLOR,
        borderwidth=0,
        thickness=6,
    )
