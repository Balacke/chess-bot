import pytest
from pytest import approx
import chess
from chess_engine_trial import from_chess_board
from chess_engine_trial import Position

# ==========================================
# SIMPLE BITBOARD CHESS ENGINE FOUNDATION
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
    KING: 9999999
}


# ==========================================
# FILE MASKS
# ==========================================

FILE_A = 0x0101010101010101
FILE_B = 0X0202020202020202
FILE_H = 0x8080808080808080

NOT_FILE_A = ~FILE_A & 0xFFFFFFFFFFFFFFFF
NOT_FILE_H = ~FILE_H & 0xFFFFFFFFFFFFFFFF


# ==========================================
# RANK MASKS
# ==========================================
RANK_1 = 0X00000000000000FF
RANK_2 = 0x000000000000FF00
RANK_3 = 0X0000000000FF0000
RANK_4 = 0x00000000FF000000
RANK_5 = 0x000000FF00000000
RANK_6 = 0x0000FF0000000000
RANK_7 = 0x00FF000000000000
RANK_8 = 0XFF00000000000000



@pytest.fixture
def board():
    return Position()




def test_move_score_capture():
    #test 1
    board = Position()
    board.make_move((12,28,None,None)) #e2-e4
    board.make_move((51,35, None, None)) #d7-d5

    move = (28,35, PAWN,None)
    score = board.move_score(move)
    expected = (
       10* PIECE_VALUES[PAWN] 
       - PIECE_VALUES[PAWN]
    )
    print(move)
    print(expected)
    print(score)
    assert score == expected

    #test2
    board = Position()
    board.make_move((1,18, None, None))
    board.make_move((51, 35, None,None))
    move = (18, 35, PAWN,None)
    print(board)
    print(board.side_to_move)
    print(board.get_piece_on_square(35, BLACK))

    score = board.move_score(move)
    expected = 10 * PIECE_VALUES[PAWN] - PIECE_VALUES[KNIGHT]
    print(move, expected, score)
    assert score == expected

    # test 3
    board = Position()

    board.make_move((12, 28, None,None))  # e4
    board.make_move((51, 35, None,None))  # d5

    move = (3, 35, PAWN,None)  # Qxd5 (assuming 3 is white queen)

    print(board.get_piece_on_square(3, WHITE))
    print(board.get_piece_on_square(35, BLACK))

    score = board.move_score(move)

    expected = (
        10 * PIECE_VALUES[PAWN]
        - PIECE_VALUES[QUEEN]
    )

    assert score == expected

    #test 4
    board = Position()

    board.make_move((12, 28, None,None)) #e4
    board.make_move((52, 36, None,None)) #e5
    board.make_move((3, 21, None,None)) #Qf3
    board.make_move((51, 43, None,None)) #d6
    board.make_move((21, 53, PAWN,None)) #Qxf7

    move = (60,53, QUEEN,None) #Kxf7
    print(board.get_piece_on_square(53, WHITE))
    print(board.get_piece_on_square(60, BLACK))

    score = board.move_score(move)
    expected = (
        10 * PIECE_VALUES[QUEEN]
        - PIECE_VALUES[KING]
    )
    print(score)
    print(expected)
    assert score == expected

def test_in_check():
    #test 1
    board = Position()

    board.make_move((12, 28, None,None)) #e4
    board.make_move((52, 36, None,None)) #e5
    board.make_move((3, 21, None,None)) #Qf3
    board.make_move((51, 43, None,None)) #d6
    board.make_move((21, 53, PAWN,None)) #Qxf7

    assert board.in_check(BLACK) == True
    # test 2
    board = Position()

    board.make_move((12,28,None,None)) #e4
    board.make_move((52, 36, None,None)) #e5
    board.make_move((13,29,None,None)) #f4
    board.make_move((36, 29, PAWN,None)) #exf4

    assert board.in_check(WHITE) == None
    
    #test 3
    board = Position()

    board.make_move((11,27, None,None)) #d4
    board.make_move((51, 35, None,None)) #d5
    board.make_move((2, 29, None,None)) #Bf4
    board.make_move((57, 42, None,None )) #Nc6
    board.make_move((1, 18, None,None)) #Nc3
    board.make_move((42, 25, None,None)) #Nb4
    board.make_move((12, 28, None,None)) #e5
    board.make_move((25, 10, PAWN,None)) #Nxc2

    assert board.in_check(WHITE) == True

    #test 4
    board = Position()

    board.make_move((12,28, None,None)) #e4
    board.make_move((52, 36, None,None)) #e5
    board.make_move((11, 27, None,None)) #d4
    board.make_move((57, 42, None,None)) #Nc3
    board.make_move((13,29, None,None)) #f4
    board.make_move((59, 31, None,None)) #Qh4
    
    assert board.in_check(WHITE) == True


def test_en_passant():
    """
    tests if en passant correctly generates, executes and undos.
    """
    board = Position()
    board.make_move((12,28,None,None)) # e4
    board.make_move((48,40,None, None)) # a6
    board.make_move((28,36, None,None)) #e5

    assert board.en_passant_sq is None, f"Expected EP square to be None, got {board.en_passant_sq}"
    board.make_move((51, 35,None, None))

    expected_ep_sq = 43
    print(f"Checking en passant square... Found: {board.en_passant_sq}")
    assert board.en_passant_sq == expected_ep_sq, f"EP Square error! expected {expected_ep_sq}, found {board.en_passant_sq}"
    print(" Success to_sq is d6")

    legal_moves = board.generate_moves()
    ep_move = (36, 43, PAWN, None)

    has_ep_move = ep_move in legal_moves
    assert has_ep_move, "Failure, no En Passant move generated"
    print("success: En Passant move successfully generated")

    print("executing capture")
    board.make_move(ep_move)

    black_pawns_occupancy = board.bitboards[(BLACK, PAWN)]
    pawn_still_on_d5 = (black_pawns_occupancy & (1 << 35)) !=0
    assert pawn_still_on_d5, "Failure, Pawn still on d5"

    white_pawns_occupancy = board.bitboards[(WHITE, PAWN)]
    pawn_landed_on_d6 = (white_pawns_occupancy & (1 << 43)) != 0
    assert pawn_landed_on_d6, "Failure pawn did not land on d6"
    print("Success pawn landed on d6")

    print("Step 5: Undoing En Passant capture...")
    board.undo_move()
    
    # Re-verify states rolled back accurately
    black_pawns_restored = (board.bitboards[(BLACK, PAWN)] & (1 << 35)) != 0
    white_pawns_reverted = (board.bitboards[(WHITE, PAWN)] & (1 << 36)) != 0
    
    assert black_pawns_restored, "❌ FAILURE: Undo didn't bring the Black pawn back to d5!"
    assert white_pawns_reverted, "❌ FAILURE: Undo didn't bring the White pawn back to e5!"
    assert board.en_passant_sq == expected_ep_sq, f"❌ FAILURE: Undo didn't restore the EP square flag back to {expected_ep_sq}!"
    assert board.side_to_move == WHITE, "❌ FAILURE: Undo didn't restore the turn back to White!"
    
    print(" ✅ SUCCESS: Undo perfectly restored board state, flags, and bitboards!")
    print("--- EN PASSANT TESTS PASSED ---")


pytest.main(["-v", "--tb=line", "-rN", __file__])


