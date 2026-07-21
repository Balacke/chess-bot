"""
A Chess bot for my freshman discovery project.
My goal is to make a strong chess bot. 
It can become stronger as I learn more.
"""
import chess_engine_trial as chess_engine
import chess
import secrets


# Function area
def get_player_move(board, position, player_color):
    while True:
        print(board)
        move = input("Please enter a valid chess move (e.g., e4, Nf3, O-O): ").strip()
        
        move_obj = None
        is_valid = False

        try:
            # Try to parse as SAN (e.g., "e4")
            move_obj = board.parse_san(move)
            is_valid = move_obj in board.legal_moves
        except Exception:
            # If SAN failed, try UCI (e.g., "e2e4")
            try:
                move_obj = chess.Move.from_uci(move)
                is_valid = move_obj in board.legal_moves
            except Exception:
                is_valid = False
        
        if is_valid:
            uci_str = move_obj.uci()  # e.g. "e2e4" or "e1g1"
            
            # 🔄 CRITICAL FIX: Convert python-chess move data into your engine's 4-tuple format
            from_sq = move_obj.from_square
            to_sq = move_obj.to_square
            
            # Determine if a piece was captured on the target square
            captured_piece_type = board.piece_type_at(to_sq)
            # Map python-chess constants (1-6) to your engine constants if they differ, 
            # or pass the raw piece type integer directly if you share values:
            captured_piece = captured_piece_type if captured_piece_type is not None else None
            
            # Detect en passant captures (python-chess marks these implicitly)
            if board.is_en_passant(move_obj):
                captured_piece = chess.PAWN  # Or your engine's PAWN identifier constant
                
            promo_piece = move_obj.promotion if move_obj.promotion is not None else None
            
            # Assemble the exact tuple your chess_engine_trial.py expects
            engine_move_tuple = (from_sq, to_sq, captured_piece, promo_piece)
            
            # Push the move to your engine's bitboards so they advance with the game!
            position.make_move(engine_move_tuple)
            
            return uci_str  # Return UCI format string to keep main loop history clean            

        else:
            color = 1 if player_color.upper() =='BLACK' else 0
            if position.in_check(color):
                print("You are in check please protect your king!!")
            else:
                print("❌ Invalid move. Please try again.")

def opponent_move(board, position):
    # 1. Look for Opening Book Matches using the updated move_history
    book_move_uci = position.db.get_dynamic_book_move(position.move_history)
    
    if book_move_uci:
        print(f"📖 SQL Book Match Found: {book_move_uci}")
        book_move_uci = book_move_uci.replace('x','').replace('+', '')
        return chess.Move.from_uci(book_move_uci)

    print("🤖 Out of book or line mismatch. Thinking manually...")
    print(board)

    legal_moves = list(board.legal_moves)
    
    # Generate the state configuration for your engine search
    search_position = chess_engine.from_chess_board(board, None)
    search_position.game_history = position.move_history
    move_tuple, score = chess_engine.find_best_move(search_position, 4)

    move_obj = None

    if move_tuple:
        from_sq, to_sq, _, promo_piece = move_tuple
        if promo_piece is not None:
            engine_to_python_chess = {
                1: chess.KNIGHT,
                2: chess.BISHOP,
                3: chess.ROOK,
                4: chess.QUEEN
            }
            piece_type = engine_to_python_chess.get(promo_piece, promo_piece)
            move_obj = chess.Move(from_sq, to_sq, promotion=piece_type)
        else:
            move_obj = chess.Move(from_sq, to_sq)

    print("Engine move:", move_obj)
    
    if move_obj not in legal_moves:
        print("⚠️ Engine move was pseudo-legal or invalid. Fallback to random legal move.")
        print("--- Engine Internal State ---")
        # Call your custom display function or print your engine's bitboard dictionary
        for key, bitboard in position.bitboards.items():
            if bitboard > 0:
                print(f"{key}: {bin(bitboard)}")    
        move_obj = secrets.choice(legal_moves)

    return move_obj

# Base code area
def main():
    player_color = input("What color do you want to be? (white/black): ").strip().upper()
    
    # Initialize both engine position metrics tracker and python-chess state board
    position = chess_engine.Position()
    board = chess.Board()
    
    # Ensure history starts totally fresh
    position.move_history = [] 
    position.game_history = []

    if player_color == "WHITE":
        while not board.is_game_over():
            # 1. Player Turn
            player_move_uci = get_player_move(board, position, player_color)
            player_move_obj = chess.Move.from_uci(player_move_uci)
            print(player_move_uci)
            position.move_history.append(player_move_uci) # Keeps track of all moves in the game
            board.push(player_move_obj)
            # Check for Draw by repetition using python-chess built-in rule
            if board.can_claim_threefold_repetition():
                print("🏁 GAME OVER --- It's a draw by Threefold Repetition!")
                break

            # 2. Engine Turn
            if board.is_game_over(): break
            
            bot_move_obj = opponent_move(board, position)
            
            board.push(bot_move_obj)
            position.move_history.append(bot_move_obj.uci()) # Keeps track of all moves in the game
            
            if board.can_claim_threefold_repetition():
                print("🏁 GAME OVER --- It's a draw by Threefold Repetition!")
                break
            
            print(f"Opponent: {bot_move_obj.uci()}")

    elif player_color == "BLACK":
        while not board.is_game_over():
            # --- Opponent's Turn ---
            bot_move_obj = opponent_move(board, position)
                
            board.push(bot_move_obj)
            position.move_history.append(bot_move_obj.uci()) # Keeps track of all moves in the game
            
            if board.can_claim_threefold_repetition():
                print("🏁 GAME OVER --- It's a draw by Threefold Repetition!")
                break
            
            print(f"Opponent: {bot_move_obj.uci()}")
            print("move_history:", position.move_history)
            print("move_number:", len(position.move_history))

            if board.is_game_over():
                break

            # --- Player's Turn ---
            player_move_uci = get_player_move(board, position, player_color)
            player_move_obj = chess.Move.from_uci(player_move_uci)
            
            board.push(player_move_obj)
            position.move_history.append(player_move_uci) # Keeps track of all moves in the game

            # Check for Draw by repetition using python-chess built-in rule
            if board.can_claim_threefold_repetition():
                print("🏁 GAME OVER --- It's a draw by Threefold Repetition!")
                break
            print(f"Player: {player_move_uci}")

    # Handle Ending Display Cleanly
    print("\n--- GAME OVER ---")
    print(board)
    result = board.result()
    if result == "1-0":
        print("🏁 White wins!")
    elif result == "0-1":
        print("🏁 Black wins!")
    else:
        print("🏁 It's a draw!")

if __name__ == "__main__":
    main()