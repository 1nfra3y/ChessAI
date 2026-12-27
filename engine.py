import chess
import time

from evaluation import evaluate_board, PIECE_VALUES


# maximum additional tactical search depth

QUIESCENCE_DEPTH = 2


# calculate move priority

def move_priority(board, move):

    priority = 0

    if board.is_capture(move):

        attacker = board.piece_type_at(
            move.from_square
        )

        victim = board.piece_type_at(
            move.to_square
        )

        if board.is_en_passant(move):

            victim = chess.PAWN

        priority += (
            10000
            + 10 * PIECE_VALUES.get(victim, 0)
            - PIECE_VALUES.get(attacker, 0)
        )

    # prioritise pawn promotions

    if move.promotion:

        priority += (
            20000 + PIECE_VALUES[move.promotion]
        )

    return priority


# order moves to improve alpha-beta pruning

def ordered_moves(board):

    return sorted(
        board.legal_moves,
        key=lambda move: move_priority(board, move),
        reverse=True
    )


# evaluate the current position

def evaluate_position(board, ply):

    score = evaluate_board(board)

    # prefer faster checkmates

    if score == 100000:

        return score - ply

    if score == -100000:

        return score + ply

    return score


# extend the search through tactical positions

def quiescence(board, alpha, beta,
               stats, ply, remaining):

    stats["nodes"] += 1
    stats["qnodes"] += 1

    if remaining == 0 or board.is_game_over():

        return evaluate_position(board, ply)

    maximizing = board.turn == chess.WHITE

    in_check = board.is_check()

    if in_check:

        # examine all legal evasions when the king is in check

        moves = ordered_moves(board)

        best = (
            float("-inf") if maximizing
            else float("inf")
        )

    else:

        # obtain a static position evaluation

        best = evaluate_position(board, ply)

        if maximizing:

            if best >= beta:

                stats["cutoffs"] += 1

                return best

            alpha = max(alpha, best)

        else:

            if best <= alpha:

                stats["cutoffs"] += 1

                return best

            beta = min(beta, best)

        # extend the search through captures and promotions

        moves = [
            move for move in ordered_moves(board)
            if board.is_capture(move) or move.promotion
        ]

    for move in moves:

        board.push(move)

        try:

            value = quiescence(
                board,
                alpha,
                beta,
                stats,
                ply + 1,
                remaining - 1
            )

        finally:

            board.pop()

        if maximizing:

            best = max(best, value)

            alpha = max(alpha, best)

        else:

            best = min(best, value)

            beta = min(beta, best)

        if beta <= alpha:

            stats["cutoffs"] += 1

            break

    return best


# minimax algorithm with alpha-beta pruning

def minimax(board, depth, alpha, beta,
            maximizing_player, stats, ply,
            tactical=True):

    # extend tactical positions at the normal search limit

    if depth == 0 and tactical:

        return quiescence(
            board,
            alpha,
            beta,
            stats,
            ply,
            QUIESCENCE_DEPTH
        )

    stats["nodes"] += 1

    if depth == 0 or board.is_game_over():

        return evaluate_position(board, ply)

    if maximizing_player:

        best = float("-inf")

        for move in ordered_moves(board):

            board.push(move)

            try:

                value = minimax(
                    board,
                    depth - 1,
                    alpha,
                    beta,
                    False,
                    stats,
                    ply + 1,
                    tactical
                )

            finally:

                board.pop()

            best = max(best, value)

            alpha = max(alpha, best)

            if beta <= alpha:

                stats["cutoffs"] += 1

                break

        return best

    else:

        best = float("inf")

        for move in ordered_moves(board):

            board.push(move)

            try:

                value = minimax(
                    board,
                    depth - 1,
                    alpha,
                    beta,
                    True,
                    stats,
                    ply + 1,
                    tactical
                )

            finally:

                board.pop()

            best = min(best, value)

            beta = min(beta, best)

            if beta <= alpha:

                stats["cutoffs"] += 1

                break

        return best


# search for the best move

def search_position(board, depth, tactical=True):

    if depth < 0:

        raise ValueError("Depth cannot be negative")

    start_time = time.perf_counter()

    stats = {
        "nodes": 0,
        "qnodes": 0,
        "cutoffs": 0
    }

    best_move = None

    alpha = float("-inf")
    beta = float("inf")

    maximizing = board.turn == chess.WHITE

    best_value = (
        float("-inf") if maximizing
        else float("inf")
    )

    # handle completed games

    if board.is_game_over():

        stats["nodes"] = 1

        best_value = evaluate_position(board, 0)

    # evaluate a position without selecting a move

    elif depth == 0:

        if tactical:

            best_value = quiescence(
                board,
                alpha,
                beta,
                stats,
                0,
                QUIESCENCE_DEPTH
            )

        else:

            stats["nodes"] = 1

            best_value = evaluate_position(board, 0)

    else:

        stats["nodes"] = 1

        for move in ordered_moves(board):

            board.push(move)

            try:

                value = minimax(
                    board,
                    depth - 1,
                    alpha,
                    beta,
                    not maximizing,
                    stats,
                    1,
                    tactical
                )

            finally:

                board.pop()

            if maximizing:

                if value > best_value:

                    best_value = value

                    best_move = move

                alpha = max(alpha, best_value)

            else:

                if value < best_value:

                    best_value = value

                    best_move = move

                beta = min(beta, best_value)

    return {
        "move": best_move,
        "score": best_value,
        "nodes": stats["nodes"],
        "qnodes": stats["qnodes"],
        "cutoffs": stats["cutoffs"],
        "time": time.perf_counter() - start_time,
        "depth": depth
    }


# return the best move

def find_best_move(board, depth):

    if depth < 1:

        raise ValueError(
            "Move search requires depth of at least 1"
        )

    return search_position(board, depth)["move"]
