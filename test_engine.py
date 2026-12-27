import chess
from engine import search_position


# test a tactical exchange

board = chess.Board(
    "3q2k1/8/8/3r4/8/8/8/3Q2K1 w - - 0 1"
)

board.push_san("Qxd5")

static = search_position(
    board, 0, tactical=False
)

tactical = search_position(
    board, 0, tactical=True
)

print("Static evaluation:", static["score"])
print("Tactical evaluation:", tactical["score"])

assert tactical["score"] < static["score"]

print("Tactical awareness test passed")


# test checkmate detection

board = chess.Board(
    "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"
)

result = search_position(board, 1)

print("Recommended move:", board.san(result["move"]))

board.push(result["move"])

assert board.is_checkmate()

print("Checkmate test passed")


# test whether the search preserves the board

board = chess.Board()

original_position = board.fen()

result = search_position(board, 3)

assert board.fen() == original_position
assert result["move"] in board.legal_moves

print("Board preservation test passed")
print("Positions visited:", result["nodes"])
print("Quiescence nodes:", result["qnodes"])
print("All tests passed")
