import os
import stat
import chess
import chess.engine
import random
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STOCKFISH_PATH = os.path.join(SCRIPT_DIR, "stockfish.exe")
engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)

BLUNDER_QUOTES = [
    "Boom. Absolute perfection. Try surviving THAT move, clown.",
    "You're completely trapped now. Resign before you embarrass yourself further.",
    "Grandmaster level brilliance. Your position is falling apart right in front of you.",
    "Checkmate is practically inevitable after that beauty. Cry about it.",
    "I just dismantled your entire strategy in one move. Pathetic.",
    "Look at that masterpiece on the board. You have zero counterplay, scrub."
]

CHECKMATE_SELF_QUOTES = [
    "It's over for you. Start packing your pieces, loser.",
    "I've got you completely cornered. Say goodbye to your king, idiot.",
    "Total domination. Honestly, this wasn't even a warm-up for me."
]

NORMAL_QUOTES = [
    "Wake me up when you actually make a decent move, scrub.",
    "What kind of garbage opening is that? Uninstall the site.",
    "You're wasting my CPU cycles with these braindead moves.",
    "Did you learn chess from the back of a cereal box? Pathetic.",
    "Stop stalling and play. You're already dead on this board.",
    "Honestly, I feel bad for your mouse having to click those awful moves."
]

def get_legal_moves_list(board):
    return [m.uci() for m in board.legal_moves]

@app.route("/")
def index():
    start_board = chess.Board()
    return render_template("index.html", initial_moves=get_legal_moves_list(start_board))

@app.route("/player_move", methods=["POST"])
def player_move():
    data = request.get_json()
    board = chess.Board(data.get("fen"))
    user_uci = data.get("move")

    move = chess.Move.from_uci(user_uci)
    promo_move = chess.Move.from_uci(user_uci + "q")

    if move in board.legal_moves:
        user_is_capture = board.is_capture(move)
        board.push(move)
    elif promo_move in board.legal_moves:
        user_is_capture = board.is_capture(promo_move)
        board.push(promo_move)
    else:
        return jsonify({"illegal": True})

    if board.is_game_over():
        quote = "Nice try, loser, I clearly won that game. Better luck next time!" if board.result() == "1-0" else "Draw. Lucky."
        return jsonify({
            "fen": board.fen(),
            "quote": quote,
            "game_over": True,
            "result": board.result(),
            "user_capture": user_is_capture,
            "legal_moves": []
        })

    # Stockfish evaluates every legal move and picks the worst one
    info_list = engine.analyse(
        board,
        chess.engine.Limit(time=0.05),
        multipv=board.legal_moves.count()
    )

    worst_info = info_list[-1]
    worst_move = worst_info["pv"][0]
    score_obj = worst_info["score"].black()

    if score_obj.is_mate() and score_obj.mate() < 0:
        quote = random.choice(CHECKMATE_SELF_QUOTES)
    elif score_obj.score(mate_score=10000) <= -300:
        quote = random.choice(BLUNDER_QUOTES)
    else:
        quote = random.choice(NORMAL_QUOTES)

    bot_is_capture = board.is_capture(worst_move)
    board.push(worst_move)

    if board.is_game_over() and board.result() == "1-0":
        quote = "Nice try, loser, I clearly won that game. Better luck next time!"

    return jsonify({
        "fen": board.fen(),
        "bot_move": worst_move.uci(),
        "quote": quote,
        "game_over": board.is_game_over(),
        "result": board.result() if board.is_game_over() else None,
        "user_capture": user_is_capture,
        "bot_capture": bot_is_capture,
        "legal_moves": get_legal_moves_list(board)
    })

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)