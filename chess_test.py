"""
Testing and learning about the chess library
"""

import chess

#create a new board
board = chess.Board()

#view legal moves
print(board.legal_moves)

#make moves using standard chess notation
board.push_san("e4") #white plays e4
board.push_san("e5") #black plays e5
board.push_san("Nf3") #white plays knight to f3

#print the board
print(board)
board.is_attacked_by