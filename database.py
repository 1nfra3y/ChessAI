import os
import io
import sqlite3
import chess.pgn

from pathlib import Path
from datetime import datetime
from contextlib import closing


# database location

DATA_FOLDER = Path(
    os.getenv("LOCALAPPDATA") or str(Path.home())
) / "ChessAI"

DATA_FOLDER.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_FOLDER / "games.db"


# establish a database connection

def connect():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# create the games table

def initialize_database():

    with closing(connect()) as connection, connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                saved_at TEXT NOT NULL,
                player_color TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                result TEXT NOT NULL,
                resigned INTEGER NOT NULL,
                pgn TEXT NOT NULL
            )
        """)


# save a completed or ongoing game

def save_game(board, title, player_color, difficulty,
              resigned=False, game_id=None):

    initialize_database()

    game = chess.pgn.Game.from_board(board)

    game.headers["Event"] = title

    if player_color == "White":

        game.headers["White"] = "Player"
        game.headers["Black"] = "Chess AI"

    else:

        game.headers["White"] = "Chess AI"
        game.headers["Black"] = "Player"

    if resigned:

        result = "0-1" if player_color == "White" else "1-0"

        game.headers["Termination"] = "resignation"

    else:

        result = board.result()

    game.headers["Result"] = result

    pgn = str(game)

    saved_at = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    values = (
        title,
        saved_at,
        player_color,
        difficulty,
        result,
        int(resigned),
        pgn
    )

    with closing(connect()) as connection, connection:

        if game_id is None:

            cursor = connection.execute("""
                INSERT INTO games (
                    title, saved_at, player_color,
                    difficulty, result, resigned, pgn
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, values)

            return cursor.lastrowid

        else:

            cursor = connection.execute("""
                UPDATE games
                SET title = ?,
                    saved_at = ?,
                    player_color = ?,
                    difficulty = ?,
                    result = ?,
                    resigned = ?,
                    pgn = ?
                WHERE id = ?
            """, values + (game_id,))

            if cursor.rowcount == 0:
                raise ValueError("Saved game not found")

            return game_id


# retrieve the list of saved games

def list_games():

    initialize_database()

    with closing(connect()) as connection:

        rows = connection.execute("""
            SELECT id, title, saved_at, player_color,
                   difficulty, result, resigned
            FROM games
            ORDER BY saved_at DESC, id DESC
        """).fetchall()

        return [dict(row) for row in rows]


# load a saved game and reconstruct its board

def load_game(game_id):

    initialize_database()

    with closing(connect()) as connection:

        row = connection.execute("""
            SELECT * FROM games
            WHERE id = ?
        """, (game_id,)).fetchone()

        if row is None:

            raise ValueError("Saved game not found")

        data = dict(row)

    game = chess.pgn.read_game(
        io.StringIO(data["pgn"])
    )

    if game is None or game.errors:

        raise ValueError("Invalid saved game")

    board = game.board()

    for move in game.mainline_moves():

        board.push(move)

    data["board"] = board

    return data
