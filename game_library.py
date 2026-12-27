import tkinter as tk

from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from database import list_games, load_game


def open_library(parent, on_load):

    games = list_games()

    if not games:

        messagebox.showinfo(
            "Saved Games",
            "You have no saved games yet.",
            parent=parent
        )

        return

    window = tk.Toplevel(parent)

    window.title("Chess AI — Saved Games")
    window.configure(bg="#111827")

    window.transient(parent)
    window.grab_set()

    tk.Label(
        window,
        text="Saved Games",
        font=("Segoe UI", 22, "bold"),
        bg="#111827",
        fg="white"
    ).pack(pady=15)

    columns = (
        "title",
        "date",
        "color",
        "difficulty",
        "result"
    )

    table = ttk.Treeview(
        window,
        columns=columns,
        show="headings",
        height=12
    )

    headings = [
        ("title", "Game", 160),
        ("date", "Date Saved", 145),
        ("color", "Colour", 70),
        ("difficulty", "Difficulty", 100),
        ("result", "Result", 95)
    ]

    for name, label, width in headings:

        table.heading(name, text=label)

        table.column(
            name,
            width=width,
            anchor="center"
        )

    table.pack(padx=15, pady=10)

    # display all saved games

    for game in games:

        result = game["result"]

        if result == "*":

            result = "Ongoing"

        table.insert(
            "",
            tk.END,
            iid=str(game["id"]),
            values=(
                game["title"],
                game["saved_at"],
                game["player_color"],
                game["difficulty"],
                result
            )
        )

    # restore a selected game

    def resume_game():

        selected = table.selection()

        if not selected:
            return

        game_id = int(selected[0])

        window.destroy()

        on_load(game_id)

    # export the selected game as a pgn file

    def export_game():

        selected = table.selection()

        if not selected:
            return

        game_id = int(selected[0])

        try:

            game = load_game(game_id)

            filename = filedialog.asksaveasfilename(
                parent=window,
                defaultextension=".pgn",
                initialfile=f"game_{game_id}.pgn",
                filetypes=[
                    ("PGN chess games", "*.pgn")
                ]
            )

            if filename:

                Path(filename).write_text(
                    game["pgn"],
                    encoding="utf-8"
                )

                messagebox.showinfo(
                    "Export Complete",
                    "Game exported successfully.",
                    parent=window
                )

        except Exception as error:

            messagebox.showerror(
                "Export Error",
                str(error),
                parent=window
            )

    buttons = tk.Frame(
        window,
        bg="#111827"
    )

    buttons.pack(pady=15)

    ttk.Button(
        buttons,
        text="Open Game",
        command=resume_game
    ).pack(side="left", padx=5)

    ttk.Button(
        buttons,
        text="Export PGN",
        command=export_game
    ).pack(side="left", padx=5)

    ttk.Button(
        buttons,
        text="Close",
        command=window.destroy
    ).pack(side="left", padx=5)
