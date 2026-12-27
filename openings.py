import chess
import random

from functools import lru_cache
from engine import search_position


# opening names, recognition points and move sequences

OPENINGS = [

    ("King's Pawn Opening", 1,
     "e4"),

    ("Queen's Pawn Opening", 1,
     "d4"),

    ("Open Game", 2,
     "e4 e5"),

    ("Italian Game", 5,
     "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6"),

    ("Two Knights Defence", 6,
     "e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Bc5"),

    ("Ruy Lopez", 5,
     "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7"),

    ("Berlin Defence", 6,
     "e4 e5 Nf3 Nc6 Bb5 Nf6 O-O Nxe4"),

    ("Scotch Game", 5,
     "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6"),

    ("Four Knights Game", 6,
     "e4 e5 Nf3 Nc6 Nc3 Nf6"),

    ("Vienna Game", 3,
     "e4 e5 Nc3 Nf6 f4 d5"),

    ("King's Gambit", 3,
     "e4 e5 f4 exf4 Nf3"),

    ("Petrov's Defence", 4,
     "e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4"),

    ("Philidor Defence", 4,
     "e4 e5 Nf3 d6 d4 exd4"),

    ("Sicilian Defence", 2,
     "e4 c5"),

    ("Sicilian Najdorf", 10,
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6"),

    ("Sicilian Dragon", 10,
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6"),

    ("Sicilian Accelerated Dragon", 8,
     "e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 g6"),

    ("Alapin Sicilian", 3,
     "e4 c5 c3 Nf6 e5 Nd5"),

    ("French Defence", 2,
     "e4 e6 d4 d5 Nc3 Nf6"),

    ("French Advance Variation", 5,
     "e4 e6 d4 d5 e5 c5 c3 Nc6"),

    ("Caro-Kann Defence", 2,
     "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5"),

    ("Caro-Kann Advance Variation", 5,
     "e4 c6 d4 d5 e5 Bf5"),

    ("Scandinavian Defence", 2,
     "e4 d5 exd5 Qxd5 Nc3 Qa5"),

    ("Pirc Defence", 6,
     "e4 d6 d4 Nf6 Nc3 g6"),

    ("Alekhine Defence", 2,
     "e4 Nf6 e5 Nd5 d4 d6"),

    ("Queen's Gambit", 3,
     "d4 d5 c4"),

    ("Queen's Gambit Declined", 4,
     "d4 d5 c4 e6 Nc3 Nf6"),

    ("Queen's Gambit Accepted", 4,
     "d4 d5 c4 dxc4 Nf3 Nf6"),

    ("Slav Defence", 4,
     "d4 d5 c4 c6 Nf3 Nf6"),

    ("London System", 5,
     "d4 d5 Nf3 Nf6 Bf4 e6 e3 c5 c3 Nc6"),

    ("Colle System", 5,
     "d4 d5 Nf3 Nf6 e3 e6 Bd3 c5"),

    ("King's Indian Defence", 8,
     "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O"),

    ("Nimzo-Indian Defence", 6,
     "d4 Nf6 c4 e6 Nc3 Bb4"),

    ("Queen's Indian Defence", 6,
     "d4 Nf6 c4 e6 Nf3 b6"),

    ("Grunfeld Defence", 6,
     "d4 Nf6 c4 g6 Nc3 d5"),

    ("Dutch Defence", 2,
     "d4 f5 g3 Nf6 Bg2 e6"),

    ("English Opening", 1,
     "c4 e5 Nc3 Nf6 g3 d5 cxd5 Nxd5"),

    ("Reti Opening", 3,
     "Nf3 d5 c4 e6")
]


# convert opening sequences into internal chess moves

@lru_cache(maxsize=1)
def build_opening_book():

    book = {}

    for name, recognition, sequence in OPENINGS:

        board = chess.Board()

        moves = []

        for notation in sequence.split():

            move = board.parse_san(notation)

            moves.append(
                move.uci()
            )

            board.push(move)

        book[name] = {
            "recognition": recognition,
            "moves": tuple(moves)
        }

    return book


# retrieve the current game's move history

def get_history(board):

    return tuple(
        move.uci()
        for move in board.move_stack
    )


# check whether the game started from the standard position

def standard_start(board):

    return board.root().fen() == chess.Board().fen()


# identify the opening being played

def get_opening_name(board):

    if not standard_start(board):

        return "Not identified"

    history = get_history(board)

    best_name = "Not identified"
    best_length = 0

    for name, opening in build_opening_book().items():

        length = opening["recognition"]

        moves = opening["moves"]

        if len(history) >= length:

            if history[:length] == moves[:length]:

                if length > best_length:

                    best_name = name

                    best_length = length

    return best_name


# retrieve all matching opening continuations

def get_book_candidates(board):

    if board.is_game_over():

        return []

    if not standard_start(board):

        return []

    history = get_history(board)

    candidates = set()

    for opening in build_opening_book().values():

        moves = opening["moves"]

        if len(history) < len(moves):

            if moves[:len(history)] == history:

                move = chess.Move.from_uci(
                    moves[len(history)]
                )

                if move in board.legal_moves:

                    candidates.add(move)

    return sorted(
        candidates,
        key=lambda move: move.uci()
    )


# select an opening book move

def get_book_move(board):

    candidates = get_book_candidates(board)

    if not candidates:

        return None

    return random.choice(candidates)


# select between the opening book and minimax

def choose_ai_move(board, depth):

    book_move = None

    # beginner difficulty does not use opening knowledge

    if depth >= 2 and not board.is_game_over():

        book_move = get_book_move(board)

    # play an established opening continuation

    if book_move is not None:

        position = board.copy()

        position.push(book_move)

        result = search_position(
            position,
            0,
            tactical=False
        )

        result["move"] = book_move

        result["source"] = "Opening Book"

        return result

    # switch to minimax when no opening move is available

    result = search_position(
        board,
        depth
    )

    result["source"] = "Minimax"

    return result


# test the opening book independently

if __name__ == "__main__":

    book = build_opening_book()

    print(
        "Opening book loaded:",
        len(book),
        "opening entries"
    )

    board = chess.Board()

    test_moves = [
        "e4",
        "e5",
        "Nf3",
        "Nc6",
        "Bc4"
    ]

    for notation in test_moves:

        board.push_san(notation)

    print(
        "Identified opening:",
        get_opening_name(board)
    )

    print("Available opening moves:")

    for move in get_book_candidates(board):

        print(board.san(move))

    best_move = get_book_move(board)

    if best_move is not None:

        print(
            "Selected move:",
            board.san(best_move)
        )
