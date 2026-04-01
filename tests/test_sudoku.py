import pytest

from sudokugame import app


def test_error_counter_increments_on_wrong_move_and_preserves_after_correct_move():
    client = app.test_client()

    new_game_resp = client.get('/api/new-game')
    assert new_game_resp.status_code == 200
    new_game_data = new_game_resp.get_json()
    assert new_game_data['error_count'] == 0

    board = new_game_data['board']
    solve_resp = client.get('/api/solve')
    assert solve_resp.status_code == 200
    solution = solve_resp.get_json()['solution']

    row, col = next((i, j) for i in range(9) for j in range(9) if board[i][j] == 0)
    correct_value = solution[row][col]
    wrong_value = next(value for value in range(1, 10) if value != correct_value)

    wrong_move_resp = client.post(
        '/api/check-move',
        json={'row': row, 'col': col, 'num': wrong_value},
    )
    assert wrong_move_resp.status_code == 200
    wrong_move_data = wrong_move_resp.get_json()
    assert wrong_move_data['valid'] is False
    assert wrong_move_data['error_count'] == 1

    state_resp = client.get('/api/get-board')
    assert state_resp.status_code == 200
    assert state_resp.get_json()['error_count'] == 1

    correct_move_resp = client.post(
        '/api/check-move',
        json={'row': row, 'col': col, 'num': correct_value},
    )
    assert correct_move_resp.status_code == 200
    correct_move_data = correct_move_resp.get_json()
    assert correct_move_data['valid'] is True
    assert correct_move_data['error_count'] == 1
