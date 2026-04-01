from flask import Flask, render_template, jsonify, request
import random
import copy

app = Flask(__name__)

def is_valid(board, row, col, num):
    for j in range(9):
        if j != col and board[row][j] == num:
            return False
    for i in range(9):
        if i != row and board[i][col] == num:
            return False
    box_row = (row // 3) * 3
    box_col = (col // 3) * 3
    for i in range(3):
        for j in range(3):
            if (box_row + i != row or box_col + j != col) and board[box_row + i][box_col + j] == num:
                return False
    return True

def find_empty(board):
    for i in range(9):
        for j in range(9):
            if board[i][j] == 0:
                return i, j
    return None


def solve_board(board):
    empty = find_empty(board)
    if not empty:
        return True
    row, col = empty
    for num in range(1, 10):
        if is_valid(board, row, col, num):
            board[row][col] = num
            if solve_board(board):
                return True
            board[row][col] = 0
    return False


def count_solutions(board, cap=2):
    empty = find_empty(board)
    if not empty:
        return 1
    row, col = empty
    count = 0
    for num in range(1, 10):
        if is_valid(board, row, col, num):
            board[row][col] = num
            count += count_solutions(board, cap)
            board[row][col] = 0
            if count >= cap:
                return cap
    return count


def generate_full_board():
    board = [[0 for _ in range(9)] for _ in range(9)]
    numbers = list(range(1, 10))
    def fill():
        empty = find_empty(board)
        if not empty:
            return True
        row, col = empty
        random.shuffle(numbers)
        for num in numbers:
            if is_valid(board, row, col, num):
                board[row][col] = num
                if fill():
                    return True
                board[row][col] = 0
        return False
    fill()
    return board


def generate_puzzle():
    # Генерируем полностью заполненное корректное поле
    solution = generate_full_board()
    puzzle = copy.deepcopy(solution)
    # Убираем числа, но сохраняем единственность решения
    removals = random.randint(40, 48)
    positions = [(i, j) for i in range(9) for j in range(9)]
    random.shuffle(positions)
    removed = 0
    for row, col in positions:
        if removed >= removals:
            break
        backup = puzzle[row][col]
        puzzle[row][col] = 0
        test_board = copy.deepcopy(puzzle)
        # Проверяем, что у пазла ровно одно решение
        if count_solutions(test_board, cap=2) != 1:
            puzzle[row][col] = backup
            continue
        removed += 1
    return puzzle, solution

def is_solved(board):
    for i in range(9):
        for j in range(9):
            if board[i][j] == 0:
                return False
    return True


def is_board_valid(board):
    # Ровненько проверка, что поле соблюдает правила Судоку
    for i in range(9):
        row = [x for x in board[i] if x != 0]
        if len(row) != len(set(row)):
            return False

    for j in range(9):
        col = [board[i][j] for i in range(9) if board[i][j] != 0]
        if len(col) != len(set(col)):
            return False

    for block_row in range(3):
        for block_col in range(3):
            block = []
            for i in range(block_row*3, block_row*3 + 3):
                for j in range(block_col*3, block_col*3 + 3):
                    if board[i][j] != 0:
                        block.append(board[i][j])
            if len(block) != len(set(block)):
                return False

    return True

# Store puzzles in memory
game_state = {
    'current_board': None,
    'original_board': None,
    'solution': None,
    'error_count': 0
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/new-game', methods=['GET'])
def new_game():
    puzzle, solution = generate_puzzle()
    # puzzle — частично скрытая начальная доска
    game_state['original_board'] = copy.deepcopy(puzzle)
    game_state['current_board'] = copy.deepcopy(puzzle)
    game_state['solution'] = copy.deepcopy(solution)
    game_state['error_count'] = 0
    return jsonify(board=puzzle, error_count=0)

@app.route('/api/check-move', methods=['POST'])
def check_move():
    data = request.json
    row = data.get('row')
    col = data.get('col')
    num = data.get('num')

    if not (0 <= row < 9 and 0 <= col < 9 and 1 <= num <= 9):
        return jsonify(valid=False, message="Неверный ввод")

    if game_state['original_board'][row][col] != 0:
        return jsonify(valid=False, message="Клетка уже заполнена", error_count=game_state['error_count'])

    game_state['current_board'][row][col] = num

    # Проверка по эталонному решению
    if game_state['solution'] and game_state['solution'][row][col] == num:
        return jsonify(valid=True, message="Правильно", error_count=game_state['error_count'])

    game_state['error_count'] += 1
    return jsonify(valid=False, message="Неверно, попробуйте ещё", error_count=game_state['error_count'])

@app.route('/api/check-solution', methods=['GET'])
def check_solution():
    board = game_state['current_board']
    if not board or not game_state['solution']:
        return jsonify(solved=False)

    if board == game_state['solution']:
        return jsonify(solved=True)

    return jsonify(solved=False)

@app.route('/api/get-board', methods=['GET'])
def get_board():
    return jsonify(board=game_state['current_board'], error_count=game_state['error_count'])

@app.route('/api/solve', methods=['GET'])
def solve():
    if not game_state['current_board']:
        return jsonify(error='no game'), 400
    solved = copy.deepcopy(game_state['current_board'])
    if not solve_board(solved):
        return jsonify(error='unsolvable'), 400
    return jsonify(solution=solved)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)