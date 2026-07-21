"""
Function that checks if the queen is attacked.
"""
import chess

def queen_is_attacked(board, color):
    #Checks if queen of given color is atteacked
    queen_square = board.pieces(chess.QUEEN, color).pop()

    #Checks which color the opponent is
    if color == chess.BLACK:
        opponent_color = chess.WHITE
    elif color == chess.WHITE:
        opponent_color = chess.BLACK

    #returns a boolean
    return board.is_attacked_by(opponent_color, queen_square)



board = chess.Board()
print(board.legal_moves)

board.push_san("e4")
print(queen_is_attacked(board, color=chess.WHITE))
board.push_san("e5")
print(queen_is_attacked(board, color=chess.BLACK))

print(board)

board.push_san("Nf3")
print(queen_is_attacked(board, color=chess.WHITE))
board.push_san("Nc6")
print(queen_is_attacked(board, color=chess.BLACK))

print(board)

board.push_san("Nxe5")
print(queen_is_attacked(board, color=chess.WHITE))

print(board)
board.push_san("Qf6")
print(queen_is_attacked(board, color=chess.BLACK))

print(board)
board.push_san("Qf3")
print(board)

print(queen_is_attacked(board, color=chess.WHITE))
