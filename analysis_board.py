import math
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import tkinter.font as tkfont

import chess
import engine
from evaluation import evaluate_board


LIGHT = "#e9e3d4"
DARK = "#789492"
SELECTED = "#d5cb70"
LAST_MOVE = "#b9c879"
MANUAL_ARROW = "#e9a52b"
ENGINE_ARROW = "#328bc2"
BACKGROUND = "#202832"
PANEL = "#2a3541"
TEXT = "#f0f2f5"
MUTED = "#b3bdc8"


def arrow_points(start, end, square_size):
    # calculate a filled arrow with a broad head and narrower shaft
    x1, y1 = start
    x2, y2 = end
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return ()
    ux = (x2 - x1) / length
    uy = (y2 - y1) / length
    px, py = -uy, ux
    shaft = square_size * 0.105
    head = square_size * 0.24
    head_length = min(square_size * 0.38, length * 0.45)
    neck_x = x2 - ux * head_length
    neck_y = y2 - uy * head_length
    return (
        x1 + px * shaft, y1 + py * shaft,
        neck_x + px * shaft, neck_y + py * shaft,
        neck_x + px * head, neck_y + py * head,
        x2, y2,
        neck_x - px * head, neck_y - py * head,
        neck_x - px * shaft, neck_y - py * shaft,
        x1 - px * shaft, y1 - py * shaft,
    )


def promotion_move(parent, moves):
    # ask which piece to promote to instead of always playing a queen
    if len(moves) == 1:
        return moves[0]
    choice = simpledialog.askstring(
        "Pawn promotion", "Promote to Q, R, B or N:",
        initialvalue="Q", parent=parent
    )
    if choice is None:
        return None
    piece_type = {
        "Q": chess.QUEEN, "R": chess.ROOK,
        "B": chess.BISHOP, "N": chess.KNIGHT
    }.get(choice.strip().upper())
    for move in moves:
        if move.promotion == piece_type:
            return move
    messagebox.showwarning(
        "Invalid promotion", "Choose Q, R, B or N.", parent=parent
    )
    return None


