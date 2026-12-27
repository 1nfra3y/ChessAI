import chess

from engine import search_position


def classify_move(loss):

    if loss == 0:
        return "Best"

    elif loss <= 30:
        return "Good"

    elif loss <= 80:
        return "Inaccuracy"

    elif loss <= 200:
        return "Mistake"

    return "Blunder"


def adjust_mate_score(score):

    # Account for searching from one move later
    if score >= 99000:
        return score - 1

    elif score <= -99000:
        return score + 1

    return score


def review_game(board, depth=3, progress=None, cancelled=None):

    if depth < 1:
        raise ValueError("Review depth must be at least 1")

    moves = list(board.move_stack)

    position = board.copy()

    # Return to the starting position
    while position.move_stack:
        position.pop()

    results = []

    for index, move in enumerate(moves):

        if cancelled and cancelled():
            break

        color = position.turn
        move_number = position.fullmove_number

        move_name = position.san(move)

        # Find the engine's recommended move
        best = search_position(position, depth)

        best_move = best["move"]
        best_score = best["score"]

        best_name = (
            position.san(best_move)
            if best_move is not None
            else "—"
        )

        # Examine the move actually played
        position.push(move)

        if move == best_move:

            played_score = best_score

        else:

            played = search_position(
                position, depth - 1
            )

            played_score = adjust_mate_score(
                played["score"]
            )

        # Calculate evaluation loss for the player
        if color == chess.WHITE:

            loss = best_score - played_score

        else:

            loss = played_score - best_score

        loss = max(0, loss)

        classification = classify_move(loss)

        results.append({
            "number": move_number,
            "color": "White" if color else "Black",
            "played_move": move_name,
            "best_move": best_name,
            "evaluation": played_score,
            "best_evaluation": best_score,
            "loss": loss,
            "classification": classification,
            "fen": position.fen()
        })

        if progress:
            progress(index + 1, len(moves))

    return results
