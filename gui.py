import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

import chess
import chess.pgn

from openings import choose_ai_move, get_opening_name
from review_gui import open_review
from game_library import open_library
from database import save_game, load_game
from analysis_board import (
    BoardCanvas, open_analysis_board, promotion_move, configure_styles,
    BACKGROUND, PANEL, TEXT, MUTED
)


DIFFICULTIES = {
    "Beginner": 1,
    "Easy": 2,
    "Intermediate": 3,
    "Hard": 4,
    "Expert": 5
}


class ChessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chess AI")
        self.root.configure(background=BACKGROUND)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        configure_styles(root)

        self.board = chess.Board()
        self.player_color = chess.WHITE
        self.selected = None
        self.resigned = False
        self.game_title = "Untitled game"
        self.game_id = None
        self.difficulty = tk.StringVar(value="Intermediate")
        self.side = tk.StringVar(value="White")
        self.status = tk.StringVar()
        self.opening = tk.StringVar()
        self.engine_info = tk.StringVar(value="Ready")
        self.results = queue.Queue()
        self.game_version = 0
        self.thinking = False
        self.closed = False
        self.ai_after = None

        self.build()
        self.refresh()
        self.root.after(80, self.poll_results)

    def build(self):
        body = ttk.Frame(self.root, padding=16, style="Chess.TFrame")
        body.grid(sticky="nsew")
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        ttk.Label(
            body, text="Chess AI", font=("TkDefaultFont", 20, "bold"),
            style="Chess.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))
        square_size = max(44, min(70, (self.root.winfo_screenheight() - 172) // 8))
        self.canvas = BoardCanvas(body, self.handle_click, size=square_size)
        self.canvas.grid(row=1, column=0, sticky="n")

        panel = ttk.Frame(body, padding=15, style="ChessPanel.TFrame")
        panel.grid(row=1, column=1, sticky="nsew", padx=(16, 0))
        ttk.Label(
            panel, textvariable=self.status, font=("TkDefaultFont", 13, "bold"),
            wraplength=260, style="ChessPanel.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            panel, textvariable=self.opening, wraplength=260,
            style="ChessPanelMuted.TLabel"
        ).pack(anchor="w", pady=(4, 12))

        config = ttk.Frame(panel, style="ChessPanel.TFrame")
        config.pack(fill="x")
        config.columnconfigure((0, 1), weight=1)
        ttk.Label(config, text="Difficulty", style="ChessPanelMuted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(config, text="Play as", style="ChessPanelMuted.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Combobox(
            config, textvariable=self.difficulty, values=tuple(DIFFICULTIES),
            state="readonly", width=13
        ).grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=(4, 6))
        ttk.Combobox(
            config, textvariable=self.side, values=("White", "Black"),
            state="readonly", width=10
        ).grid(row=1, column=1, sticky="ew", pady=(4, 6))
        ttk.Button(panel, text="New game", command=self.new_game, style="Chess.TButton").pack(fill="x", pady=(0, 9))
        ttk.Label(panel, textvariable=self.engine_info, wraplength=260,
                  style="ChessPanelMuted.TLabel").pack(anchor="w", pady=(0, 9))
        ttk.Label(panel, text="Move history", style="ChessPanel.TLabel").pack(anchor="w")
        self.history = tk.Listbox(
            panel, height=7, bg="#1e2832", fg=TEXT, selectbackground="#487b83",
            relief="flat", highlightthickness=0
        )
        self.history.pack(fill="both", expand=True, pady=(5, 10))

        grid = ttk.Frame(panel, style="ChessPanel.TFrame")
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1)
        for index, (label, command) in enumerate((
            ("Save game", self.save_current_game),
            ("Game library", self.show_library),
            ("Review game", self.review_game),
            ("Analysis board", self.show_analysis),
            ("Flip board", self.canvas.flip),
            ("Clear arrows", self.canvas.clear_arrows),
            ("Export PGN", self.export_pgn),
            ("Resign", self.resign_game),
        )):
            row, col = divmod(index, 2)
            ttk.Button(
                grid, text=label, command=command, style="Chess.TButton"
            ).grid(row=row, column=col, sticky="ew", padx=(0, 4) if col == 0 else (4, 0), pady=3)

        ttk.Label(
            body, text="Left-click to move. Right-click and drag to draw an arrow; repeat to remove it.",
            wraplength=square_size * 8, style="ChessMuted.TLabel"
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def game_over(self):
        return self.resigned or self.board.is_game_over()

    def refresh(self):
        last = self.board.peek() if self.board.move_stack else None
        targets = [m.to_square for m in self.board.legal_moves if m.from_square == self.selected]
        self.canvas.set_position(self.board, self.selected, targets, last)

        if self.resigned:
            winner = "Black" if self.player_color else "White"
            self.status.set(f"Resigned — {winner} wins")
        elif self.board.is_game_over():
            outcome = self.board.outcome()
            self.status.set(f"Game over: {outcome.result()} ({outcome.termination.name.lower().replace('_', ' ')})")
        elif self.thinking:
            self.status.set("AI is thinking...")
        else:
            turn = "White" if self.board.turn else "Black"
            label = "Your turn" if self.board.turn == self.player_color else "AI's turn"
            self.status.set(f"{label} ({turn})" + (" — check" if self.board.is_check() else ""))

        try:
            name = get_opening_name(self.board)
            self.opening.set(f"Opening: {name}" if name else "Opening: —")
        except Exception:
            self.opening.set("Opening: —")

        self.history.delete(0, tk.END)
        copy = self.board.root()
        for move in self.board.move_stack:
            prefix = f"{copy.fullmove_number}." if copy.turn else f"{copy.fullmove_number}..."
            self.history.insert(tk.END, f"{prefix} {copy.san(move)}")
            copy.push(move)
        self.history.yview_moveto(1)

    def handle_click(self, square):
        if self.game_over() or self.thinking or self.board.turn != self.player_color:
            return
        piece = self.board.piece_at(square)
        if self.selected is not None:
            moves = [m for m in self.board.legal_moves
                     if m.from_square == self.selected and m.to_square == square]
            if moves:
                move = promotion_move(self.root, moves)
                if move:
                    self.board.push(move)
                    self.selected = None
                    self.refresh()
                    self.schedule_ai()
                return
        if piece and piece.color == self.player_color:
            self.selected = None if self.selected == square else square
        else:
            self.selected = None
        self.refresh()

    def schedule_ai(self):
        if (self.closed or self.game_over() or self.thinking
                or self.board.turn == self.player_color):
            return
        self.thinking = True
        self.engine_info.set("Calculating a move...")
        self.refresh()
        token = self.game_version
        self.ai_after = self.root.after(250, lambda: self.start_ai(token))

    def start_ai(self, token):
        self.ai_after = None
        if token != self.game_version or self.game_over() or self.closed:
            return
        snapshot = self.board.copy(stack=True)
        depth = DIFFICULTIES.get(self.difficulty.get(), 3)

        def work():
            start = time.perf_counter()
            try:
                result = self.calculate_ai_move(snapshot, depth)
                self.results.put((token, result, time.perf_counter() - start, None))
            except Exception as error:
                self.results.put((token, None, time.perf_counter() - start, str(error)))

        threading.Thread(target=work, daemon=True).start()

    def calculate_ai_move(self, board, depth):
        return choose_ai_move(board, depth)

    def poll_results(self):
        if self.closed:
            return
        try:
            while True:
                token, result, elapsed, error = self.results.get_nowait()
                if token != self.game_version or self.game_over():
                    continue
                # keep a short visible pause before showing even an instant book move
                delay = max(0, int((0.55 - elapsed) * 1000))
                self.root.after(delay, lambda t=token, r=result, e=error, seconds=elapsed:
                                self.apply_ai_move(t, r, e, seconds))
        except queue.Empty:
            pass
        self.root.after(80, self.poll_results)

    def apply_ai_move(self, token, result, error, elapsed):
        if self.closed or token != self.game_version or self.game_over():
            return
        self.thinking = False
        if error:
            self.engine_info.set(f"Engine error: {error}")
            self.refresh()
            messagebox.showerror("Engine error", error, parent=self.root)
            return
        # the opening-book API returns a search result dictionary
        if isinstance(result, dict):
            move = result.get("move")
            source = result.get("source", "Minimax")
            nodes = result.get("nodes")
        else:
            move, source, nodes = result, "Minimax", None

        if move is None or move not in self.board.legal_moves:
            self.engine_info.set("Engine did not return a legal move.")
            self.refresh()
            return
        notation = self.board.san(move)
        self.board.push(move)
        self.selected = None
        info = f"{source}: {notation} | {elapsed:.2f} s"
        if nodes is not None:
            info += f" | {nodes:,} nodes"
        self.engine_info.set(info)
        self.refresh()

    def invalidate_ai(self):
        # old search results must not enter a new or loaded game
        self.game_version += 1
        self.thinking = False
        if self.ai_after is not None:
            self.root.after_cancel(self.ai_after)
            self.ai_after = None

    def new_game(self):
        if self.board.move_stack and not self.game_over():
            if not messagebox.askyesno(
                "New game", "Start a new game? Unsaved changes will be lost.",
                parent=self.root
            ):
                return
        self.invalidate_ai()
        self.board = chess.Board()
        self.selected = None
        self.resigned = False
        self.game_id = None
        self.game_title = "Untitled game"
        self.player_color = chess.WHITE if self.side.get() == "White" else chess.BLACK
        self.canvas.flipped = self.player_color == chess.BLACK
        self.canvas.clear_arrows()
        self.engine_info.set("Ready")
        self.refresh()
        self.schedule_ai()

    def resign_game(self):
        if self.game_over():
            return
        if messagebox.askyesno("Resign", "Are you sure you want to resign?", parent=self.root):
            self.invalidate_ai()
            self.resigned = True
            self.selected = None
            self.engine_info.set("Game ended by resignation.")
            self.refresh()

    def save_current_game(self):
        title = simpledialog.askstring(
            "Save game", "Game title:", initialvalue=self.game_title, parent=self.root
        )
        if title is None or not title.strip():
            return
        color = "White" if self.player_color == chess.WHITE else "Black"
        try:
            saved_id = save_game(
                self.board.copy(stack=True), title.strip(), color,
                self.difficulty.get(), self.resigned, self.game_id
            )
            if isinstance(saved_id, dict):
                saved_id = saved_id.get("id")
            if saved_id is not None:
                self.game_id = saved_id
            self.game_title = title.strip()
        except Exception as error:
            messagebox.showerror("Save failed", str(error), parent=self.root)
            return
        messagebox.showinfo("Game saved", f"Saved: {self.game_title}", parent=self.root)

    def load_saved_game(self, game_id):
        if self.board.move_stack and not self.game_over():
            if not messagebox.askyesno(
                "Load game", "Replace the current game? Unsaved changes will be lost.",
                parent=self.root
            ):
                return
        # load and validate before discarding the current position
        try:
            data = load_game(game_id)
            if not data:
                raise ValueError("Game not found.")
            board = data["board"].copy(stack=True)
            color = data["player_color"]
            if color not in ("White", "Black"):
                raise ValueError("Saved game has an invalid player color.")
            difficulty = data["difficulty"]
            if difficulty not in DIFFICULTIES:
                raise ValueError("Saved game has an unknown difficulty.")
        except Exception as error:
            messagebox.showerror("Load failed", str(error), parent=self.root)
            return

        self.invalidate_ai()
        self.board = board
        self.game_id = data.get("id", game_id)
        self.game_title = data.get("title", "Untitled game")
        self.resigned = bool(data.get("resigned", False))
        self.player_color = chess.WHITE if color == "White" else chess.BLACK
        self.side.set(color)
        self.difficulty.set(difficulty)
        self.selected = None
        self.canvas.flipped = self.player_color == chess.BLACK
        self.canvas.clear_arrows()
        self.engine_info.set(f"Loaded: {self.game_title}")
        self.refresh()
        self.schedule_ai()

    def export_pgn(self):
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".pgn",
            initialfile=f"{self.game_title}.pgn", filetypes=[("Chess PGN", "*.pgn")]
        )
        if not path:
            return
        game = chess.pgn.Game.from_board(self.board)
        game.headers["Event"] = self.game_title
        game.headers["White"] = "Player" if self.player_color else "Chess AI"
        game.headers["Black"] = "Chess AI" if self.player_color else "Player"
        if self.resigned:
            game.headers["Result"] = "0-1" if self.player_color else "1-0"
        try:
            with open(path, "w", encoding="utf-8") as file:
                print(game, file=file, end="\n\n")
        except OSError as error:
            messagebox.showerror("Export failed", str(error), parent=self.root)
            return
        messagebox.showinfo("Exported", "PGN file saved.", parent=self.root)

    def review_game(self):
        open_review(self.root, self.board.copy(stack=True))

    def show_analysis(self):
        open_analysis_board(self.root, self.board.copy(stack=True))

    def show_library(self):
        open_library(self.root, self.load_saved_game)

    def close(self):
        self.closed = True
        self.invalidate_ai()
        self.root.destroy()


def launch_app():
    root = tk.Tk()
    ChessApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_app()
