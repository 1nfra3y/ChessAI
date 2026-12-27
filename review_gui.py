import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import chess

from collections import Counter
from analysis import review_game


BACKGROUND = "#111827"
PANEL = "#1F2937"

COLORS = {
    "Best": "#15803D",
    "Good": "#16A34A",
    "Inaccuracy": "#A16207",
    "Mistake": "#C2410C",
    "Blunder": "#DC2626"
}


# format the position evaluation

def format_score(score):

    if score >= 99000:

        return "White mate"

    if score <= -99000:

        return "Black mate"

    return f"{score / 100:+.2f}"


# open the game review window

def open_review(parent, board):

    if not board.move_stack:

        messagebox.showinfo(
            "Game Review",
            "Play at least one move before reviewing.",
            parent=parent
        )

        return

    snapshot = board.copy()

    window = tk.Toplevel(parent)

    window.title("Chess AI — Game Review")
    window.configure(bg=BACKGROUND)

    messages = queue.Queue()
    stop = threading.Event()

    records = []

    selected_index = [None]
    pending_poll = [None]

    tk.Label(
        window,
        text="Game Review",
        font=("Segoe UI", 22, "bold"),
        bg=BACKGROUND,
        fg="white"
    ).pack(pady=12)

    status = tk.StringVar(
        value="Analysing your game..."
    )

    tk.Label(
        window,
        textvariable=status,
        bg=BACKGROUND,
        fg="#93C5FD"
    ).pack(pady=4)

    progress_bar = ttk.Progressbar(
        window,
        maximum=len(snapshot.move_stack),
        length=400
    )

    progress_bar.pack(pady=6)

    # create the game review layout

    container = tk.Frame(
        window,
        bg=BACKGROUND
    )

    container.pack(padx=15, pady=10)

    # create the replay board

    canvas = tk.Canvas(
        container,
        width=320,
        height=320,
        highlightthickness=0
    )

    canvas.grid(
        row=0,
        column=0,
        sticky="n",
        padx=(0, 15)
    )

    # create the move analysis table

    columns = (
        "move",
        "played",
        "best",
        "evaluation",
        "loss",
        "classification"
    )

    table = ttk.Treeview(
        container,
        columns=columns,
        show="headings",
        height=14
    )

    headings = [
        ("move", "Move", 55),
        ("played", "Played", 65),
        ("best", "Best", 65),
        ("evaluation", "Eval", 85),
        ("loss", "Loss (cp)", 75),
        ("classification", "Review", 105)
    ]

    for name, label, width in headings:

        table.heading(
            name,
            text=label
        )

        table.column(
            name,
            width=width,
            anchor="center"
        )

    for classification, color in COLORS.items():

        table.tag_configure(
            classification,
            foreground=color
        )

    table.grid(
        row=0,
        column=1,
        sticky="ns"
    )

    scrollbar = ttk.Scrollbar(
        container,
        orient="vertical",
        command=table.yview
    )

    scrollbar.grid(
        row=0,
        column=2,
        sticky="ns"
    )

    table.configure(
        yscrollcommand=scrollbar.set
    )

    # display details about the selected move

    details = tk.StringVar(
        value="Select a move to replay it."
    )

    tk.Label(
        window,
        textvariable=details,
        bg=BACKGROUND,
        fg="white",
        font=("Segoe UI", 11),
        wraplength=750
    ).pack(pady=6)

    # create the evaluation graph

    tk.Label(
        window,
        text="Position Evaluation — White's Perspective",
        font=("Segoe UI", 13, "bold"),
        bg=BACKGROUND,
        fg="white"
    ).pack(pady=(10, 5))

    graph = tk.Canvas(
        window,
        width=780,
        height=175,
        bg=PANEL,
        highlightthickness=0
    )

    graph.pack(
        fill="x",
        padx=15,
        pady=5
    )

    # display classification statistics

    summary = tk.StringVar(
        value="Move statistics will appear after analysis."
    )

    tk.Label(
        window,
        textvariable=summary,
        bg=BACKGROUND,
        fg="#D1D5DB",
        font=("Segoe UI", 10),
        justify="left",
        wraplength=780
    ).pack(padx=15, pady=12)

    # draw a reviewed board position

    def draw_position(position):

        canvas.delete("all")

        size = 40

        for row in range(8):

            for col in range(8):

                square = chess.square(
                    col,
                    7 - row
                )

                color = (
                    "#F0D9B5"
                    if (row + col) % 2 == 0
                    else "#769656"
                )

                x = col * size
                y = row * size

                canvas.create_rectangle(
                    x, y,
                    x + size,
                    y + size,
                    fill=color,
                    outline=""
                )

                piece = position.piece_at(square)

                if piece:

                    canvas.create_text(
                        x + size / 2,
                        y + size / 2,
                        text=piece.unicode_symbol(),
                        font=("Segoe UI Symbol", 24),
                        fill="#111827"
                    )

    # draw the initial board position

    initial_position = snapshot.copy()

    while initial_position.move_stack:

        initial_position.pop()

    draw_position(initial_position)

    # calculate graph point coordinates

    def graph_coordinates():

        width = max(graph.winfo_width(), 780)
        height = max(graph.winfo_height(), 175)

        left = 45
        right = width - 18

        top = 12
        bottom = height - 30

        count = len(records)

        points = []

        for index, result in enumerate(records):

            score = result["evaluation"] / 100

            # limit the graph to ten pawns in either direction

            score = max(-10, min(10, score))

            if count == 1:

                x = (left + right) / 2

            else:

                x = left + (
                    index / (count - 1)
                ) * (right - left)

            y = top + (
                (10 - score) / 20
            ) * (bottom - top)

            points.append((x, y))

        return points, left, right, top, bottom

    # display the evaluation graph

    def draw_graph(event=None):

        graph.delete("all")

        if not records:

            graph.create_text(
                390, 80,
                text="Waiting for analysis...",
                fill="#D1D5DB"
            )

            return

        points, left, right, top, bottom = (
            graph_coordinates()
        )

        centre = (top + bottom) / 2

        # show the regions favouring white and black

        graph.create_rectangle(
            left, top,
            right, centre,
            fill="#193329",
            outline=""
        )

        graph.create_rectangle(
            left, centre,
            right, bottom,
            fill="#33232A",
            outline=""
        )

        # draw the evaluation scale

        for tick in [10, 5, 0, -5, -10]:

            y = top + (
                (10 - tick) / 20
            ) * (bottom - top)

            graph.create_line(
                left, y,
                right, y,
                fill="#64748B" if tick == 0 else "#374151"
            )

            graph.create_text(
                left - 8,
                y,
                anchor="e",
                text=f"{tick:+d}" if tick else "0",
                fill="white",
                font=("Segoe UI", 9)
            )

        # connect the evaluated positions

        for index in range(len(points) - 1):

            x1, y1 = points[index]
            x2, y2 = points[index + 1]

            graph.create_line(
                x1, y1,
                x2, y2,
                fill="#93C5FD",
                width=2
            )

        # draw individual evaluation points

        for index, (x, y) in enumerate(points):

            classification = records[index]["classification"]

            color = COLORS.get(
                classification,
                "#93C5FD"
            )

            graph.create_oval(
                x - 3, y - 3,
                x + 3, y + 3,
                fill=color,
                outline=""
            )

        # highlight the currently selected move

        if selected_index[0] is not None:

            index = selected_index[0]

            if 0 <= index < len(points):

                x, y = points[index]

                graph.create_line(
                    x, top,
                    x, bottom,
                    fill="#FACC15",
                    dash=(4, 3)
                )

                graph.create_oval(
                    x - 6, y - 6,
                    x + 6, y + 6,
                    fill="#FACC15",
                    outline="white"
                )

        # label the move axis

        graph.create_text(
            left,
            bottom + 14,
            text="1",
            fill="white",
            font=("Segoe UI", 9)
        )

        if len(records) > 1:

            graph.create_text(
                right,
                bottom + 14,
                text=str(len(records)),
                fill="white",
                font=("Segoe UI", 9)
            )

        graph.create_text(
            (left + right) / 2,
            bottom + 14,
            text="Half-moves",
            fill="#D1D5DB",
            font=("Segoe UI", 9)
        )

    # replay a selected move

    def select_move(event=None):

        selected = table.selection()

        if not selected:

            return

        index = int(selected[0])

        result = records[index]

        selected_index[0] = index

        position = chess.Board(
            result["fen"]
        )

        draw_position(position)

        details.set(
            f"{result['color']} played "
            f"{result['played_move']} | "
            f"Best move: {result['best_move']} | "
            f"{result['classification']}"
        )

        draw_graph()

    table.bind(
        "<<TreeviewSelect>>",
        select_move
    )

    # select a move by clicking the graph

    def graph_click(event):

        if not records:

            return

        points, left, right, top, bottom = (
            graph_coordinates()
        )

        if not (left <= event.x <= right):

            return

        index = min(
            range(len(points)),
            key=lambda i: abs(
                points[i][0] - event.x
            )
        )

        table.selection_set(str(index))

        table.see(str(index))

        select_move()

    graph.bind(
        "<Button-1>",
        graph_click
    )

    graph.bind(
        "<Configure>",
        draw_graph
    )

    # summarise both players' move classifications

    def update_summary():

        lines = []

        for color in ["White", "Black"]:

            counts = Counter(
                result["classification"]
                for result in records
                if result["color"] == color
            )

            line = (
                f"{color}: "
                f"Best {counts['Best']} | "
                f"Good {counts['Good']} | "
                f"Inaccuracies {counts['Inaccuracy']} | "
                f"Mistakes {counts['Mistake']} | "
                f"Blunders {counts['Blunder']}"
            )

            lines.append(line)

        summary.set(
            "\n".join(lines)
        )

    # run the game analysis in the background

    def worker():

        try:

            results = review_game(
                snapshot,
                depth=3,
                progress=lambda done, total:
                    messages.put(
                        ("progress", (done, total))
                    ),
                cancelled=stop.is_set
            )

            messages.put(
                ("done", results)
            )

        except Exception as error:

            messages.put(
                ("error", str(error))
            )

    # receive the analysis results

    def poll():

        pending_poll[0] = None

        while True:

            try:

                kind, data = messages.get_nowait()

            except queue.Empty:

                pending_poll[0] = window.after(
                    100,
                    poll
                )

                return

            if kind == "progress":

                done, total = data

                progress_bar["value"] = done

                status.set(
                    f"Analysing move {done} of {total}..."
                )

            elif kind == "done":

                records.extend(data)

                for index, result in enumerate(records):

                    suffix = (
                        "." if result["color"] == "White"
                        else "..."
                    )

                    move_label = (
                        f"{result['number']}{suffix}"
                    )

                    mate_position = (
                        abs(result["evaluation"]) >= 99000
                        or abs(result["best_evaluation"]) >= 99000
                    )

                    loss_text = (
                        "—" if mate_position
                        else result["loss"]
                    )

                    table.insert(
                        "",
                        tk.END,
                        iid=str(index),
                        values=(
                            move_label,
                            result["played_move"],
                            result["best_move"],
                            format_score(result["evaluation"]),
                            loss_text,
                            result["classification"]
                        ),
                        tags=(result["classification"],)
                    )

                status.set(
                    f"Review complete — "
                    f"{len(records)} moves analysed"
                )

                update_summary()

                draw_graph()

                if records:

                    table.selection_set("0")

                    select_move()

                return

            elif kind == "error":

                status.set("Review failed")

                messagebox.showerror(
                    "Review Error",
                    data,
                    parent=window
                )

                return

    # close the review window safely

    def close_review():

        stop.set()

        if pending_poll[0] is not None:

            try:

                window.after_cancel(
                    pending_poll[0]
                )

            except tk.TclError:

                pass

        window.destroy()

    window.protocol(
        "WM_DELETE_WINDOW",
        close_review
    )

    threading.Thread(
        target=worker,
        daemon=True
    ).start()

    pending_poll[0] = window.after(
        100,
        poll
    )
