# Chess AI

A Python desktop chess application that allows users to play against a chess engine, review their games and explore alternative moves on an interactive analysis board.

I developed this project to explore how decision-making algorithms can be applied to a game with a large search space, particularly how minimax and alpha-beta pruning can be used to select moves efficiently.

## Features

- Play against the AI as either White or Black.
- Choose from five difficulty levels: Beginner, Easy, Intermediate, Hard and Expert.
- View legal moves, move history and the most recent move.
- Identify recognised openings and use an opening book for AI moves.
- Save and load games, resign and export games in PGN format.
- Review games and explore positions independently on an analysis board.
- View the engine's recommended move and a numerical position evaluation.
- Draw arrows with the right mouse button to visualise possible moves and tactical ideas.
- Undo and redo moves in analysis mode, flip the board and reset the analysis position.

## How the AI works

The engine uses the minimax algorithm to examine possible moves for both players. It evaluates positions at a specified search depth and selects a move based on the expected outcome of the opponent's responses.

Alpha-beta pruning improves the search by skipping branches that cannot change the final decision. This reduces the number of positions that need to be evaluated without changing the minimax result at the same search depth.

The evaluation function considers material and positional factors such as piece activity, control of the centre and king safety. Positive evaluations favour White, while negative evaluations favour Black.

The difficulty setting determines the nominal search depth. The opening book can provide moves in recognised opening positions without requiring a full engine search.

## Technologies

- **Python** – application logic and engine implementation
- **Tkinter** – desktop graphical interface
- **python-chess** – board representation, legal-move generation, game rules and PGN support
- **SQLite** – local game storage

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Application entry point |
| `gui.py` | Main chessboard and gameplay interface |
| `engine.py` | Minimax, alpha-beta pruning and move selection |
| `evaluation.py` | Board evaluation function |
| `openings.py` | Opening recognition and book-based move selection |
| `analysis_board.py` | Interactive position analysis and arrow annotations |
| `review_gui.py` | Game review interface |
| `game_library.py` | Saved game browser |
| `database.py` | Local game saving and loading |

## Getting started

1. Download or clone the repository.
2. Open the project folder in a terminal.
3. Install the required chess library:

   ```bash
   python -m pip install python-chess
   ```

4. Run the desktop application:

   ```bash
   python gui.py
   ```

Python with Tkinter support is required. If using the GUI launcher in `app.py`, the application can also be started with `python app.py`.

## Using the application

Select a difficulty level and a colour, then start a new game. Click a piece and its destination square to make a move. Use the Analysis Board to test alternative moves or request an engine recommendation.

To draw an annotation, hold the right mouse button on one square, drag to another and release. Drawing the same arrow again removes it. Use **Clear arrows** to remove all manual annotations.

<!-- Add actual screenshots of the application after uploading them to the repository.
## Screenshots

![Main game interface](screenshots/game.png)
![Analysis board](screenshots/analysis.png)
![Game review](screenshots/review.png)
-->

## Limitations and future improvements

- Higher search depths may take longer to calculate moves.
- The engine uses a heuristic evaluation function and does not guarantee optimal play.
- Future improvements could include search optimisation, refined positional evaluation, and more detailed game analysis.

## Acknowledgements and licensing

This project uses [python-chess](https://github.com/niklasf/python-chess), developed by Niklas Fiekas and contributors, licensed under GPL-3.0-or-later.

AI assistance was used during development and debugging.
