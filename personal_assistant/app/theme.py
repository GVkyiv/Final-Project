from __future__ import annotations

from tkinter import ttk


def apply_theme(root, density: str = "normal") -> None:
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    if density == "compact":
        base_font = ("Segoe UI", 9)
        padding = 4
        row_height = 22
    else:
        base_font = ("Segoe UI", 10)
        padding = 7
        row_height = 26

    style.configure(".", font=base_font)
    style.configure("TButton", padding=padding)
    style.configure("TEntry", padding=padding)
    style.configure("TCombobox", padding=padding)
    style.configure("TLabel", padding=1)
    style.configure("Treeview", rowheight=row_height)
    style.configure("Treeview.Heading", font=(base_font[0], base_font[1], "bold"))
    root.option_add("*tearOff", False)
