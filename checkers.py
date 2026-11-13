import os
import json
import time
import random
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

SAVE_FILE = 'savegame.json'
EMPTY = 0
W_MAN, B_MAN = 1, 2
W_KING, B_KING = 3, 4

class CheckersGame:
    def __init__(self):
        self.difficulty = 'easy'
        self.reset()

    def reset(self):
        self.board = [[EMPTY] * 8 for _ in range(8)]
        for r in range(8):
            for c in range(8):
                if (r + c) % 2 == 1:
                    if r < 3:
                        self.board[r][c] = B_MAN
                    elif r > 4:
                        self.board[r][c] = W_MAN
        self.turn = 'white'
        self.must_continue_from = None
        self.status = 'Ваш ход (Белые)'
        self.game_over = False
        self.move_count = 0
        self.captured_by_white = 0
        self.captured_by_black = 0
        self.elapsed_seconds = 0

    def is_white(self, p):
        return p in (W_MAN, W_KING)

    def is_black(self, p):
        return p in (B_MAN, B_KING)

    def is_king(self, p):
        return p in (W_KING, B_KING)

    def get_valid_moves_for_board(self, board, color, must_continue=None):
        captures = []
        steps = []
        for r in range(8):
            for c in range(8):
                if must_continue and (r, c) != must_continue:
                    continue
                p = board[r][c]
                if (color == 'white' and not self.is_white(p)) or (color == 'black' and not self.is_black(p)):
                    continue

                for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                    if not self.is_king(p):
                        rm, cm = r + dr, c + dc
                        re, ce = r + 2 * dr, c + 2 * dc
                        if 0 <= re < 8 and 0 <= ce < 8:
                            mp = board[rm][cm]
                            if mp != EMPTY and self.is_white(mp) != self.is_white(p) and board[re][ce] == EMPTY:
                                captures.append((r, c, re, ce, (rm, cm)))
                    else:
                        step = 1
                        enemy = None
                        while True:
                            nr, nc = r + dr * step, c + dc * step
                            if not (0 <= nr < 8 and 0 <= nc < 8):
                                break
                            cp = board[nr][nc]
                            if cp == EMPTY:
                                if enemy:
                                    captures.append((r, c, nr, nc, enemy))
                            elif self.is_white(cp) == self.is_white(p):
                                break
                            else:
                                if enemy:
                                    break
                                enemy = (nr, nc)
                            step += 1

                if not must_continue:
                    if not self.is_king(p):
                        dirs = [(-1, -1), (-1, 1)] if color == 'white' else [(1, -1), (1, 1)]
                        for dr, dc in dirs:
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == EMPTY:
                                steps.append((r, c, nr, nc, None))
                    else:
                        for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                            step = 1
                            while True:
                                nr, nc = r + dr * step, c + dc * step
                                if not (0 <= nr < 8 and 0 <= nc < 8) or board[nr][nc] != EMPTY:
                                    break
                                steps.append((r, c, nr, nc, None))
                                step += 1
        return captures if captures else steps

    def get_valid_moves(self, color):
        return self.get_valid_moves_for_board(self.board, color, self.must_continue_from)

    def simulate_move(self, board, move, color):
        new_board = [row[:] for row in board]
        r1, c1, r2, c2, cap = move
        p = new_board[r1][c1]
        new_board[r1][c1] = EMPTY
        new_board[r2][c2] = p
        if cap:
            cap_r, cap_c = cap
            new_board[cap_r][cap_c] = EMPTY
        if p == W_MAN and r2 == 0:
            new_board[r2][c2] = W_KING
        elif p == B_MAN and r2 == 7:
            new_board[r2][c2] = B_KING

        if cap:
            nxt = self.get_valid_moves_for_board(new_board, color, (r2, c2))
            if nxt and nxt[0][4] is not None:
                return new_board, True
        return new_board, False

    def evaluate_board(self, board):
        score = 0
        for r in range(8):
            for c in range(8):
                p = board[r][c]
                if p == B_MAN:
                    score += 100 + r * 5 + (2 if 2 <= c <= 5 else 0)
                elif p == B_KING:
                    score += 300
                elif p == W_MAN:
                    score -= 100 + (7 - r) * 5 + (2 if 2 <= c <= 5 else 0)
                elif p == W_KING:
                    score -= 300
        return score

    def minimax(self, board, depth, alpha, beta, maximizing, must_continue=None, end_time=None):
        if end_time and time.time() > end_time:
            return self.evaluate_board(board), None

        color = 'black' if maximizing else 'white'
        moves = self.get_valid_moves_for_board(board, color, must_continue)

        if depth == 0 or not moves:
            if not moves:
                return (-10000 if maximizing else 10000), None
            return self.evaluate_board(board), None

        random.shuffle(moves)
        moves.sort(key=lambda m: 1 if m[4] is not None else 0, reverse=True)
        best_move = moves[0]

        if maximizing:
            max_eval = -999999
            for move in moves:
                new_board, cont = self.simulate_move(board, move, 'black')
                next_pos = (move[2], move[3])
                if cont:
                    ev, _ = self.minimax(new_board, depth, alpha, beta, True, next_pos, end_time)
                else:
                    ev, _ = self.minimax(new_board, depth - 1, alpha, beta, False, None, end_time)
                if ev > max_eval:
                    max_eval = ev
                    best_move = move
                alpha = max(alpha, ev)
                if beta <= alpha:
                    break
            return max_eval, best_move
        else:
            min_eval = 999999
            for move in moves:
                new_board, cont = self.simulate_move(board, move, 'white')
                next_pos = (move[2], move[3])
                if cont:
                    ev, _ = self.minimax(new_board, depth, alpha, beta, False, next_pos, end_time)
                else:
                    ev, _ = self.minimax(new_board, depth - 1, alpha, beta, True, None, end_time)
                if ev < min_eval:
                    min_eval = ev
                    best_move = move
                beta = min(beta, ev)
                if beta <= alpha:
                    break
            return min_eval, best_move

    def apply_move(self, move):
        r1, c1, r2, c2, cap = move
        p = self.board[r1][c1]
        self.board[r1][c1] = EMPTY
        self.board[r2][c2] = p

        if cap:
            cap_r, cap_c = cap
            self.board[cap_r][cap_c] = EMPTY
            if self.turn == 'white':
                self.captured_by_white += 1
            else:
                self.captured_by_black += 1

        if p == W_MAN and r2 == 0:
            self.board[r2][c2] = W_KING
        elif p == B_MAN and r2 == 7:
            self.board[r2][c2] = B_KING

        if cap:
            self.must_continue_from = (r2, c2)
            nxt = self.get_valid_moves(self.turn)
            if nxt and nxt[0][4] is not None:
                return True

        self.must_continue_from = None
        self.move_count += 1
        self.turn = 'black' if self.turn == 'white' else 'white'
        return False

    def bot_step(self):
        if self.turn != 'black' or self.game_over:
            return

        moves = self.get_valid_moves('black')
        if not moves:
            self.status = 'Победа! У бота не осталось ходов.'
            self.game_over = True
            return

        if len(moves) == 1:
            chosen = moves[0]
        elif self.difficulty == 'hard':
            deadline = time.time() + 0.4
            _, chosen = self.minimax(self.board, 3, -999999, 999999, True, self.must_continue_from, deadline)
            if not chosen:
                chosen = random.choice(moves)
        else:
            chosen = random.choice(moves)

        continue_turn = self.apply_move(chosen)
        if continue_turn:
            self.status = 'Бот продолжает рубить...'
        else:
            if not self.get_valid_moves('white'):
                self.status = 'Вы проиграли! Нет доступных ходов.'
                self.game_over = True
            else:
                self.status = 'Ваш ход (Белые)'

    def save_to_file(self, seconds):
        self.elapsed_seconds = seconds
        data = {
            'board': self.board,
            'turn': self.turn,
            'must_continue_from': list(self.must_continue_from) if self.must_continue_from else None,
            'status': self.status,
            'game_over': self.game_over,
            'move_count': self.move_count,
            'captured_by_white': self.captured_by_white,
            'captured_by_black': self.captured_by_black,
            'elapsed_seconds': self.elapsed_seconds,
            'difficulty': self.difficulty
        }
        with open(SAVE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_from_file(self):
        if not os.path.exists(SAVE_FILE):
            return False, 'Файл сохранения ещё не создан'
        try:
            with open(SAVE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.board = data['board']
            self.turn = data.get('turn', 'white')
            mcf = data.get('must_continue_from')
            self.must_continue_from = tuple(mcf) if mcf else None
            self.status = data.get('status', 'Ваш ход (Белые)')
            self.game_over = data.get('game_over', False)
            self.move_count = data.get('move_count', 0)
            self.captured_by_white = data.get('captured_by_white', 0)
            self.captured_by_black = data.get('captured_by_black', 0)
            self.elapsed_seconds = data.get('elapsed_seconds', 0)
            self.difficulty = data.get('difficulty', 'easy')
            return True, 'Игра загружена из savegame.json'
        except Exception as e:
            return False, f'Ошибка чтения файла: {e}'

game = CheckersGame()

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Шашки на Python</title>
<style>
  body { background: #1e1e2e; color: white; font-family: sans-serif; display: flex; flex-direction: column; align-items: center; margin-top: 15px; }
  .top-bar { display: flex; align-items: center; gap: 15px; margin-bottom: 5px; }
  select { padding: 6px 12px; font-size: 15px; border-radius: 6px; background: #2a2a3c; color: #fbbf24; border: 1px solid #555; font-weight: bold; cursor: pointer; }
  .stats-panel { display: flex; gap: 20px; background: #2a2a3c; padding: 10px 24px; border-radius: 10px; margin: 10px 0; font-size: 15px; border: 1px solid #444; }
  .stat-box { display: flex; flex-direction: column; align-items: center; }
  .stat-val { font-size: 19px; font-weight: bold; color: #fbbf24; margin-top: 3px; }
  #board { display: grid; grid-template-columns: repeat(8, 60px); border: 4px solid #5c3a21; margin: 8px 0 15px 0; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }
  .cell { width: 60px; height: 60px; display: flex; align-items: center; justify-content: center; font-size: 36px; cursor: pointer; user-select: none; }
  .dark { background: #769656; }
  .light { background: #eeeed2; }
  .selected { background: #baca44 !important; }
  .target { background: #f6f669 !important; }
  .controls { display: flex; gap: 10px; }
  button { padding: 10px 18px; font-size: 15px; background: #d97706; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
  button:hover { background: #b45309; }
  .btn-save { background: #059669; }
  .btn-save:hover { background: #047857; }
  .btn-load { background: #2563eb; }
  .btn-load:hover { background: #1d4ed8; }
  #notify { height: 20px; color: #34d399; font-size: 14px; margin-top: 8px; }
</style>
</head>
<body>
  <h2 style="margin: 5px 0;">Русские шашки против бота</h2>
  
  <div class="top-bar">
    <span>Уровень бота:</span>
    <select id="difficulty" onchange="changeDifficulty()">
      <option value="easy">🟢 Базовый (Случайные ходы)</option>
      <option value="hard">🔴 Продвинутый (Минимакс)</option>
    </select>
  </div>

  <div id="status" style="color: #fbbf24; font-size: 18px; height: 24px; font-weight: bold; margin-top: 5px;"></div>

  <div class="stats-panel">
    <div class="stat-box">
      <span>⏱ Время</span>
      <span class="stat-val" id="timer">00:00</span>
    </div>
    <div class="stat-box">
      <span>🔄 Ходов</span>
      <span class="stat-val" id="moves">0</span>
    </div>
    <div class="stat-box">
      <span>⚪ Вы сбили</span>
      <span class="stat-val" id="cap-white">0</span>
    </div>
    <div class="stat-box">
      <span>⚫ Бот сбил</span>
      <span class="stat-val" id="cap-black">0</span>
    </div>
  </div>

  <div id="board"></div>

  <div class="controls">
    <button onclick="resetGame()">🔄 Начать заново</button>
    <button class="btn-save" onclick="saveGame()">💾 Сохранить</button>
    <button class="btn-load" onclick="loadGame()">📂 Загрузить</button>
  </div>
  <div id="notify"></div>

<script>
let selected = null;
let state = null;
let seconds = 0;
let timerInterval = null;
const symbols = {0: '', 1: '⚪', 2: '⚫', 3: '👑', 4: '🖤'};

function showNotify(text, isError = false) {
  const el = document.getElementById('notify');
  el.style.color = isError ? '#f87171' : '#34d399';
  el.innerText = text;
  setTimeout(() => { el.innerText = ''; }, 3000);
}

function startTimer(initialSeconds = 0) {
  clearInterval(timerInterval);
  seconds = initialSeconds;
  updateTimerDisplay();
  timerInterval = setInterval(() => {
    if (state && !state.game_over) {
      seconds++;
      updateTimerDisplay();
    }
  }, 1000);
}

function updateTimerDisplay() {
  const mins = String(Math.floor(seconds / 60)).padStart(2, '0');
  const secs = String(seconds % 60).padStart(2, '0');
  document.getElementById('timer').innerText = `${mins}:${secs}`;
}

async function changeDifficulty() {
  const diff = document.getElementById('difficulty').value;
  await fetch('/difficulty', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({difficulty: diff})
  });
  showNotify(diff === 'hard' ? 'Включён продвинутый бот (Минимакс)' : 'Включён базовый бот');
}

async function fetchState() {
  const res = await fetch('/state');
  state = await res.json();
  render();
  startTimer(state.elapsed_seconds);
  checkBotTurn();
}

async function resetGame() {
  selected = null;
  const res = await fetch('/reset', {method: 'POST'});
  state = await res.json();
  render();
  startTimer(0);
  showNotify('Новая игра начата');
}

async function saveGame() {
  const res = await fetch('/save', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({seconds: seconds})
  });
  const data = await res.json();
  showNotify(data.message);
}

async function loadGame() {
  const res = await fetch('/load', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    state = data.state;
    selected = state.must_continue ? state.must_continue : null;
    render();
    startTimer(state.elapsed_seconds);
    checkBotTurn();
    showNotify('Игра загружена из savegame.json');
  } else {
    showNotify(data.message, true);
  }
}

function checkBotTurn() {
  if (state && state.turn === 'black' && !state.game_over) {
    setTimeout(async () => {
      const res = await fetch('/bot_move', {method: 'POST'});
      state = await res.json();
      render();
      if (state.turn === 'black' && !state.game_over) {
        checkBotTurn();
      }
    }, 800);
  }
}

async function cellClick(r, c) {
  if (!state || state.turn !== 'white' || state.game_over) return;
  const p = state.board[r][c];
  if ((p === 1 || p === 3) && !state.must_continue) {
    selected = [r, c];
    render();
    return;
  }
  if (selected) {
    const res = await fetch('/move', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({from: selected, to: [r, c]})
    });
    state = await res.json();
    selected = state.must_continue ? state.must_continue : null;
    render();
    checkBotTurn();
  }
}

function render() {
  document.getElementById('status').innerText = state.status;
  document.getElementById('moves').innerText = state.move_count;
  document.getElementById('cap-white').innerText = state.captured_by_white;
  document.getElementById('cap-black').innerText = state.captured_by_black;
  document.getElementById('difficulty').value = state.difficulty;

  const boardDiv = document.getElementById('board');
  boardDiv.innerHTML = '';
  const targets = selected ? state.moves.filter(m => m[0]===selected[0] && m[1]===selected[1]).map(m => m[2]+','+m[3]) : [];

  for (let r = 0; r < 8; r++) {
    for (let c = 0; c < 8; c++) {
      const div = document.createElement('div');
      div.className = 'cell ' + ((r + c) % 2 === 1 ? 'dark' : 'light');
      if (selected && selected[0] === r && selected[1] === c) div.classList.add('selected');
      if (targets.includes(r+','+c)) div.classList.add('target');
      div.innerText = symbols[state.board[r][c]];
      div.onclick = () => cellClick(r, c);
      boardDiv.appendChild(div);
    }
  }
}

fetchState();
</script>
</body>
</html>
"""

def get_payload():
    return {
        'board': game.board,
        'turn': game.turn,
        'status': game.status,
        'game_over': game.game_over,
        'must_continue': game.must_continue_from,
        'move_count': game.move_count,
        'captured_by_white': game.captured_by_white,
        'captured_by_black': game.captured_by_black,
        'elapsed_seconds': game.elapsed_seconds,
        'difficulty': game.difficulty,
        'moves': [[m[0], m[1], m[2], m[3]] for m in game.get_valid_moves('white')]
    }

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/state')
def state():
    return jsonify(get_payload())

@app.route('/difficulty', methods=['POST'])
def set_difficulty():
    data = request.json or {}
    if data.get('difficulty') in ('easy', 'hard'):
        game.difficulty = data['difficulty']
    return jsonify(get_payload())

@app.route('/reset', methods=['POST'])
def reset():
    game.reset()
    return jsonify(get_payload())

@app.route('/save', methods=['POST'])
def save():
    data = request.json or {}
    game.save_to_file(data.get('seconds', 0))
    return jsonify({'ok': True, 'message': f'Партия сохранена в {SAVE_FILE}'})

@app.route('/load', methods=['POST'])
def load():
    ok, msg = game.load_from_file()
    if ok:
        return jsonify({'ok': True, 'state': get_payload(), 'message': msg})
    return jsonify({'ok': False, 'message': msg})

@app.route('/move', methods=['POST'])
def move():
    data = request.json
    r1, c1 = data['from']
    r2, c2 = data['to']
    valid = [m for m in game.get_valid_moves('white') if m[0]==r1 and m[1]==c1 and m[2]==r2 and m[3]==c2]
    if valid:
        if game.apply_move(valid[0]):
            game.status = 'Рубите дальше!'
        else:
            if not game.get_valid_moves('black'):
                game.status = 'Победа! У бота не осталось ходов.'
                game.game_over = True
            else:
                game.status = 'Бот думает...'
    return jsonify(get_payload())

@app.route('/bot_move', methods=['POST'])
def bot_move():
    game.bot_step()
    return jsonify(get_payload())

if __name__ == '__main__':
    app.run(debug=False)