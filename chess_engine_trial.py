import chess
import time
import logging 
import sqlite3
import random

logging.basicConfig(
    filename="engine_log.txt",
    level=logging.DEBUG,
    format="%(message)s",
    filemode="w"   
)

# Replace this section in chess_engine_trial_14.py
class ChessDatabase():
    def __init__(self):
        from chess_sql_connector import conn  # Verbatim file reference[cite: 2, 3]
        self.conn = conn()
        self.cursor = self.conn.cursor()

    def get_dynamic_book_move(self, move_history):
        """
        Scans all opening lines matching your live board history, 
        and extracts a random next move weighted by choice.
        """
        current_ply = len(move_history)
        
        if current_ply == 0:
            # First move of the game: Pick any starting move from move sequence 1
            query = """
                SELECT move_notation 
                FROM opening_move 
                WHERE move_sequence_number = 1
            """
            self.cursor.execute(query)
            moves = [row[0] for row in self.cursor.fetchall()]
            return random.choice(moves) if moves else None

        # Step 1: Query all individual openings that match what has been played so far
        # We look for lines that contain our exact move history in order.
        placeholders = ", ".join(["%s"] * current_ply)
        
        query = f"""
            SELECT om.idopening_line, om.move_notation
            FROM opening_move om
            WHERE om.move_sequence_number = %s
              AND om.idopening_line IN (
                  SELECT idopening_line 
                  FROM opening_move 
                  WHERE move_sequence_number <= %s
                  GROUP BY idopening_line
                  HAVING COUNT(idopening_line) = {current_ply}
              )
        """
        
        # This acts as an optimization constraint filter to pinpoint the exact next step sequence
        try:
            # Let's see what candidate lines match the sequence
            # For simplicity across various line matches, we find candidate next plies:
            sql_find_next = """
                SELECT next_om.move_notation 
                FROM opening_move next_om
                JOIN opening_line ol ON next_om.idopening_line = ol.idopening_line
                WHERE next_om.move_sequence_number = %s
                  AND ol.opening_hash LIKE %s
            """
            
            # Formulate history string pattern like 'e2e4_e7e5_g1f3%'
            hash_pattern = "_".join(move_history) + "%"
            self.cursor.execute(sql_find_next, (current_ply + 1, hash_pattern))
            
            candidates = [row[0] for row in self.cursor.fetchall()]
            if candidates:
                chosen = random.choice(candidates)
                print(f"📖 SQL Book Match Found: {chosen}")
                return chosen
        except Exception as e:
            print(f"Database query optimization trace: {e}")
            
        return None

    def close(self):
        self.cursor.close()
        self.conn.close()

def log(message):
    logging.debug(message)

# Fast bitscan utilizing Python's fast integer methods
def bitscan(bitboard):
    squares = []
    while bitboard:
        lsb = bitboard & -bitboard
        squares.append(lsb.bit_length() - 1)
        bitboard &= bitboard - 1
    return squares

# ==========================================
# CONSTANTS & SHIFT ATTACK DEFINITIONS
# ==========================================
WHITE = 0
BLACK = 1

PAWN   = 0
KNIGHT = 1
BISHOP = 2
ROOK   = 3
QUEEN  = 4
KING   = 5

PIECE_VALUES = {
    PAWN:   1050,
    KNIGHT: 2850,
    BISHOP: 3020,
    ROOK:   4920,
    QUEEN:  9120,
    KING:   9999999
}

FILE_A = 0x0101010101010101
FILE_B = 0x0202020202020202
FILE_G = 0x4040404040404040
FILE_H = 0x8080808080808080

NOT_FILE_A = 0xFFFFFFFFFFFFFFFE
NOT_FILE_H = 0x7F7F7F7F7F7F7F7F
NOT_FILE_AB = ~(FILE_A | FILE_B) & 0xFFFFFFFFFFFFFFFF
NOT_FILE_GH = ~(FILE_G | FILE_H) & 0xFFFFFFFFFFFFFFFF

RANK_1 = 0x00000000000000FF
RANK_2 = 0x000000000000FF00
RANK_3 = 0x0000000000FF0000
RANK_4 = 0x00000000FF000000
RANK_5 = 0x000000FF00000000
RANK_6 = 0x0000FF0000000000
RANK_7 = 0x00FF000000000000
RANK_8 = 0xFF00000000000000

# Precalculated Center Bits (d4, e4, d5, e5)
CENTER = 0x0000001818000000

KNIGHT_ATTACKS = [0] * 64
KING_ATTACKS = [0] * 64

W_KINGSIDE = 0b_0001 #1
W_QUEENSIDE = 0b_0010 #2
B_KINGSIDE = 0b_0100 #4
B_QUEENSIDE = 0b_1000 #8 

# ==========================================
# PIECE-SQUARE TABLES (White's Perspective)
# ==========================================

