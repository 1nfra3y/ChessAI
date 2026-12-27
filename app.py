import chess

from engine import search_position

board = chess.Board()

print("Starting position:")
print(board)

result = search_position(board, 3)

print("\nAI Search Results")
print("-----------------")
print("Best move:", result["move"])
print("Evaluation:", result["score"] / 100)
print("Positions evaluated:", result["nodes"])
print("Alpha-beta cutoffs:", result["cutoffs"])
print("Calculation time:", round(result["time"], 3), "seconds")
print("Search depth:", result["depth"])

if result["move"] is not None:
    board.push(result["move"])

print("\nUpdated position:")
print(board)

from gui import launch_app

if __name__ == "__main__":
    launch_app()
