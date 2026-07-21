"""
I did use ai to help me learn some of the magic mock methods
"""

import pytest
from unittest.mock import patch, MagicMock
import json
from back_front_conn import app
import chess
import back_front_conn as module_under_test

@pytest.fixture
def client():
    # Configure Flask app for testing
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# The bottom patch ('back_front_conn.from_chess_board') goes to the first argument
# The top patch ('back_front_conn.find_best_move') goes to the second argument
@patch('back_front_conn.find_best_move')
@patch('back_front_conn.from_chess_board')
def test_get_move_success(mock_from_board, mock_find_best, client):
    # 1. Setup the mock return values
    mock_position = MagicMock()
    mock_from_board.return_value = mock_position
    
    # Simulating a raw move return: (from_sq, to_sq, captured, promo)
    mock_find_best.return_value = ((12, 28, None, None), 3000)

    # 2. Make a POST request to the endpoint with a starting FEN
    payload = {"fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"}
    response = client.post('/get-move', json=payload)

    # 3. Assertions
    assert response.status_code == 200
    data = response.get_json()
    assert data['checkmate'] is False
    assert data['score'] == 3000
    assert data['move'] == [12, 28, None, None]



def test_save_move_to_db_success():
    """
    Tests that save_move_to_db correctly triggers database interactions.
    """
    # --- Arrange ---
    # 1. Uses the proper piece type value from my engine's database setup 
    # (e.g., 0 for 'WHITE_PAWN')
    piece_type = 0  
    from_sq = 12   # e2
    to_sq = 28     # e4
    captured_piece = None  
    
    # Reset tracking state for an isolated unit test environment
    module_under_test.move_number = 0
    module_under_test.idgame_session = 101

    # 2. Build mock responses for the DB layers
    mock_cursor = MagicMock()
    mock_connection = MagicMock()
    #  Makes sure calling connection.cursor() returns the mock_cursor object
    mock_connection.cursor.return_value = mock_cursor

    # --- Act ---
    # Target the internal connection utility and replace it with a Mock wrapper
    with patch.object(module_under_test, 'get_db_connection') as mock_get_conn:
        # Define what the mocked function returns when called
        mock_get_conn.return_value = mock_connection
        
        # Execute the real code under test
        module_under_test.save_move_to_db(piece_type, from_sq, to_sq, captured_piece)

    # --- Assert ---
    # This works because mock_get_conn is a Mock object, not a real function
    mock_get_conn.assert_called_once()
    mock_connection.close.assert_called_once()

    # Confirm the command was actually prepared and sent out
    assert mock_cursor.execute.call_count == 1
    assert mock_connection.commit.call_count == 1

    # Pull out structural call arguments to verify exact parameters sent to SQL
    call_args = mock_cursor.execute.call_args
    assert "INSERT INTO piece_move" in call_args[0][0]

    # Validate parameters: (idgame_session, move_number, piece_type, from_sq, to_sq, idcaptured_piece)
    params = call_args[0][1]
    assert params[0] == 101              # Session ID matches state
    assert params[1] == 1                # Move counter was incremented
    assert params[2] == piece_type       # Piece type matches
    assert params[3] == from_sq          # Source index matches
    assert params[4] == to_sq            # Destination index matches
    assert params[5] is None             # No capture occurred

def test_save_move_to_db_handles_exception():
    """
    Tests that the function handles database errors gracefully without crashing.
    """
    piece_type = chess.KNIGHT
    from_sq = chess.G1
    to_sq = chess.F3
    captured_piece = chess.PAWN

    # Reset global state
    module_under_test.move_number = 5
    module_under_test.idgame_session = 101

    # Mock connection to raise an error on execute
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = Exception("DB Connection Lost")
    mock_connection.cursor.return_value = mock_cursor

    with patch.object(module_under_test, 'get_db_connection', return_value=mock_connection):
        # The function should catch the error and print it, not raise an exception
        try:
            module_under_test.save_move_to_db(piece_type, from_sq, to_sq, captured_piece)
        except Exception:
            pytest.fail("save_move_to_db raised an exception unexpectedly")

    # Verify that commit was NOT called because of the error
    mock_connection.commit.assert_not_called()
    # Verify close was still called in the finally block
    mock_connection.close.assert_called_once()

def test_save_move_to_db_increments_counter():
    """
    Verifies that the global move_number increments correctly across calls.
    """
    # Reset
    module_under_test.move_number = 10
    
    mock_cursor = MagicMock()
    mock_connection = MagicMock()
    mock_connection.cursor.return_value = mock_cursor

    with patch.object(module_under_test, 'get_db_connection', return_value=mock_connection):
        # First call
        module_under_test.save_move_to_db(chess.PAWN, chess.E2, chess.E4, None)
        assert module_under_test.move_number == 11
        
        # Second call
        module_under_test.save_move_to_db(chess.KNIGHT, chess.G1, chess.F3, None)
        assert module_under_test.move_number == 12

    # Verify execute was called twice
    assert mock_cursor.execute.call_count == 2


pytest.main(["-v", "--tb=line", "-rN", __file__])