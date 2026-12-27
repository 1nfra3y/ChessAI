import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}


def positional_bonus(piece, square, endgame):

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    # Calculate rank from the player's perspective
    relative_rank = rank if piece.color == chess.WHITE else 7 - rank

    # Reward pieces closer to the centre
    centre = min(file, 7 - file) + min(rank, 7 - rank)

    if piece.piece_type == chess.PAWN:

        bonus = max(0, relative_rank - 1) * 5

        if file in (3, 4) and relative_rank in (3, 4):
            bonus += 20

        return bonus

    elif piece.piece_type == chess.KNIGHT:

        development = 12 if relative_rank > 0 else 0

        return centre * 12 + development

    elif piece.piece_type == chess.BISHOP:

        development = 12 if relative_rank > 0 else 0

        return centre * 4 + development

    elif piece.piece_type == chess.ROOK:

        return 20 if relative_rank == 6 else 0

    elif piece.piece_type == chess.QUEEN:

        return centre * 2

    elif piece.piece_type == chess.KING:

        if endgame:
            return centre * 10

        # Encourage king safety during the opening and middlegame
        bonus = -centre * 8

        if relative_rank == 0 and file in (2, 6):
            bonus += 30

        return bonus

    return 0


def evaluate_board(board):

    if board.is_checkmate():
        return -100000 if board.turn == chess.WHITE else 100000

    if board.is_game_over():
        return 0

    score = 0

    # Estimate whether the game has reached the endgame
    non_pawn_material = sum(
        PIECE_VALUES[piece.piece_type]
        for piece in board.piece_map().values()
        if piece.piece_type not in (chess.PAWN, chess.KING)
    )

    endgame = non_pawn_material <= 2600

    # Calculate material and positional advantages
    for square, piece in board.piece_map().items():

        value = PIECE_VALUES[piece.piece_type]
        value += positional_bonus(piece, square, endgame)

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    # Bishop pair bonus
    if len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2:
        score += 30

    if len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2:
        score -= 30

    return score