PAWN_PST = [
      0,  0,  0,  0,  0,  0,  0,  0,
     50, 50, 50, 50, 50, 50, 50, 50,
     10, 10, 20, 30, 30, 20, 10, 10,
      5,  5, 10, 25, 25, 10,  5,  5,
      0,  0,  0, 20, 20,  0,  0,  0,
      5, -5,-10,  0,  0,-10, -5,  5,
      5, 10, 10,-20,-20, 10, 10,  5,
      0,  0,  0,  0,  0,  0,  0,  0
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_PST = [
      0,  0,  0,  0,  0,  0,  0,  0,
      5, 10, 10, 10, 10, 10, 10,  5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      0,  0,  0,  5,  5,  0,  0,  0
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

KING_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]

PST_ROUTINES = {
    PAWN: PAWN_PST, KNIGHT: KNIGHT_PST, BISHOP: BISHOP_PST,
    ROOK: ROOK_PST, QUEEN: QUEEN_PST, KING: KING_PST
}

def init_step_piece_masks():
    king_offsets = [8, 9, 1, -7, -8, -9, -1, 7]
    for sq in range(64):
        sq_mask = 1 << sq
        k_mask = 0
        if sq_mask & NOT_FILE_A:
            if sq + 15 <= 63: k_mask |= (1 << (sq + 15))
            if sq - 17 >= 0:  k_mask |= (1 << (sq - 17))
        if sq_mask & NOT_FILE_AB:
            if sq + 6 <= 63:  k_mask |= (1 << (sq + 6))
            if sq - 10 >= 0:  k_mask |= (1 << (sq - 10))
        if sq_mask & NOT_FILE_H:
            if sq + 17 <= 63: k_mask |= (1 << (sq + 17))
            if sq - 15 >= 0:  k_mask |= (1 << (sq - 15))
        if sq_mask & NOT_FILE_GH:
            if sq + 10 <= 63: k_mask |= (1 << (sq + 10))
            if sq - 6 >= 0:   k_mask |= (1 << (sq - 6))
        KNIGHT_ATTACKS[sq] = k_mask
        
        g_mask = 0
        file_idx = sq % 8
        for d in king_offsets:
            to_sq = sq + d
            if 0 <= to_sq <= 63:
                to_file = to_sq % 8
                if abs(to_file - file_idx) <= 1:
                    g_mask |= (1 << to_sq)
        KING_ATTACKS[sq] = g_mask

init_step_piece_masks()

# =====================================================================
# Conversion function: Translates python-chess board into bitboards
# =====================================================================
def from_chess_board(board, book):
    position = Position(book)

    # 1. Reset bitboards to clean states
    position.bitboards = {
        (WHITE, PAWN): 0, (WHITE, KNIGHT): 0, (WHITE, BISHOP): 0,
        (WHITE, ROOK): 0, (WHITE, QUEEN): 0, (WHITE, KING): 0,
        (BLACK, PAWN): 0, (BLACK, KNIGHT): 0, (BLACK, BISHOP): 0,
        (BLACK, ROOK): 0, (BLACK, QUEEN): 0, (BLACK, KING): 0,
    }

    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            color = WHITE if piece.color == chess.WHITE else BLACK
            piece_type_map = {
                chess.PAWN: PAWN, chess.KNIGHT: KNIGHT, chess.BISHOP: BISHOP,
                chess.ROOK: ROOK, chess.QUEEN: QUEEN, chess.KING: KING
            }
            piece_type = piece_type_map[piece.piece_type]
            position.bitboards[(color, piece_type)] |= (1 << square)

    position.side_to_move = WHITE if board.turn == chess.WHITE else BLACK    
    position.movenumber = len(board.move_stack)
    
    # 2. FIX: Rebuild the string move history for accurate opening book matching
    position.move_history = []
    for m in board.move_stack:
        # Recreates standard 'e2e4' strings to compare against database lists
        position.move_history.append(m.uci())

    position.update_occupancy()
    return position


# ==========================================
# POSITION CLASS
# ==========================================
class Position:
    def __init__(self, book=None):
        self.bitboards = {
            (WHITE, PAWN):   0x000000000000FF00,
            (BLACK, PAWN):   0x00FF000000000000,
            (WHITE, ROOK):   0x0000000000000081,
            (BLACK, ROOK):   0x8100000000000000,
            (WHITE, KNIGHT): 0x0000000000000042,
            (BLACK, KNIGHT): 0x4200000000000000,
            (WHITE, BISHOP): 0x0000000000000024,
            (BLACK, BISHOP): 0x2400000000000000,
            (WHITE, QUEEN):  0x0000000000000008,
            (BLACK, QUEEN):  0x0800000000000000,
            (WHITE, KING):   0x0000000000000010,
            (BLACK, KING):   0x1000000000000000,
        }
        self.castling_rights = 15
        self.en_passant_sq = None

        self.killer_moves = [[None, None] for _ in range(64)]
        self.side_to_move = WHITE
        self.move_stack = []
        self.movenumber = 0
        self.move_history = []
        self.game_history = []
        self.db = ChessDatabase()

        if book is None:
            self.book = self.db.get_dynamic_book_move(self.move_history)
        else:
            self.book = book

        self.update_occupancy() 

    def get_position_hash(self):
        """
        Generates unique identifiers for board state
        """
        # convert bitboards dictionary into a sorted tuple state
        bitboard_state = tuple(sorted((key, value) for key, value in self.bitboards.items()))
        return (bitboard_state, self.side_to_move)


    def update_occupancy(self):
    # Reset all occupancy bitboards to 0
        self.white_pieces = 0
        self.black_pieces = 0
        
        # Rebuild color masks by OR-ing all piece bitboards together
        for piece in [PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING]:
            self.white_pieces |= self.bitboards[(WHITE, piece)]
            self.black_pieces |= self.bitboards[(BLACK, piece)]
            
        # Total combined board occupancy
        self.occupied = self.white_pieces | self.black_pieces

    def get_friendly_occupancy(self):
        """Returns the pre-calculated bitboard of the side whose turn it is."""
        return self.white_pieces if self.side_to_move == WHITE else self.black_pieces

    def get_enemy_occupancy(self):
        """Returns the pre-calculated bitboard of the opposing side."""
        return self.black_pieces if self.side_to_move == WHITE else self.white_pieces

    def get_sliding_bitmask(self, from_sq, directions, occupied):
            attack_mask = 0
            for d in directions:
                sq = from_sq
                while True:
                    # 1. Wrap prevention checking on the CURRENT valid square
                    if d in [1, 9, -7] and ((1 << sq) & FILE_H):
                        break
                    if d in [-1, 7, -9] and ((1 << sq) & FILE_A):
                        break

                    sq += d

                    # 2. FIX: Check array boundaries IMMEDIATELY after updating 'sq'
                    if sq < 0 or sq > 63:
                        break

                    # 3. Add this square to our attack mask
                    attack_mask |= (1 << sq)

                    # 4. If this square is occupied by ANY piece, our ray is blocked
                    if (1 << sq) & occupied:
                        break
                        
            return attack_mask

    def get_knight_attacks(self, sq): return KNIGHT_ATTACKS[sq]
    def get_king_attacks(self, sq): return KING_ATTACKS[sq]
    def get_bishop_attacks(self, sq, occupied): return self.get_sliding_bitmask(sq, [9, -9, 7, -7], occupied)
    def get_rook_attacks(self, sq, occupied): return self.get_sliding_bitmask(sq, [8, -8, 1, -1], occupied)
    def get_queen_attacks(self, sq, occupied): return self.get_bishop_attacks(sq, occupied) | self.get_rook_attacks(sq, occupied)

    # ======================================
    # MOVE GENERATORS
    # ======================================
    def generate_pawn_moves(self):
        moves = []
        promotion_pieces = [QUEEN, KNIGHT, ROOK, BISHOP]
        ep_mask = (1 << self.en_passant_sq) if self.en_passant_sq is not None else 0

        if self.side_to_move == WHITE:
            pawns = self.bitboards[(WHITE, PAWN)]
            single_push = (pawns << 8) & ~self.occupied

            for to_sq in bitscan(single_push & ~RANK_8): moves.append((to_sq - 8, to_sq, None, None))
            for to_sq in bitscan(single_push & RANK_8):
                for promo in promotion_pieces: moves.append((to_sq - 8, to_sq, None, promo))

            left_captures = ((pawns & NOT_FILE_A) << 7) & self.black_pieces
            for to_sq in bitscan(left_captures & ~RANK_8): moves.append((to_sq - 7, to_sq, self.get_piece_on_square(to_sq, BLACK), None))
            for to_sq in bitscan(left_captures & RANK_8):
                captured = self.get_piece_on_square(to_sq, BLACK)
                for promo in promotion_pieces: moves.append((to_sq - 7, to_sq, captured, promo))

            right_captures = ((pawns & NOT_FILE_H) << 9) & self.black_pieces
            for to_sq in bitscan(right_captures & ~RANK_8): moves.append((to_sq - 9, to_sq, self.get_piece_on_square(to_sq, BLACK), None))
            for to_sq in bitscan(right_captures & RANK_8):
                captured = self.get_piece_on_square(to_sq, BLACK)
                for promo in promotion_pieces: moves.append((to_sq - 9, to_sq, captured, promo))

            if ep_mask:
                white_ep_left = ((pawns & NOT_FILE_A) <<7) & ep_mask
                for to_sq in bitscan(white_ep_left):
                    moves.append((to_sq-7, to_sq, PAWN,None))
                
                white_ep_right = ((pawns & NOT_FILE_H) <<9) & ep_mask
                for to_sq in bitscan(white_ep_right):
                    moves.append((to_sq-9, to_sq, PAWN, None))

            double_push = ((single_push & RANK_3) << 8) & ~self.occupied
            for to_sq in bitscan(double_push): moves.append((to_sq - 16, to_sq, None, None))
    
        else:
            pawns = self.bitboards[(BLACK, PAWN)]
            single_push = (pawns >> 8) & ~self.occupied

            for to_sq in bitscan(single_push & ~RANK_1): moves.append((to_sq + 8, to_sq, None, None))
            for to_sq in bitscan(single_push & RANK_1):
                for promo in promotion_pieces: moves.append((to_sq + 8, to_sq, None, promo))

            left_captures = ((pawns & NOT_FILE_A) >> 9) & self.white_pieces
            for to_sq in bitscan(left_captures & ~RANK_1): moves.append((to_sq + 9, to_sq, self.get_piece_on_square(to_sq, WHITE), None))
            for to_sq in bitscan(left_captures & RANK_1):
                captured = self.get_piece_on_square(to_sq, WHITE)
                for promo in promotion_pieces: moves.append((to_sq + 9, to_sq, captured, promo))

            right_captures = ((pawns & NOT_FILE_H) >> 7) & self.white_pieces
            for to_sq in bitscan(right_captures & ~RANK_1): moves.append((to_sq + 7, to_sq, self.get_piece_on_square(to_sq, WHITE), None))
            for to_sq in bitscan(right_captures & RANK_1):
                captured = self.get_piece_on_square(to_sq, WHITE)
                for promo in promotion_pieces: moves.append((to_sq + 7, to_sq, captured, promo))

            if ep_mask:
                black_ep_left = ((pawns & NOT_FILE_A)<<9) & ep_mask
                for to_sq in bitscan(black_ep_left):
                    moves.append((to_sq+9, to_sq, PAWN, None))
                
                black_ep_right = ((pawns & NOT_FILE_H)<<7) & ep_mask
                for to_sq in bitscan(black_ep_right):
                    moves.append((to_sq+7, to_sq, PAWN,None))

            double_push = ((single_push & RANK_6) >> 8) & ~self.occupied
            for to_sq in bitscan(double_push): moves.append((to_sq + 16, to_sq, None, None))

        return moves
    
    def generate_knight_moves(self):
        moves = []
        color = self.side_to_move
        enemy = self.get_enemy_occupancy()
        friendly = self.get_friendly_occupancy()
        for from_sq in bitscan(self.bitboards[(color, KNIGHT)]):
            attacks = self.get_knight_attacks(from_sq) & ~friendly
            for to_sq in bitscan(attacks):
                captured = self.get_piece_on_square(to_sq, 1 - color) if (1 << to_sq) & enemy else None
                moves.append((from_sq, to_sq, captured, None))
        return moves

    def knight_vision(self, color):
        friendly = self.white_pieces if color == WHITE else self.black_pieces
        vision = 0
        for from_sq in bitscan(self.bitboards[(color, KNIGHT)]):
            vision += (self.get_knight_attacks(from_sq) & ~friendly).bit_count()
        return vision

    def generate_bishop_moves(self):
        moves = []
        color = self.side_to_move
        enemy = self.get_enemy_occupancy()
        friendly = self.get_friendly_occupancy()
        for from_sq in bitscan(self.bitboards[(color, BISHOP)]):
            attacks = self.get_bishop_attacks(from_sq, self.occupied) & ~friendly
            for to_sq in bitscan(attacks):
                captured = self.get_piece_on_square(to_sq, 1 - color) if (1 << to_sq) & enemy else None
                moves.append((from_sq, to_sq, captured, None))
        return moves

    def bishop_vision(self, color):
        friendly = self.get_friendly_occupancy()
        vision = 0
        for from_sq in bitscan(self.bitboards[(color, BISHOP)]):
            vision += (self.get_bishop_attacks(from_sq, self.occupied) & ~friendly).bit_count()
        return vision

    def generate_rook_moves(self):
        moves = []
        color = self.side_to_move
        enemy = self.get_enemy_occupancy()
        friendly = self.get_friendly_occupancy()
        for from_sq in bitscan(self.bitboards[(color, ROOK)]):
            attacks = self.get_rook_attacks(from_sq, self.occupied) & ~friendly
            for to_sq in bitscan(attacks):
                captured = self.get_piece_on_square(to_sq, 1 - color) if (1 << to_sq) & enemy else None
                moves.append((from_sq, to_sq, captured, None))
        return moves

    def rook_vision(self, color):
        friendly = self.get_friendly_occupancy()
        vision = 0
        for from_sq in bitscan(self.bitboards[(color, ROOK)]):
            vision += (self.get_rook_attacks(from_sq, self.occupied) & ~friendly).bit_count()
        return vision

# ======================================
    # GENERATE QUEEN MOVES
    # ======================================
# ======================================
    # GENERATE QUEEN MOVES
    # ======================================
    def generate_queen_moves(self):
        moves = []
        color = self.side_to_move
        enemy = self.get_enemy_occupancy()
        friendly = self.get_friendly_occupancy()
        
        # 1. Loop through every queen owned by the active side
        for from_sq in bitscan(self.bitboards[(color, QUEEN)]):
            # 2. Get the full attack bitmask using your real helper function
            #    and filter out squares blocked by friendly pieces
            attacks = self.get_queen_attacks(from_sq, self.occupied) & ~friendly
            
            # 3. Bitscan through individual attack targets
            for to_sq in bitscan(attacks):
                # 4. Correctly identify captures
                captured = self.get_piece_on_square(to_sq, 1 - color) if (1 << to_sq) & enemy else None
                
                # 5. Append a 4-item tuple to match your other piece structures (from, to, capture, promotion)
                moves.append((from_sq, to_sq, captured, None))
                
        return moves

    def queen_vision(self, color):
        friendly = self.get_friendly_occupancy()
        vision = 0
        for from_sq in bitscan(self.bitboards[(color, QUEEN)]):
            vision += (self.get_queen_attacks(from_sq, self.occupied) & ~friendly).bit_count()
        return vision

    def generate_king_moves(self):
        moves = []
        color = self.side_to_move
        enemy = self.get_enemy_occupancy()
        friendly = self.get_friendly_occupancy()
        for from_sq in bitscan(self.bitboards[(color, KING)]):
            attacks = self.get_king_attacks(from_sq) & ~friendly
            for to_sq in bitscan(attacks):
                captured = self.get_piece_on_square(to_sq, 1 - color) if (1 << to_sq) & enemy else None
                moves.append((from_sq, to_sq, captured, None))
        return moves
    
    def kingside_castle(self, color):
        moves = []
        
        # Combine enemy and friendly occupancy to find all pieces on the board
        total_occupancy = self.get_enemy_occupancy() | self.get_friendly_occupancy()
        
        # Get the 64-bit bitmask of squares the opponent is attacking
        attack_map = self.get_attack_map(BLACK if color == WHITE else WHITE)
        
        if color == WHITE:
            # 1. Check if squares 5 (f1) and 6 (g1) are empty
            white_empty_mask = (1 << 5) | (1 << 6)
            squares_are_empty = (total_occupancy & white_empty_mask) == 0
            
            # 2. Check if squares 4 (e1), 5 (f1), and 6 (g1) are safe from attack
            white_attack_mask = (1 << 4) | (1 << 5) | (1 << 6)
            squares_are_safe = (attack_map & white_attack_mask) == 0
            
            if squares_are_empty and squares_are_safe:
                # Append 3-item tuple matching your engine's move format
                moves.append((4, 6, None, None))
                
        elif color == BLACK:
            # 1. Check if squares 61 (f8) and 62 (g8) are empty
            black_empty_mask = (1 << 61) | (1 << 62)
            squares_are_empty = (total_occupancy & black_empty_mask) == 0
            
            # 2. Check if squares 60 (e8), 61 (f8), and 62 (g8) are safe from attack
            black_attack_mask = (1 << 60) | (1 << 61) | (1 << 62)
            squares_are_safe = (attack_map & black_attack_mask) == 0
            
            if squares_are_empty and squares_are_safe:
                # Append 3-item tuple matching your engine's move format
                moves.append((60, 62, None, None))
                
        return moves
    
    def queenside_castle(self, color):
        moves = []
        
        # Combine enemy and friendly occupancy to find all pieces on the board
        total_occupancy = self.get_enemy_occupancy() | self.get_friendly_occupancy()
        
        # Get the 64-bit bitmask of squares the opponent is attacking
        attack_map = self.get_attack_map(BLACK if color == WHITE else WHITE)
        
        if color == WHITE:
            # 1. Check if squares 3 (d1), 2 (c1), and 1 (b1) are empty
            white_empty_mask = (1 << 3) | (1 << 2) | (1 << 1)
            squares_are_empty = (total_occupancy & white_empty_mask) == 0
            
            # 2. Check if squares 4 (e1), 3 (d1), and 2 (c1) are safe from attack
            white_attack_mask = (1 << 4) | (1 << 3) | (1 << 2)
            squares_are_safe = (attack_map & white_attack_mask) == 0
            
            if squares_are_empty and squares_are_safe:
                # Append 3-item tuple matching your engine's move format
                moves.append((4, 2, None, None))
                
        elif color == BLACK:
            # 1. Check if squares 59 (d8), 58 (c8), and 57 (b8) are empty
            black_empty_mask = (1 << 59) | (1 << 58) | (1 << 57)
            squares_are_empty = (total_occupancy & black_empty_mask) == 0
            
            # 2. Check if squares 60 (e8), 59 (d8), and 58 (c8) are safe from attack
            black_attack_mask = (1 << 60) | (1 << 59) | (1 << 58)
            squares_are_safe = (attack_map & black_attack_mask) == 0
            
            if squares_are_empty and squares_are_safe:
                # Append 3-item tuple matching your engine's move format
                moves.append((60, 58, None, None))
                
        return moves



    def get_attack_map(self, side):
        attack_map = 0
        pawns = self.bitboards[(side, PAWN)]
        if side == WHITE: attack_map |= ((pawns & NOT_FILE_A) << 7) | ((pawns & NOT_FILE_H) << 9)
        else:
            attack_map |= ((pawns & NOT_FILE_A) >> 9) | ((pawns & NOT_FILE_H) >> 7)
            
        for sq in bitscan(self.bitboards[(side, KNIGHT)]): attack_map |= self.get_knight_attacks(sq)
        for sq in bitscan(self.bitboards[(side, KING)]):   attack_map |= self.get_king_attacks(sq)
        for sq in bitscan(self.bitboards[(side, BISHOP)] | self.bitboards[(side, QUEEN)]): attack_map |= self.get_bishop_attacks(sq, self.occupied)
        for sq in bitscan(self.bitboards[(side, ROOK)] | self.bitboards[(side, QUEEN)]):   attack_map |= self.get_rook_attacks(sq, self.occupied)
        return attack_map

    def get_king_square(self, color):
        king = self.bitboards[(color, KING)]
        return king.bit_length() - 1 if king else 63

    def king_safety(self, color):
        score = 0
        king_sq = self.get_king_square(color)
        enemy = BLACK if color == WHITE else WHITE
        if self.is_square_attacked(king_sq, enemy): score += 2000 if color == WHITE else -2000

        king_file = king_sq % 8
        shield_rank = king_sq + 8 if color == WHITE else king_sq - 8
        shield_squares = [shield_rank + offset for offset in [-1, 0, 1] if 0 <= king_file + offset <= 7]

        pawns = self.bitboards[(color, PAWN)]
        for sq in shield_squares:
            if 0 <= sq <= 63 and (pawns & (1 << sq)): score += 250 if color == WHITE else -250

        if color == WHITE and king_sq != 4:  score -= 50
        if color == BLACK and king_sq != 60: score += 50
        return score

    def generate_moves(self):
        pseudo = []
        pseudo.extend(self.generate_pawn_moves())
        pseudo.extend(self.generate_knight_moves())
        pseudo.extend(self.generate_bishop_moves())
        pseudo.extend(self.generate_rook_moves())
        pseudo.extend(self.generate_queen_moves())
        pseudo.extend(self.generate_king_moves())
        
        # ✅ FIX 1: Only generate castling moves for the current side to move!
        if self.side_to_move == WHITE:
            if self.castling_rights & W_KINGSIDE:
                pseudo.extend(self.kingside_castle(WHITE)) # Pass color if needed
            if self.castling_rights & W_QUEENSIDE:
                pseudo.extend(self.queenside_castle(WHITE))
        else:
            if self.castling_rights & B_KINGSIDE:
                pseudo.extend(self.kingside_castle(BLACK))
            if self.castling_rights & B_QUEENSIDE:
                pseudo.extend(self.queenside_castle(BLACK))

        legal_moves = []
        for move in pseudo:
            #If the move is a ghost move ignore it
            if not self.make_move(move):
                continue
            # After make_move, side_to_move has swapped, so the king we want 
            # to protect belongs to (1 - self.side_to_move)
            king_sq = self.get_king_square(1 - self.side_to_move)
            
            # Check if the opponent can attack our king right now
            if not self.is_square_attacked(king_sq, self.side_to_move): 
                legal_moves.append(move)
                
            self.undo_move() # This will now perfectly restore castling rights!
            
        return legal_moves

    def generate_vision(self):
        score = 0
        score += (self.knight_vision(WHITE) - self.knight_vision(BLACK)) * 10
        score += (self.bishop_vision(WHITE) - self.bishop_vision(BLACK)) * 8
        score += (self.rook_vision(WHITE) - self.rook_vision(BLACK)) * 6
        score += (self.queen_vision(WHITE) - self.queen_vision(BLACK)) * 2 
        return score

    def generate_capture_moves(self):
        return [m for m in self.generate_moves() if m[2] is not None]

    def get_piece_on_square(self, square, color):
        mask = 1 << square
        for piece in [PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING ]:
            if self.bitboards[(color, piece)] & mask: return piece
        return None

    def is_square_attacked(self, square, attacker_color):
        target_mask = 1 << square
        if self.get_knight_attacks(square) & self.bitboards[(attacker_color, KNIGHT)]: return True
        if self.get_king_attacks(square) & self.bitboards[(attacker_color, KING)]: return True

        pawns = self.bitboards[(attacker_color, PAWN)]
        if attacker_color == WHITE:
            if (((target_mask >> 7) & NOT_FILE_H) & pawns) or (((target_mask >> 9) & NOT_FILE_A) & pawns): return True
        else:
            if (((target_mask << 7) & NOT_FILE_A) & pawns) or (((target_mask << 9) & NOT_FILE_H) & pawns): return True

        if self.get_bishop_attacks(square, self.occupied) & (self.bitboards[(attacker_color, BISHOP)] | self.bitboards[(attacker_color, QUEEN)]): return True
        if self.get_rook_attacks(square, self.occupied) & (self.bitboards[(attacker_color, ROOK)] | self.bitboards[(attacker_color, QUEEN)]): return True
        return False

    def in_check(self, color):
        king_bb = self.bitboards[(color, KING)]
        if not king_bb: return False
        return self.is_square_attacked(bitscan(king_bb)[0], 1 - color)

    def make_move(self, move):
            from_sq, to_sq, captured_piece, promo_piece = move
            moving_piece = self.get_piece_on_square(from_sq, self.side_to_move)

            # 🛡️ Guard against ghost moves: if no piece exists, skip entirely
            if moving_piece is None:
                return False

            # CRITICAL FIX 1: Take the snapshot of variables BEFORE anything changes on the board
            old_castling_rights = self.castling_rights
            old_en_passant_sq = self.en_passant_sq
            
            # Push the raw unmodified historical flags onto the stack
            self.move_stack.append((move, moving_piece, self.side_to_move, old_castling_rights, old_en_passant_sq))

            # Now safely modify the board
            from_mask, to_mask = 1 << from_sq, 1 << to_sq
            self.bitboards[(self.side_to_move, moving_piece)] &= ~from_mask

            if captured_piece is not None:
                if moving_piece == PAWN and to_sq == old_en_passant_sq:
                    ep_victim_sq = to_sq - 8 if self.side_to_move == WHITE else to_sq + 8
                    self.bitboards[(1 - self.side_to_move, PAWN)] &= ~(1 << ep_victim_sq)
                else:
                    self.bitboards[(1 - self.side_to_move, captured_piece)] &= ~to_mask

            if promo_piece is not None: 
                self.bitboards[(self.side_to_move, promo_piece)] |= to_mask
            else:                       
                self.bitboards[(self.side_to_move, moving_piece)] |= to_mask

            # Revoke rights based on starting squares 
            if from_sq == 0:  self.castling_rights &= ~W_QUEENSIDE # a1
            if from_sq == 7:  self.castling_rights &= ~W_KINGSIDE  # h1
            if from_sq == 4:  self.castling_rights &= ~(W_KINGSIDE | W_QUEENSIDE) # e1

            if from_sq == 56: self.castling_rights &= ~B_QUEENSIDE # a8
            if from_sq == 63: self.castling_rights &= ~B_KINGSIDE  # h8
            if from_sq == 60: self.castling_rights &= ~(B_KINGSIDE | B_QUEENSIDE) # e8

            # Revoke rights if an opponent's corner rook is captured
            if to_sq == 7:    self.castling_rights &= ~W_KINGSIDE
            elif to_sq == 0:  self.castling_rights &= ~W_QUEENSIDE
            elif to_sq == 63: self.castling_rights &= ~B_KINGSIDE
            elif to_sq == 56: self.castling_rights &= ~B_QUEENSIDE

            # Castles Rook Movements
            if moving_piece == KING and from_sq == 4 and to_sq == 6:
                self.bitboards[(WHITE, ROOK)] &= ~(1 << 7); self.bitboards[(WHITE, ROOK)] |= (1 << 5)
            elif moving_piece == KING and from_sq == 4 and to_sq == 2:
                self.bitboards[(WHITE, ROOK)] &= ~(1 << 0); self.bitboards[(WHITE, ROOK)] |= (1 << 3)
            elif moving_piece == KING and from_sq == 60 and to_sq == 62:
                self.bitboards[(BLACK, ROOK)] &= ~(1 << 63); self.bitboards[(BLACK, ROOK)] |= (1 << 61)
            elif moving_piece == KING and from_sq == 60 and to_sq == 58:
                self.bitboards[(BLACK, ROOK)] &= ~(1 << 56); self.bitboards[(BLACK, ROOK)] |= (1 << 59)

            # En Passant Target management
            if moving_piece == PAWN and abs(from_sq - to_sq) == 16:
                self.en_passant_sq = (from_sq + to_sq) // 2
            else:
                self.en_passant_sq = None

            self.side_to_move ^= 1
            self.move_history.append(move)
            self.update_occupancy()
            return True
    def undo_move(self):
        if not self.move_stack: 
            return
        
        # 1. Pop the move and piece info, plus the state snapshot from when make_move was called
        move, moving_piece, side, old_castling_rights, old_en_passant_sq = self.move_stack.pop()
        from_sq, to_sq, captured_piece, promo_piece = move
        
        from_mask, to_mask = 1 << from_sq, 1 << to_sq

        # 2. Revert Promotion / Normal Piece Movement
        if promo_piece is not None:
            self.bitboards[(side, promo_piece)] &= ~to_mask
            self.bitboards[(side, PAWN)] |= from_mask
        else:
            self.bitboards[(side, moving_piece)] &= ~to_mask
            self.bitboards[(side, moving_piece)] |= from_mask

        # 3. Revert Captures (Handling Special En Passant Case)
        if captured_piece is not None:
            # Check if this move was an en passant capture
            if moving_piece == PAWN and to_sq == old_en_passant_sq:
                ep_victim_sq = to_sq - 8 if side == WHITE else to_sq +8
                self.bitboards[(1-side), PAWN] |= (1 << ep_victim_sq)
            # (Moving pawn diagonally to an empty square)
                # Regular capture
            else:
                self.bitboards[(1 - side, captured_piece)] |= to_mask

        # 4. Revert Castling Rook Movements
        if moving_piece == KING:
            if from_sq == 4 and to_sq == 6:    # White Kingside
                self.bitboards[(WHITE, ROOK)] &= ~(1 << 5); self.bitboards[(WHITE, ROOK)] |= (1 << 7)
            elif from_sq == 4 and to_sq == 2:  # White Queenside
                self.bitboards[(WHITE, ROOK)] &= ~(1 << 3); self.bitboards[(WHITE, ROOK)] |= (1 << 0)
            elif from_sq == 60 and to_sq == 62: # Black Kingside
                self.bitboards[(BLACK, ROOK)] &= ~(1 << 61); self.bitboards[(BLACK, ROOK)] |= (1 << 63)
            elif from_sq == 60 and to_sq == 58: # Black Queenside
                self.bitboards[(BLACK, ROOK)] &= ~(1 << 59); self.bitboards[(BLACK, ROOK)] |= (1 << 56)

        # 5. Restore State Flags
        self.side_to_move = side
        self.castling_rights = old_castling_rights
        self.en_passant_sq = old_en_passant_sq
        
        if self.move_history: 
            self.move_history.pop()
            
        self.update_occupancy()

    def get_move_value(self, move):
        """
        Scores a move based on MVV-LVA (Most Valuable Victim - Least Valuable Attacker).
        Ensures valuable captures (like a Queen) are searched first.
        """
        # Unpack the move tuple structure your engine uses
        from_sq, to_sq, captured_piece, promo_piece = move
        
        # If it's not a capture, give it base priority
        if captured_piece is None:
            return 0
            
        # Standard piece values for sorting weights
        piece_values = {
            'p': 1050, 'n': 2850, 'b': 3000, 'r': 5050, 'q': 9020, 'k': 9999999,
            'P': 1050, 'N': 2850, 'B': 3000, 'R': 5050, 'Q': 9020, 'K': 9999999
        }
        
        victim_value = piece_values.get(str(captured_piece), 0)
        enemy_color = BLACK if self.side_to_move ==WHITE else WHITE
        
        # Identify the attacker piece sitting on the starting square
        # (Replace self.get_piece_at with whatever your bitboard setup uses)
        attacker_piece = self.get_piece_on_square(from_sq, enemy_color) 
        attacker_value = piece_values.get(str(attacker_piece), 0)
        
        # MVV-LVA Formula: High victim value first, lower attacker value first
        return victim_value * 10 - attacker_value

    # ======================================
    # INTEGRATED EVALUATOR BLOCK
    # ======================================
    def evaluate(self):
        score = 0
        
        # 1. Material Evaluation
        for piece in PIECE_VALUES:
            # Avoid letting the King's infinite value break standard material counting
            if piece == KING:
                continue
            white_count = self.bitboards[(WHITE, piece)].bit_count()
            black_count = self.bitboards[(BLACK, piece)].bit_count()
            score += PIECE_VALUES[piece] * (white_count - black_count)

        # 2. Balanced Positional Bonuses (1050-pawn scale)
        white_pawns = self.bitboards[(WHITE, PAWN)]
        black_pawns = self.bitboards[(BLACK, PAWN)]
        
        score += 500 * (white_pawns & RANK_7).bit_count()
        score -= 500 * (black_pawns & RANK_2).bit_count()

        # 3. Development Bonuses (~4% of a pawn value, which is ~40 points)
        
        white_knights = self.bitboards[(WHITE, KNIGHT)]
        white_bishops = self.bitboards[(WHITE, BISHOP)]
        score += 40 * (white_knights & ~RANK_1).bit_count()
        score += 40 * (white_bishops & ~RANK_1).bit_count()

        black_knights = self.bitboards[(BLACK, KNIGHT)]
        black_bishops = self.bitboards[(BLACK, BISHOP)]
        score -= 40 * (black_knights & ~RANK_8).bit_count()
        score -= 40 * (black_bishops & ~RANK_8).bit_count()

        # 4. Piece Defense/Tactical Structure
        DEFENDED_BONUS = {PAWN: 10, KNIGHT: 30, BISHOP: 30, ROOK: 20, QUEEN: 10, KING: 0}
        white_attacks = self.get_attack_map(WHITE)
        black_attacks = self.get_attack_map(BLACK)

        for piece in range(6):
            if piece == KING: continue
            white_defended = (self.bitboards[(WHITE, piece)] & white_attacks).bit_count()
            score += DEFENDED_BONUS[piece] * white_defended

            black_defended = (self.bitboards[(BLACK, piece)] & black_attacks).bit_count()
            score -= DEFENDED_BONUS[piece] * black_defended

        # 5. King Safety 
        score += self.king_safety(WHITE)
        score -= self.king_safety(BLACK)

        # 6. Absolute Vision Map
        score += self.generate_vision()

        # 7. Negamax Side-to-Move Adjustment
        return score if self.side_to_move == WHITE else -score

    def move_score(self, move, ply=0):
        from_sq, to_sq, captured_piece, promotion_piece = move
        moving_piece = self.get_piece_on_square(from_sq, self.side_to_move)
        
        # Fallback safeguard
        if moving_piece is None: 
            return 0

        # TIER 1: KILLER MOVES (Highest priority non-captures)
        if move == self.killer_moves[ply][0]:    return 90000
        if move == self.killer_moves[ply][1]:    return 80000

        # TIER 2: CAPTURES (MVV-LVA: Most Valuable Victim - Least Valuable Assault)
        if captured_piece is not None:
            # Scale factor puts tactical captures safely above quiet moves
            return 10000 + (PIECE_VALUES[captured_piece] // 100) - (PIECE_VALUES[moving_piece] // 1000)

        # TIER 3: PROMOTIONS
        if promotion_piece is not None:
            return 9000 + PIECE_VALUES[promotion_piece]

        # TIER 4: QUIET MOVES (Ordered by Piece-Square Table changes)
        pst = PST_ROUTINES[moving_piece]
        
        # Calculate board indexes matching White orientation
        if self.side_to_move == WHITE:
            from_idx = from_sq
            to_idx = to_sq
        else:
            # Flip row indexes vertically for Black [0..7] -> [56..63]
            from_idx = (7 - (from_sq // 8)) * 8 + (from_sq % 8)
            to_idx = (7 - (to_sq // 8)) * 8 + (to_sq % 8)

        # Score is determined by positional improvement
        position_bonus = pst[to_idx] - pst[from_idx]
        return position_bonus

    # Quiescence node tracker integrated
# Optimized Quiescence Search
    def quiescence(self, alpha, beta, stats=None):
        if stats: 
            stats["qnodes"] += 1
        
        # 1. Stand-pat score
        stand_pat = self.evaluate()
        
        if stand_pat >= beta: 
            return beta
        if stand_pat > alpha: 
            alpha = stand_pat

        # 2. Global Delta Pruning:
        # We add a buffer (e.g., 200) to ensure we don't prune positions where a 
        # pawn capture turns into a massive promotion swing.
        QUEEN_VALUE = 9020 
        PROMOTION_BUFFER = 8000 # Approximate queen value minus pawn value
        if stand_pat + QUEEN_VALUE + PROMOTION_BUFFER < alpha:
            return alpha

        # 3. Generate raw captures
        captures = self.generate_capture_moves()
        
        # 4. FIXED Sorting: Extract the captured piece from the TUPLE index!
        # Assuming your tuple format is: (from_sq, to_sq, captured_piece, promo_piece)
        # We look up the actual piece value directly from your PIECE_VALUES dictionary.
        if len(captures) > 1:
            captures.sort(
                key=lambda m: PIECE_VALUES.get(m[2], 0), 
                reverse=True
            )

        for move in captures:
            # Unpack the tuple safely
            from_sq, to_sq, captured_piece, promo_piece = move

            # 5. Move-Specific Delta Pruning
            captured_val = PIECE_VALUES.get(captured_piece, 0)
            
            # Check for promotion value bonuses
            promo_val = 0
            if promo_piece:
                promo_val = PIECE_VALUES.get(promo_piece, 0) - PIECE_VALUES.get('P', 100)
            
            # If the current score + what we stand to gain cannot beat alpha, skip it!
            if stand_pat + captured_val + promo_val + 200 < alpha:
                continue

            # 6. Make and verify move legality
            if not self.make_move(move):
                continue
            # Note: side_to_move has swapped after make_move, so check if the player
            # who just moved left their own king in check.
            if self.in_check(1 - self.side_to_move): 
                self.undo_move()
                continue
                
            score = -self.quiescence(-beta, -alpha, stats)
            self.undo_move()
            
            if score >= beta: 
                return beta
            alpha = max(alpha, score)
                
        return alpha
    
    def alpha_beta(self, depth, alpha, beta, stats=None):
        """
        Standalone Alpha-Beta search function using the Negamax framework.
        Returns the evaluation score from the perspective of the side to move.
        """
        if stats:
            stats["nodes"] += 1

        if hasattr(self, 'game_history'):
                # Check if this exact layout has happened in your history. 
                # A tuple of your bitboard dictionary values is unique to this layout.
                current_layout = tuple(sorted((k, v) for k, v in self.bitboards.items()))
                
                # If your engine recognizes it has reached this board layout before during this game,
                # score it as a draw (0) to break the loop!
                if hasattr(self, '_layout_history') and self._layout_history.count(current_layout) >= 2:
                    return 0

        # 1. Base Case: Leaf node reached, transition to Quiescence Search
        if depth == 0:
            return self.quiescence(alpha, beta, stats)

        # 2. Generate and filter legal moves
        moves = self.generate_moves()  # Ensure these are strictly legal

        # 3. Leaf Case: No legal moves available (Checkmate or Stalemate)
        if not moves:
            if self.in_check(self.side_to_move):
                # Checkmate: Return a massive negative score, adjusted by depth
                # Subtracting depth ensures the engine chooses the quickest checkmate
                return -999999 + (4 - depth) 
            else:
                # Stalemate: Value is a dead draw (0)
                return 0

        # 4. Optional but Highly Recommended: Move Ordering
        # Searching the best moves first (like captures or killer moves) multiplies performance.
        if len(moves) > 1:
            moves.sort(key=lambda m: self.move_score(m), reverse=True)

        # 5. Search Loop
        best_score = -float('inf')
        
        for move in moves:
            self.make_move(move)
            
            # Negamax recursive call: invert alpha/beta bounds and negate the result
            score = -self.alpha_beta(depth - 1, -beta, -alpha, stats)
            
            self.undo_move()

            # Fail-hard Beta Cutoff: The opponent has a better option elsewhere, prune this branch
            if score >= beta:
                return beta
                
            if score > best_score:
                best_score = score
                if score > alpha:
                    alpha = score

        return alpha

# ==========================================
# MINIMAX + SEARCH ALGORITHMS
# ==========================================
def minimax(position, depth, alpha, beta, maximizing, stats, ply):
    stats["nodes"] += 1
    if depth == 0:
        return position.quiescence(alpha, beta, stats)

    moves = position.generate_moves()
    # FIX: Pass the actual depth layer 'ply' to use layer-specific killer moves
    moves.sort(key=lambda move: position.move_score(move, ply), reverse=True)

    if not moves:
        king_sq = position.get_king_square(position.side_to_move)
        if position.is_square_attacked(king_sq, 1 - position.side_to_move):
            return -9999999 if maximizing else 9999999
        return 0

    if maximizing:
        best_score = -1000000000
        for move in moves:
            position.make_move(move)
            score = minimax(position, depth - 1, alpha, beta, False, stats, ply + 1)
            position.undo_move()
            best_score = max(best_score, score)
            alpha = max(alpha, score)
            if beta <= alpha:
                stats["cutoffs"] += 1
                if move[2] is None:
                    position.killer_moves[ply][1] = position.killer_moves[ply][0]
                    position.killer_moves[ply][0] = move
                break
        return best_score
    else:
        best_score = 1000000000
        for move in moves:
            position.make_move(move)
            score = minimax(position, depth - 1, alpha, beta, True, stats, ply + 1)
            position.undo_move()
            best_score = min(best_score, score)
            beta = min(beta, score)
            if beta <= alpha:
                stats["cutoffs"] += 1
                break
        return best_score

def find_best_move(position, depth):
    """
    Root search function that calls alpha_beta and returns the actual move object.
    """
    stats = {"nodes": 0, "qnodes": 0}
    best_move = None
    best_score = -float('inf')
    
    # Start with wide open alpha/beta windows
    alpha = -float('inf')
    beta = float('inf')
    
    moves = position.generate_moves()
    if not moves:
        return None # Game over
        
    # Optional: Sort root moves
    if len(moves) > 1:
        moves.sort(key=lambda m: position.move_score(m), reverse=True)

    print(f"🤖 Thinking manually (Depth {depth})...")
    import time
    start_time = time.time()

    for move in moves:
        position.make_move(move)
        # Evaluate this root move
        score = -position.alpha_beta(depth - 1, -beta, -alpha, stats)
        position.undo_move()
        
        if score > best_score:
            best_score = score
            best_move = move
            # Narrow alpha down for subsequent moves
            alpha = max(alpha, score)
            
    elapsed = time.time() - start_time
    print(f"best move:{best_move}, best_score: {best_score}")
    print(f"Search stats - Nodes: {stats['nodes']}, QNodes: {stats['qnodes']}, Time: {elapsed:.3f}s")
    
    return best_move, best_score

def move_to_indices(move, side):
    if move == "O-O" :   return (4,6,None) if side == WHITE else (60,62, None)
    if move == "O-O-O" : return (4,2, None) if side == WHITE else (60,58, None)
    cleaned_move = move.replace("x","")
    files = "abcdefgh"
    from_sq = (int(cleaned_move[1]) - 1) * 8 + files.index(cleaned_move[0])
    to_sq = (int(cleaned_move[3]) - 1) * 8 + files.index(cleaned_move[2])
    return (from_sq, to_sq, None,None)

# ==========================================
# EXECUTION TEST
# ==========================================
if __name__ == "__main__":
    position = Position()
    for depth in range(4, 5):
        best_move, score = find_best_move(position, depth)
        print(f"Depth {depth}: Calculated Move Vector -> {best_move} Score Evaluation -> ({score})")