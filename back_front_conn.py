from flask import Flask, request, jsonify
import chess
import os
from chess_engine_trial import Position, find_best_move, from_chess_board
from chess_sql_connector import conn as get_db_connection
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://127.0.0.1:5500"}})
app.config.from_mapping(SECRET_KEY='dev')


# Uses global variables safely
idgame_session = 3
move_number = 0

@app.route("/get-move", methods=["POST"])
def get_move():
    data = request.get_json()

    fen = data.get("fen")
    if fen is None:
        return jsonify({"error": "No FEN provided"}), 400

    board = chess.Board(fen)

    # Checkmate before engine moves
    if board.is_checkmate():
        return jsonify({"move": None, "checkmate": True})

    pos = from_chess_board(board, None)

    # set side to move
    pos.side_to_move = 0 if board.turn == chess.WHITE else 1

    raw_move, best_score = find_best_move(pos, depth=3)

    if raw_move is None:
        return jsonify({"move": None, "checkmate": True})

    from_sq, to_sq, captured_piece, promo_piece = raw_move

    return jsonify({
        "move": [from_sq, to_sq, captured_piece, promo_piece],
        "score": best_score,
        "checkmate": False
    })





def handle_move():
    global move_number
    try:
        data = request.json
        board_fen = data.get('fen')

        # 1. Create chess board object
        board = chess.Board(board_fen)

        # 2. Initialize the engine using the standalone helper function
        # None for the opening book for now
        engine = from_chess_board(board, None)

        # 3. Find the best move
        best_move, best_score = find_best_move(engine, depth=3)
        
        # 4. Log the move to the database if a move was found
        if best_move:
            from_sq, to_sq, captured = best_move
            # Get piece type of moving piece
            piece_type = engine.get_piece_on_square(to_sq, engine.side_to_move ^ 1)
            save_move_to_db(piece_type, from_sq, to_sq, captured)

            print("RAW ENGINE MOVE:", best_move)


        return jsonify({"move": best_move})
        
    except Exception as e:
        # Print the error to the terminal 
        print(f"Error handling move: {e}")
        # Send a jsonfile stating the error
        return jsonify({"error": str(e)}), 500

def save_move_to_db(piece_type, from_sq, to_sq, idcaptured_piece):
    global move_number
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        move_number += 1

        # Uses parameterized queries to prevent SQL injection and formatting errors
        query = """
            INSERT INTO piece_move 
            (idgame_session, move_number, idpiece_type, from_sq, to_sq, idcaptured_piece) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        # Makes sure values match the database types (using None for NULL)
        cursor.execute(query, (idgame_session, move_number, piece_type, from_sq, to_sq, idcaptured_piece))
        connection.commit()
    except Exception as e:
        print(f"Database logging failed: {e}")
    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    app.run(debug=True, port=5000)