class BoardCanvas(tk.Canvas):
    # shared board renderer and annotation controls for both windows

    def __init__(self, parent, on_click, size=64):
        super().__init__(
            parent, width=size * 8, height=size * 8,
            highlightthickness=0, background=DARK
        )
        self.square_size = size
        self.on_click = on_click
        self.board = chess.Board()
        self.flipped = False
        self.selected = None
        self.targets = set()
        self.last_move = None
        self.recommendation = None
        self.arrows = []
        self.drag_start = None
        self.drag_end = None
        self.position_key = None

        fonts = set(tkfont.families(self))
        self.piece_font = next(
            (name for name in ("Segoe UI Symbol", "DejaVu Sans", "Arial Unicode MS")
             if name in fonts), "TkDefaultFont"
        )

        self.bind("<Button-1>", self._left_click)
        self.bind("<ButtonPress-3>", self._start_arrow)
        self.bind("<B3-Motion>", self._preview_arrow)
        self.bind("<ButtonRelease-3>", self._finish_arrow)
        # middle click provides an alternative on systems with unusual mouse mappings
        self.bind("<ButtonPress-2>", self._start_arrow)
        self.bind("<B2-Motion>", self._preview_arrow)
        self.bind("<ButtonRelease-2>", self._finish_arrow)
        self.bind("<Escape>", lambda event: self.clear_arrows())
        self.redraw()

    def square_at(self, x, y):
        size = self.square_size
        if not (0 <= x < size * 8 and 0 <= y < size * 8):
            return None
        col, row = int(x // size), int(y // size)
        file = 7 - col if self.flipped else col
        rank = row if self.flipped else 7 - row
        return chess.square(file, rank)

    def square_origin(self, square):
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        col = 7 - file if self.flipped else file
        row = rank if self.flipped else 7 - rank
        return col * self.square_size, row * self.square_size

    def square_center(self, square):
        x, y = self.square_origin(square)
        half = self.square_size / 2
        return x + half, y + half

    def set_position(self, board, selected=None, targets=(), last_move=None):
        # arrows are stored as chess squares, so flipping the view preserves them
        key = board.fen(), tuple(board.move_stack)
        if self.position_key is not None and key != self.position_key:
            self.arrows.clear()
            self.drag_start = None
            self.drag_end = None
            self.recommendation = None
        self.position_key = key
        self.board = board
        self.selected = selected
        self.targets = set(targets)
        self.last_move = last_move
        self.redraw()

    def flip(self):
        self.flipped = not self.flipped
        self.redraw()

    def clear_arrows(self):
        self.arrows.clear()
        self.drag_start = None
        self.drag_end = None
        self.redraw()

    def set_recommendation(self, move):
        self.recommendation = move
        self.redraw()

    def _left_click(self, event):
        square = self.square_at(event.x, event.y)
        if square is not None:
            self.on_click(square)

    def _start_arrow(self, event):
        self.focus_set()
        self.drag_start = self.square_at(event.x, event.y)
        self.drag_end = self.drag_start
        self.redraw()
        return "break"

    def _preview_arrow(self, event):
        if self.drag_start is not None:
            self.drag_end = self.square_at(event.x, event.y)
            self.redraw()
        return "break"

    def _finish_arrow(self, event):
        end = self.square_at(event.x, event.y)
        start = self.drag_start
        if start is not None and end is not None and start != end:
            arrow = (start, end)
            # repeating the exact gesture removes an existing arrow
            if arrow in self.arrows:
                self.arrows.remove(arrow)
            else:
                self.arrows.append(arrow)
        self.drag_start = None
        self.drag_end = None
        self.redraw()
        return "break"

    def draw_arrow(self, start, end, color):
        points = arrow_points(
            self.square_center(start), self.square_center(end), self.square_size
        )
        if points:
            # a stippled fill keeps pieces and squares visible underneath
            self.create_polygon(*points, fill=color, outline="", stipple="gray50")

    def redraw(self):
        self.delete("all")
        size = self.square_size
        previous = set()
        if self.last_move:
            previous = {self.last_move.from_square, self.last_move.to_square}

        for square in chess.SQUARES:
            x, y = self.square_origin(square)
            file, rank = chess.square_file(square), chess.square_rank(square)
            color = LIGHT if (file + rank) % 2 else DARK
            if square in previous:
                color = LAST_MOVE
            if square == self.selected:
                color = SELECTED
            if self.board.is_check() and square == self.board.king(self.board.turn):
                color = "#d18c82"
            self.create_rectangle(x, y, x + size, y + size, fill=color, outline="")
            # display file and rank labels in the board's own orientation
            if x == 0:
                self.create_text(
                    x + 4, y + 4, text=str(rank + 1), anchor="nw",
                    fill="#334d50", font=("TkDefaultFont", 9, "bold")
                )
            if y == 7 * size:
                self.create_text(
                    x + size - 4, y + size - 3, text=chess.FILE_NAMES[file],
                    anchor="se", fill="#334d50", font=("TkDefaultFont", 9, "bold")
                )

            if square in self.targets:
                if self.board.piece_at(square):
                    self.create_oval(
                        x + 4, y + 4, x + size - 4, y + size - 4,
                        outline="#526b65", width=3
                    )
                else:
                    radius = size * 0.10
                    cx, cy = self.square_center(square)
                    self.create_oval(
                        cx - radius, cy - radius, cx + radius, cy + radius,
                        fill="#637972", outline=""
                    )

            piece = self.board.piece_at(square)
            if piece:
                cx, cy = self.square_center(square)
                self.create_text(
                    cx, cy - 1, text=piece.unicode_symbol(),
                    font=(self.piece_font, -int(size * 0.78)), fill="#17242b"
                )

        if self.recommendation:
            self.draw_arrow(
                self.recommendation.from_square,
                self.recommendation.to_square, ENGINE_ARROW
            )
        for start, end in self.arrows:
            self.draw_arrow(start, end, MANUAL_ARROW)
        if (self.drag_start is not None and self.drag_end is not None
                and self.drag_start != self.drag_end
                and (self.drag_start, self.drag_end) not in self.arrows):
            self.draw_arrow(self.drag_start, self.drag_end, MANUAL_ARROW)


def search_analysis(board, depth):
    # support the newer search API and the earlier engine if necessary
    if hasattr(engine, "search_position"):
        return engine.search_position(board, depth, tactical=True)
    move = engine.find_best_move(board, depth)
    score = evaluate_board(board)
    return {"move": move, "score": score, "depth": depth}


def configure_styles(root):
    style = ttk.Style(root)
    style.configure("Chess.TFrame", background=BACKGROUND)
    style.configure("ChessPanel.TFrame", background=PANEL)
    style.configure("Chess.TLabel", background=BACKGROUND, foreground=TEXT)
    style.configure("ChessMuted.TLabel", background=BACKGROUND, foreground=MUTED)
    style.configure("ChessPanel.TLabel", background=PANEL, foreground=TEXT)
    style.configure("ChessPanelMuted.TLabel", background=PANEL, foreground=MUTED)
    style.configure("Chess.TButton", padding=(9, 7))


class AnalysisBoard:
    def __init__(self, parent, board=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Chess AI | Analysis Board")
        self.window.configure(background=BACKGROUND)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        configure_styles(self.window)

        self.initial_board = board.copy(stack=True) if board is not None else chess.Board()
        self.board = self.initial_board.copy(stack=True)
        self.selected = None
        self.redo_moves = []
        self.position_version = 0
        self.results = queue.Queue()
        self.busy = False
        self.closed = False
        self.depth = tk.IntVar(value=3)
        self.status = tk.StringVar()
        self.eval_text = tk.StringVar()
        self.recommendation_text = tk.StringVar(value="Select Analyse to get a recommendation.")
        self.details = tk.StringVar(value="")
        self.build()
        self.refresh()
        self.window.after(80, self.poll_results)

    def build(self):
        body = ttk.Frame(self.window, padding=16, style="Chess.TFrame")
        body.grid(sticky="nsew")
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        ttk.Label(
            body, text="Analysis board", font=("TkDefaultFont", 18, "bold"),
            style="Chess.TLabel"
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        board_area = ttk.Frame(body, style="Chess.TFrame")
        board_area.grid(row=1, column=0, sticky="n")
        square_size = max(44, min(68, (self.window.winfo_screenheight() - 170) // 8))
        self.eval_bar = tk.Canvas(
            board_area, width=20, height=square_size * 8,
            highlightthickness=0, background="#181e25"
        )
        self.eval_bar.pack(side="left", padx=(0, 8))
        self.canvas = BoardCanvas(board_area, self.handle_click, size=square_size)
        self.canvas.pack(side="left")

        panel = ttk.Frame(body, padding=15, style="ChessPanel.TFrame")
        panel.grid(row=1, column=1, sticky="nsew", padx=(15, 0))
        ttk.Label(panel, textvariable=self.status, font=("TkDefaultFont", 12, "bold"),
                  wraplength=246, style="ChessPanel.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(panel, textvariable=self.eval_text, font=("TkDefaultFont", 16, "bold"),
                  style="ChessPanel.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Label(panel, text="Engine depth", style="ChessPanelMuted.TLabel").pack(anchor="w")
        ttk.Combobox(panel, textvariable=self.depth, values=(1, 2, 3, 4, 5),
                     state="readonly", width=12).pack(fill="x", pady=(5, 9))
        self.analyse_button = ttk.Button(
            panel, text="Analyse position", command=self.analyse, style="Chess.TButton"
        )
        self.analyse_button.pack(fill="x")
        ttk.Label(panel, textvariable=self.recommendation_text, wraplength=246,
                  style="ChessPanel.TLabel").pack(anchor="w", pady=(12, 6))
        ttk.Label(panel, textvariable=self.details, wraplength=246,
                  style="ChessPanelMuted.TLabel").pack(anchor="w", pady=(0, 12))
        self.history = tk.Listbox(panel, height=8, bg="#1e2832", fg=TEXT,
                                  selectbackground="#487b83", relief="flat",
                                  highlightthickness=0)
        self.history.pack(fill="both", expand=True, pady=(0, 12))
        navigation = ttk.Frame(panel, style="ChessPanel.TFrame")
        navigation.pack(fill="x")
        navigation.columnconfigure((0, 1), weight=1)
        ttk.Button(navigation, text="Undo", command=self.undo, style="Chess.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(navigation, text="Redo", command=self.redo, style="Chess.TButton").grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=3
        )
        for label, command in (
            ("Flip board", self.canvas.flip),
            ("Reset position", self.reset),
            ("Clear arrows", self.canvas.clear_arrows),
        ):
            ttk.Button(panel, text=label, command=command, style="Chess.TButton").pack(fill="x", pady=3)
        ttk.Label(
            body, text="Right-click and drag to draw an amber arrow. Repeat to remove it. Blue = engine.",
            style="ChessMuted.TLabel", wraplength=square_size * 8
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def handle_click(self, square):
        piece = self.board.piece_at(square)
        if self.selected is not None:
            moves = [m for m in self.board.legal_moves
                     if m.from_square == self.selected and m.to_square == square]
            if moves:
                move = promotion_move(self.window, moves)
                if move:
                    self.play_move(move)
                return
        if piece and piece.color == self.board.turn:
            self.selected = None if self.selected == square else square
        else:
            self.selected = None
        self.refresh_board()

    def play_move(self, move):
        if move in self.board.legal_moves:
            self.board.push(move)
            self.redo_moves.clear()
            self.position_changed()

    def position_changed(self):
        self.position_version += 1
        self.selected = None
        self.canvas.clear_arrows()
        self.canvas.set_recommendation(None)
        self.recommendation_text.set("Select Analyse to get a recommendation.")
        self.details.set("")
        self.refresh()

    def undo(self):
        if self.board.move_stack:
            self.redo_moves.append(self.board.pop())
            self.position_changed()

    def redo(self):
        if self.redo_moves:
            move = self.redo_moves.pop()
            if move in self.board.legal_moves:
                self.board.push(move)
                self.position_changed()

    def reset(self):
        self.board = self.initial_board.copy(stack=True)
        self.redo_moves.clear()
        self.position_changed()

    def refresh_board(self):
        targets = [m.to_square for m in self.board.legal_moves if m.from_square == self.selected]
        last = self.board.peek() if self.board.move_stack else None
        self.canvas.set_position(self.board, self.selected, targets, last)

    def update_evaluation(self, score):
        # evaluation is expressed in centipawns from white's perspective
        if abs(score) >= 90000:
            self.eval_text.set("White winning" if score > 0 else "Black winning")
        else:
            self.eval_text.set(f"Evaluation: {score / 100:+.2f}")
        total = self.canvas.square_size * 8
        fraction = (1 + math.tanh(score / 550)) / 2
        self.eval_bar.delete("all")
        self.eval_bar.create_rectangle(0, 0, 20, total, fill="#20262b", outline="")
        self.eval_bar.create_rectangle(
            0, total * (1 - fraction), 20, total, fill="#f1f1e9", outline=""
        )

    def refresh(self):
        self.refresh_board()
        turn = "White" if self.board.turn else "Black"
        outcome = self.board.outcome()
        self.status.set(
            f"Game over: {outcome.result()}" if outcome else
            f"{turn} to move" + (" — check" if self.board.is_check() else "")
        )
        self.update_evaluation(evaluate_board(self.board))
        self.history.delete(0, tk.END)
        history_board = self.board.root()
        for move in self.board.move_stack:
            prefix = f"{history_board.fullmove_number}." if history_board.turn else f"{history_board.fullmove_number}..."
            self.history.insert(tk.END, f"{prefix} {history_board.san(move)}")
            history_board.push(move)
        self.history.yview_moveto(1)

    def analyse(self):
        if self.busy or self.board.is_game_over():
            return
        self.busy = True
        self.analyse_button.configure(state="disabled")
        self.recommendation_text.set("Engine analysing...")
        self.details.set("")
        snapshot = self.board.copy(stack=True)
        depth = self.depth.get()
        token = self.position_version

        def work():
            try:
                result = search_analysis(snapshot, depth)
                self.results.put((token, result, None))
            except Exception as error:
                self.results.put((token, None, str(error)))

        threading.Thread(target=work, daemon=True).start()

    def poll_results(self):
        if self.closed:
            return
        try:
            while True:
                token, result, error = self.results.get_nowait()
                self.busy = False
                self.analyse_button.configure(state="normal")
                # discard calculations for any position that has since changed
                if token != self.position_version:
                    continue
                if error:
                    self.recommendation_text.set("Analysis failed.")
                    self.details.set(error)
                    continue
                move = result.get("move")
                if move and move in self.board.legal_moves:
                    self.canvas.set_recommendation(move)
                    self.recommendation_text.set(f"Recommended: {self.board.san(move)}")
                else:
                    self.canvas.set_recommendation(None)
                    self.recommendation_text.set("No legal recommendation.")
                score = result.get("score")
                if score is not None:
                    self.update_evaluation(score)
                info = [f"Depth {result.get('depth', self.depth.get())}"]
                if result.get("nodes") is not None:
                    info.append(f"{result['nodes']:,} nodes")
                if result.get("time") is not None:
                    info.append(f"{result['time']:.2f} s")
                self.details.set("  |  ".join(info))
        except queue.Empty:
            pass
        self.window.after(80, self.poll_results)

    def close(self):
        self.closed = True
        self.window.destroy()


def open_analysis_board(parent, board=None):
    return AnalysisBoard(parent, board)
