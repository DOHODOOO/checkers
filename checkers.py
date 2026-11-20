import os
import json
import time
import random
import glob
from flask import Flask, request, jsonify, render_template_string, url_for

app = Flask(__name__)

SAVE_FILE = 'savegame.json'
STATS_FILE = 'stats.json'
STATIC_DIR = 'static'
ALLOWED_EXT = {'jpg', 'jpeg', 'png'}

os.makedirs(STATIC_DIR, exist_ok=True)

EMPTY = 0
W_MAN, B_MAN = 1, 2
W_KING, B_KING = 3, 4

ACHIEVEMENTS_DEF = [
    {'id': 'win_1', 'title': 'Хорошее начало', 'desc': 'Одержать 1 победу', 'secret': False},
    {'id': 'win_10', 'title': 'Будущая звезда', 'desc': 'Одержать 10 побед', 'secret': False},
    {'id': 'win_100', 'title': 'Чемпион', 'desc': 'Одержать 100 побед', 'secret': False},
    {'id': 'games_5', 'title': 'Научились играть', 'desc': 'Сыграть 5 партий', 'secret': False},
    {'id': 'games_75', 'title': 'Стабильно играем', 'desc': 'Сыграть 75 партий', 'secret': False},
    {'id': 'games_200', 'title': 'Я люблю русские шашки', 'desc': 'Сыграть 200 партий', 'secret': False},
    {'id': 'time_fast', 'title': 'Я скорость', 'desc': 'Выиграть менее чем за 1 минуту', 'secret': False},
    {'id': 'time_slow', 'title': "I'm old", 'desc': 'Выиграть более чем за 5 минут', 'secret': False},
    {'id': 'moves_fast', 'title': 'Спидранер', 'desc': 'Выиграть менее чем за 25 ходов', 'secret': False},
    {'id': 'moves_slow', 'title': 'Привет деменция', 'desc': 'Выиграть более чем за 60 ходов', 'secret': False},
    {'id': 'god_mode', 'title': 'Интеллект: уровень бог', 'desc': 'Обыграть сложного бота без подсказок', 'secret': False},
    {'id': 'baby_lose', 'title': 'Малышарик', 'desc': 'Проиграть лёгкому боту', 'secret': False},
    {'id': 'multi_kill', 'title': 'О, повезло повезло', 'desc': 'Срубить больше 2 шашек подряд за один ход', 'secret': False},
    {'id': 'artist', 'title': 'Австрийский художник', 'desc': 'Поменять задний фон игры', 'secret': False},
    {'id': 'insanity', 'title': 'Я уже говорил, что такое безумие', 'desc': 'Сыграть 1000 партий', 'secret': True},
    {'id': 'dot_win', 'title': ' . ', 'desc': 'Выиграть 1000 партий', 'secret': True},
    {'id': 'grass', 'title': 'Что такое трава?', 'desc': 'Сыграть 5000 партий', 'secret': True},
]


def get_custom_bg_url():
    for ext in ALLOWED_EXT:
        path = os.path.join(STATIC_DIR, f'custom_bg.{ext}')
        if os.path.exists(path):
            return url_for('static', filename=f'custom_bg.{ext}') + f'?v={int(os.path.getmtime(path))}'
    return ''


def load_stats():
    default_stats = {
        'games': 0,
        'wins': 0,
        'current_streak': 0,
        'best_streak': 0,
        'best_moves': None,
        'best_time': None,
        'unlocked_achievements': []
    }
    if not os.path.exists(STATS_FILE):
        return default_stats
    try:
        with open(STATS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        default_stats.update(data)
        return default_stats
    except Exception:
        return default_stats


def save_stats(stats):
    with open(STATS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


def unlock_achievement(ach_id, stats=None):
    need_save = stats is None
    if stats is None:
        stats = load_stats()
    unlocked = stats.setdefault('unlocked_achievements', [])
    if ach_id not in unlocked:
        unlocked.append(ach_id)
        if need_save:
            save_stats(stats)
        for item in ACHIEVEMENTS_DEF:
            if item['id'] == ach_id:
                return item
    return None


def get_achievements_list():
    stats = load_stats()
    unlocked = set(stats.get('unlocked_achievements', []))
    result = []
    for item in ACHIEVEMENTS_DEF:
        is_unlocked = item['id'] in unlocked
        if item['secret'] and not is_unlocked:
            result.append({
                'id': item['id'],
                'title': '??? (Скрытое достижение)',
                'desc': 'Условие скрыто до разблокировки',
                'unlocked': False,
                'secret': True
            })
        else:
            result.append({
                'id': item['id'],
                'title': item['title'],
                'desc': item['desc'],
                'unlocked': is_unlocked,
                'secret': item['secret']
            })
    return result


def record_game_result(won, moves, seconds, used_hint, difficulty):
    if used_hint:
        return []
    stats = load_stats()
    newly_unlocked = []

    stats['games'] += 1
    if won:
        stats['wins'] += 1
        stats['current_streak'] += 1
        if stats['current_streak'] > stats['best_streak']:
            stats['best_streak'] = stats['current_streak']

        if stats['best_moves'] is None or moves < stats['best_moves'] or (
            moves == stats['best_moves'] and (stats['best_time'] is None or seconds < stats['best_time'])
        ):
            stats['best_moves'] = moves
            stats['best_time'] = seconds
    else:
        stats['current_streak'] = 0

    checks = [
        ('win_1', stats['wins'] >= 1),
        ('win_10', stats['wins'] >= 10),
        ('win_100', stats['wins'] >= 100),
        ('dot_win', stats['wins'] >= 1000),
        ('games_5', stats['games'] >= 5),
        ('games_75', stats['games'] >= 75),
        ('games_200', stats['games'] >= 200),
        ('insanity', stats['games'] >= 1000),
        ('grass', stats['games'] >= 5000),
        ('time_fast', won and seconds < 60),
        ('time_slow', won and seconds > 300),
        ('moves_fast', won and moves < 25),
        ('moves_slow', won and moves > 60),
        ('god_mode', won and difficulty == 'hard'),
        ('baby_lose', (not won) and difficulty == 'easy'),
    ]
    for ach_id, cond in checks:
        if cond:
            unlocked_item = unlock_achievement(ach_id, stats)
            if unlocked_item:
                newly_unlocked.append(unlocked_item)

    save_stats(stats)
    return newly_unlocked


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
        self.turn_capture_streak = 0
        self.elapsed_seconds = 0
        self.start_timestamp = time.time()
        self.used_hint = False
        self.stats_recorded = False
        self.pending_achievements = []
        self.history = []

    def pop_achievements(self):
        items = self.pending_achievements[:]
        self.pending_achievements = []
        return items

    def get_current_seconds(self):
        if self.game_over:
            return self.elapsed_seconds
        return int(self.elapsed_seconds + (time.time() - self.start_timestamp))

    def save_snapshot(self):
        snapshot = {
            'board': [row[:] for row in self.board],
            'turn': self.turn,
            'must_continue_from': self.must_continue_from,
            'status': self.status,
            'game_over': self.game_over,
            'move_count': self.move_count,
            'captured_by_white': self.captured_by_white,
            'captured_by_black': self.captured_by_black,
            'used_hint': self.used_hint
        }
        self.history.append(snapshot)

    def undo(self):
        if not self.history:
            return False
        snapshot = self.history.pop()
        self.board = [row[:] for row in snapshot['board']]
        self.turn = snapshot['turn']
        self.must_continue_from = snapshot['must_continue_from']
        self.status = snapshot['status']
        self.game_over = snapshot['game_over']
        self.move_count = snapshot['move_count']
        self.captured_by_white = snapshot['captured_by_white']
        self.captured_by_black = snapshot['captured_by_black']
        self.used_hint = snapshot.get('used_hint', self.used_hint)
        self.turn_capture_streak = 0
        return True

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
            if nxt and nxt is not None:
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
        moves.sort(key=lambda m: 1 if m is not None else 0, reverse=True)
        best_move = moves

        if maximizing:
            max_eval = -999999
            for move in moves:
                new_board, cont = self.simulate_move(board, move, 'black')
                next_pos = (move, move)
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
                next_pos = (move, move)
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

    def get_hint(self):
        if self.turn != 'white' or self.game_over:
            return None
        moves = self.get_valid_moves('white')
        if not moves:
            return None
        self.used_hint = True
        if len(moves) == 1:
            return moves
        deadline = time.time() + 0.5
        _, best_move = self.minimax(self.board, 4, -999999, 999999, False, self.must_continue_from, deadline)
        return best_move if best_move else moves

    def finish_game(self, won, status_text):
        if not self.game_over:
            self.elapsed_seconds = self.get_current_seconds()
            self.game_over = True
        self.status = status_text
        if not self.stats_recorded:
            self.stats_recorded = True
            unlocked = record_game_result(won, self.move_count, self.elapsed_seconds, self.used_hint, self.difficulty)
            self.pending_achievements.extend(unlocked)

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
                self.turn_capture_streak += 1
                if self.turn_capture_streak > 2:
                    ach = unlock_achievement('multi_kill')
                    if ach:
                        self.pending_achievements.append(ach)
            else:
                self.captured_by_black += 1

        if p == W_MAN and r2 == 0:
            self.board[r2][c2] = W_KING
        elif p == B_MAN and r2 == 7:
            self.board[r2][c2] = B_KING

        if cap:
            self.must_continue_from = (r2, c2)
            nxt = self.get_valid_moves(self.turn)
            if nxt and nxt is not None:
                return True

        self.must_continue_from = None
        if self.turn == 'white':
            self.move_count += 1
            self.turn_capture_streak = 0
        self.turn = 'black' if self.turn == 'white' else 'white'
        return False

    def bot_step(self):
        if self.turn != 'black' or self.game_over:
            return

        moves = self.get_valid_moves('black')
        if not moves:
            self.finish_game(True, 'Победа! У бота не осталось ходов.')
            return

        if len(moves) == 1:
            chosen = moves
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
                self.finish_game(False, 'Вы проиграли! Нет доступных ходов.')
            else:
                self.status = 'Ваш ход (Белые)'

    def save_to_file(self, seconds):
        self.elapsed_seconds = seconds
        self.start_timestamp = time.time()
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
            'difficulty': self.difficulty,
            'used_hint': self.used_hint,
            'stats_recorded': self.stats_recorded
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
            self.start_timestamp = time.time()
            self.difficulty = data.get('difficulty', 'easy')
            self.used_hint = data.get('used_hint', False)
            self.stats_recorded = data.get('stats_recorded', False)
            self.turn_capture_streak = 0
            self.history = []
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
  html, body { min-height: 100vh; margin: 0; }
  body {
    background-color: #1e1e2e;
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: white;
    font-family: sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding-top: 15px;
    box-sizing: border-box;
  }
  body.has-bg { box-shadow: inset 0 0 0 2000px rgba(15, 15, 25, 0.55); }
  h2 { margin: 5px 0; text-shadow: 0 2px 6px rgba(0, 0, 0, 0.8); }
  .top-bar { display: flex; align-items: center; gap: 15px; margin-bottom: 5px; text-shadow: 0 1px 4px rgba(0,0,0,0.8); }
  select { padding: 6px 12px; font-size: 15px; border-radius: 6px; background: rgba(42, 42, 60, 0.9); color: #fbbf24; border: 1px solid #555; font-weight: bold; cursor: pointer; }
  .stats-panel { display: flex; gap: 20px; background: rgba(42, 42, 60, 0.9); padding: 10px 24px; border-radius: 10px; margin: 10px 0; font-size: 15px; border: 1px solid #444; backdrop-filter: blur(4px); }
  .stat-box { display: flex; flex-direction: column; align-items: center; }
  .stat-val { font-size: 19px; font-weight: bold; color: #fbbf24; margin-top: 3px; }
  #status { font-size: 18px; font-weight: bold; margin: 6px 0; color: #e2e8f0; text-shadow: 0 2px 6px rgba(0, 0, 0, 0.9); }
  #hint-warn { font-size: 13px; color: #f87171; height: 18px; margin-bottom: 2px; text-shadow: 0 1px 4px rgba(0,0,0,0.9); }
  #board { display: grid; grid-template-columns: repeat(8, 60px); border: 4px solid #5c3a21; margin: 4px 0 15px 0; box-shadow: 0 10px 25px rgba(0,0,0,0.6); }
  .cell { width: 60px; height: 60px; display: flex; align-items: center; justify-content: center; font-size: 36px; cursor: pointer; user-select: none; box-sizing: border-box; }
  .dark { background: #769656; }
  .light { background: #eeeed2; }
  .selected { background: #baca44 !important; }
  .target { background: #f6f669 !important; box-shadow: inset 0 0 0 3px rgba(202, 138, 4, 0.5); }

  @keyframes pulse-hint {
    0% { box-shadow: inset 0 0 0 4px #f59e0b; }
    50% { box-shadow: inset 0 0 14px 4px #fbbf24; }
    100% { box-shadow: inset 0 0 0 4px #f59e0b; }
  }
  .hint-from { background: #fde68a !important; animation: pulse-hint 1.2s infinite; }
  .hint-to { background: #38bdf8 !important; box-shadow: inset 0 0 0 3px #0284c7; }

  .controls { display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; max-width: 780px; }
  button { padding: 10px 16px; font-size: 14px; background: #d97706; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; box-shadow: 0 2px 6px rgba(0,0,0,0.4); }
  button:hover:not(:disabled) { background: #b45309; }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  .btn-hint { background: #0284c7; }
  .btn-hint:hover:not(:disabled) { background: #0369a1; }
  .btn-undo { background: #6366f1; }
  .btn-undo:hover:not(:disabled) { background: #4f46e5; }
  .btn-save { background: #059669; }
  .btn-save:hover:not(:disabled) { background: #047857; }
  .btn-load { background: #2563eb; }
  .btn-load:hover:not(:disabled) { background: #1d4ed8; }
  .btn-stats { background: #db2777; }
  .btn-stats:hover:not(:disabled) { background: #be185d; }
  .btn-ach { background: #eab308; color: #1e1e2e; }
  .btn-ach:hover:not(:disabled) { background: #ca8a04; }
  .btn-bg { background: #9333ea; }
  .btn-bg:hover:not(:disabled) { background: #7e22ce; }
  .btn-bg-reset { background: #dc2626; }
  .btn-bg-reset:hover:not(:disabled) { background: #b91c1c; }
  #notify { height: 22px; color: #34d399; font-size: 14px; font-weight: bold; margin-top: 8px; text-shadow: 0 1px 4px rgba(0,0,0,0.9); }

  /* Модальные окна */
  .modal-overlay { display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.72); z-index: 100; align-items: center; justify-content: center; backdrop-filter: blur(3px); }
  .modal-overlay.open { display: flex; }
  .modal-box { background: #252538; border: 2px solid #4b5563; border-radius: 14px; padding: 22px 26px; width: 420px; max-width: 92vw; box-shadow: 0 15px 40px rgba(0,0,0,0.7); }
  .modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; border-bottom: 1px solid #3f3f5a; padding-bottom: 10px; }
  .modal-header h3 { margin: 0; color: #fbbf24; font-size: 20px; }
  .modal-close { background: transparent; box-shadow: none; font-size: 20px; padding: 2px 8px; color: #9ca3af; }
  .modal-close:hover { background: #374151; color: white; }
  .stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 16px; }
  .s-card { background: #1e1e2e; border: 1px solid #3f3f5a; border-radius: 8px; padding: 10px 12px; display: flex; flex-direction: column; }
  .s-card.wide { grid-column: span 2; }
  .s-label { font-size: 12px; color: #9ca3af; margin-bottom: 4px; }
  .s-num { font-size: 18px; font-weight: bold; color: #f3f4f6; }
  .s-sub { font-size: 12px; color: #fbbf24; margin-top: 2px; }
  .modal-note { font-size: 12px; color: #9ca3af; margin-bottom: 14px; line-height: 1.4; }
  .modal-footer { display: flex; justify-content: space-between; gap: 10px; }

  /* Список достижений */
  .ach-list { max-height: 360px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; padding-right: 4px; }
  .ach-item { display: flex; align-items: center; gap: 12px; background: #1e1e2e; border: 1px solid #3f3f5a; border-radius: 8px; padding: 10px 12px; }
  .ach-item.unlocked { border-color: #eab308; background: rgba(234, 179, 8, 0.12); }
  .ach-item.locked { opacity: 0.55; }
  .ach-icon { font-size: 24px; min-width: 30px; text-align: center; }
  .ach-info { display: flex; flex-direction: column; }
  .ach-title { font-weight: bold; font-size: 14px; color: #f3f4f6; }
  .ach-item.unlocked .ach-title { color: #fde047; }
  .ach-desc { font-size: 12px; color: #9ca3af; margin-top: 2px; }

  /* Всплывающее уведомление о достижении */
  #toast-container { position: fixed; top: 18px; right: 18px; z-index: 200; display: flex; flex-direction: column; gap: 10px; pointer-events: none; }
  .ach-toast { background: #1e1e2e; border: 2px solid #eab308; border-radius: 10px; padding: 12px 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.8); display: flex; align-items: center; gap: 12px; min-width: 260px; animation: slideIn 0.35s ease; }
  @keyframes slideIn { from { transform: translateX(120%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
</style>
</head>
<body>
  <div id="toast-container"></div>
  <h2>Русские шашки против бота</h2>

  <div class="top-bar">
    <span>Уровень бота:</span>
    <select id="difficulty" onchange="changeDifficulty()">
      <option value="easy">🟢 Базовый (Случайные ходы)</option>
      <option value="hard">🔴 Продвинутый (Минимакс)</option>
    </select>
  </div>

  <div class="stats-panel">
    <div class="stat-box">
      <span>⏱ Время</span>
      <span class="stat-val" id="timer">00:00</span>
    </div>
    <div class="stat-box">
      <span>🔄 Ваши ходы</span>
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

  <div id="status">Ваш ход (Белые)</div>
  <div id="hint-warn"></div>
  <div id="board"></div>

  <div class="controls">
    <button class="btn-hint" id="btn-hint" onclick="requestHint()">💡 Подсказка</button>
    <button class="btn-undo" id="btn-undo" onclick="undoMove()" disabled>↩️ Отменить</button>
    <button onclick="resetGame()">🔄 Заново</button>
    <button class="btn-save" onclick="saveGame()">💾 Сохранить</button>
    <button class="btn-load" onclick="loadGame()">📂 Загрузить</button>
    <button class="btn-stats" onclick="openStatsModal()">📊 Статистика</button>
    <button class="btn-ach" onclick="openAchModal()">🏆 Достижения</button>
    <button class="btn-bg" onclick="document.getElementById('bg-input').click()">🖼 Фон</button>
    <button class="btn-bg-reset" id="btn-bg-reset" onclick="resetBackground()" style="display: none;">✖ Сброс фона</button>
    <input type="file" id="bg-input" accept=".jpg,.jpeg,.png,image/jpeg,image/png" style="display: none;" onchange="uploadBackground(event)">
  </div>
  <div id="notify"></div>

  <div class="modal-overlay" id="stats-modal" onclick="if(event.target === this) closeStatsModal()">
    <div class="modal-box">
      <div class="modal-header">
        <h3>📊 Статистика игрока</h3>
        <button class="modal-close" onclick="closeStatsModal()">✖</button>
      </div>
      <div class="stats-grid">
        <div class="s-card">
          <span class="s-label">Побед / Игр</span>
          <span class="s-num" id="st-wins-games">0 / 0</span>
        </div>
        <div class="s-card">
          <span class="s-label">Винрейт</span>
          <span class="s-num" id="st-winrate">0%</span>
        </div>
        <div class="s-card">
          <span class="s-label">Текущий винстрик</span>
          <span class="s-num" id="st-streak">0</span>
        </div>
        <div class="s-card">
          <span class="s-label">Лучший винстрик</span>
          <span class="s-num" id="st-best-streak">0</span>
        </div>
        <div class="s-card wide">
          <span class="s-label">🏆 Лучшая победная партия (по ходам)</span>
          <span class="s-num" id="st-best-record">Нет побед</span>
          <span class="s-sub" id="st-best-record-sub"></span>
        </div>
      </div>
      <div class="modal-note">* Партии, в которых использовалась кнопка «Подсказка», в статистику не засчитываются.</div>
      <div class="modal-footer">
        <button class="btn-bg-reset" onclick="resetStats()">🗑 Сбросить всё</button>
        <button onclick="closeStatsModal()">Закрыть</button>
      </div>
    </div>
  </div>

  <div class="modal-overlay" id="ach-modal" onclick="if(event.target === this) closeAchModal()">
    <div class="modal-box">
      <div class="modal-header">
        <h3>🏆 Достижения (<span id="ach-counter">0/17</span>)</h3>
        <button class="modal-close" onclick="closeAchModal()">✖</button>
      </div>
      <div class="ach-list" id="ach-list"></div>
      <div class="modal-footer" style="justify-content: flex-end;">
        <button onclick="closeAchModal()">Закрыть</button>
      </div>
    </div>
  </div>

<script>
let selected = null;
let hintMove = null;
let state = null;
let seconds = 0;
let timerInterval = null;
let botTimeout = null;
const symbols = {0: '', 1: '⚪', 2: '⚫', 3: '👑', 4: '🖤'};

function formatTime(totalSecs) {
  const mins = String(Math.floor(totalSecs / 60)).padStart(2, '0');
  const secs = String(totalSecs % 60).padStart(2, '0');
  return `${mins}:${secs}`;
}

function showAchievementToasts(list) {
  if (!list || !list.length) return;
  const container = document.getElementById('toast-container');
  list.forEach(ach => {
    const toast = document.createElement('div');
    toast.className = 'ach-toast';
    toast.innerHTML = `
      <div style="font-size: 28px;">🏆</div>
      <div>
        <div style="font-size: 11px; color: #fbbf24; font-weight: bold; text-transform: uppercase;">Новое достижение!</div>
        <div style="font-size: 15px; font-weight: bold; color: #fff;">${ach.title}</div>
        <div style="font-size: 12px; color: #9ca3af;">${ach.desc}</div>
      </div>
    `;
    container.appendChild(toast);
    setTimeout(() => { toast.remove(); }, 4500);
  });
}

async function openStatsModal() {
  const res = await fetch('/stats');
  const st = await res.json();

  document.getElementById('st-wins-games').innerText = `${st.wins} / ${st.games}`;
  const wr = st.games > 0 ? Math.round((st.wins / st.games) * 100) : 0;
  document.getElementById('st-winrate').innerText = `${wr}%`;
  document.getElementById('st-streak').innerText = st.current_streak;
  document.getElementById('st-best-streak').innerText = st.best_streak;

  const recMain = document.getElementById('st-best-record');
  const recSub = document.getElementById('st-best-record-sub');
  if (st.best_moves !== null && st.best_time !== null) {
    recMain.innerText = `${st.best_moves} ход. за ${formatTime(st.best_time)}`;
    recSub.innerText = 'Рекорд из одной лучшей попытки';
  } else {
    recMain.innerText = 'Нет побед без подсказок';
    recSub.innerText = '';
  }

  document.getElementById('stats-modal').classList.add('open');
}

function closeStatsModal() {
  document.getElementById('stats-modal').classList.remove('open');
}

async function openAchModal() {
  const res = await fetch('/achievements');
  const list = await res.json();
  const unlockedCount = list.filter(a => a.unlocked).length;
  document.getElementById('ach-counter').innerText = `${unlockedCount}/${list.length}`;

  const container = document.getElementById('ach-list');
  container.innerHTML = '';
  list.forEach(ach => {
    const div = document.createElement('div');
    div.className = 'ach-item ' + (ach.unlocked ? 'unlocked' : 'locked');
    const icon = ach.unlocked ? '🏆' : (ach.secret ? '❓' : '🔒');
    div.innerHTML = `
      <div class="ach-icon">${icon}</div>
      <div class="ach-info">
        <div class="ach-title">${ach.title}</div>
        <div class="ach-desc">${ach.desc}</div>
      </div>
    `;
    container.appendChild(div);
  });

  document.getElementById('ach-modal').classList.add('open');
}

function closeAchModal() {
  document.getElementById('ach-modal').classList.remove('open');
}

async function resetStats() {
  const res = await fetch('/stats/reset', {method: 'POST'});
  if (res.ok) {
    openStatsModal();
    showNotify('Статистика и достижения сброшены');
  }
}

function applyBackground(url) {
  const resetBtn = document.getElementById('btn-bg-reset');
  if (url) {
    document.body.style.backgroundImage = `url('${url}')`;
    document.body.classList.add('has-bg');
    resetBtn.style.display = 'inline-block';
  } else {
    document.body.style.backgroundImage = 'none';
    document.body.classList.remove('has-bg');
    resetBtn.style.display = 'none';
  }
}

async function uploadBackground(event) {
  const file = event.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append('bg', file);

  const res = await fetch('/upload_bg', { method: 'POST', body: formData });
  const data = await res.json();
  event.target.value = '';

  if (data.ok) {
    applyBackground(data.bg_url);
    showNotify(data.message);
    if (data.new_achievements) showAchievementToasts(data.new_achievements);
  } else {
    showNotify(data.message, true);
  }
}

async function resetBackground() {
  const res = await fetch('/reset_bg', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    applyBackground('');
    showNotify('Стандартный фон восстановлен');
  }
}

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
  document.getElementById('timer').innerText = formatTime(seconds);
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
  applyBackground(state.bg_url);
  render();
  startTimer(state.elapsed_seconds);
  checkBotTurn();
}

async function requestHint() {
  if (!state || state.turn !== 'white' || state.game_over) return;
  const btn = document.getElementById('btn-hint');
  btn.disabled = true;
  btn.innerText = '⏳ Думаю...';

  try {
    const res = await fetch('/hint', {method: 'POST'});
    const data = await res.json();
    if (data.ok && data.hint) {
      hintMove = data.hint;
      selected = [hintMove[0], hintMove[1]];
      state.used_hint = true;
      render();
      showNotify('Ход подсвечен (игра не пойдёт в статистику)');
    } else {
      showNotify(data.message || 'Подсказка недоступна', true);
    }
  } finally {
    btn.innerText = '💡 Подсказка';
    btn.disabled = !(state && state.turn === 'white' && !state.game_over);
  }
}

async function undoMove() {
  clearTimeout(botTimeout);
  const res = await fetch('/undo', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    state = data.state;
    selected = null;
    hintMove = null;
    render();
    showNotify('Ход отменён');
  } else {
    showNotify(data.message, true);
  }
}

async function resetGame() {
  clearTimeout(botTimeout);
  selected = null;
  hintMove = null;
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
  clearTimeout(botTimeout);
  const res = await fetch('/load', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    state = data.state;
    selected = state.must_continue ? state.must_continue : null;
    hintMove = null;
    render();
    startTimer(state.elapsed_seconds);
    checkBotTurn();
    showNotify('Игра загружена из savegame.json');
  } else {
    showNotify(data.message, true);
  }
}

function checkBotTurn() {
  clearTimeout(botTimeout);
  if (state && state.turn === 'black' && !state.game_over) {
    botTimeout = setTimeout(async () => {
      const res = await fetch('/bot_move', {method: 'POST'});
      state = await res.json();
      if (state.new_achievements) showAchievementToasts(state.new_achievements);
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
    hintMove = null;
    render();
    return;
  }
  if (selected) {
    const res = await fetch('/move', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({from: selected, to: [r, c], seconds: seconds})
    });
    state = await res.json();
    if (state.new_achievements) showAchievementToasts(state.new_achievements);
    selected = state.must_continue ? state.must_continue : null;
    hintMove = null;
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
  document.getElementById('btn-undo').disabled = !state.can_undo;
  document.getElementById('btn-hint').disabled = !(state.turn === 'white' && !state.game_over);
  document.getElementById('hint-warn').innerText = state.used_hint ? '⚠️ Использована подсказка — партия не пойдёт в статистику' : '';

  const boardDiv = document.getElementById('board');
  boardDiv.innerHTML = '';
  const targets = selected ? state.moves.filter(m => m[0] === selected[0] && m[1] === selected[1]).map(m => m[2] + ',' + m[3]) : [];

  for (let r = 0; r < 8; r++) {
    for (let c = 0; c < 8; c++) {
      const div = document.createElement('div');
      div.className = 'cell ' + ((r + c) % 2 === 1 ? 'dark' : 'light');

      if (selected && selected[0] === r && selected[1] === c) div.classList.add('selected');
      if (targets.includes(r + ',' + c)) div.classList.add('target');
      if (hintMove) {
        if (hintMove[0] === r && hintMove[1] === c) div.classList.add('hint-from');
        else if (hintMove[2] === r && hintMove[3] === c) div.classList.add('hint-to');
      }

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
        'elapsed_seconds': game.get_current_seconds(),
        'difficulty': game.difficulty,
        'can_undo': len(game.history) > 0,
        'used_hint': game.used_hint,
        'bg_url': get_custom_bg_url(),
        'new_achievements': game.pop_achievements(),
        'moves': [[m[0], m[1], m[2], m[3]] for m in game.get_valid_moves('white')]
    }


@app.route('/')
def index():
    return render_template_string(HTML)


@app.route('/state')
def state():
    return jsonify(get_payload())


@app.route('/stats')
def stats():
    return jsonify(load_stats())


@app.route('/achievements')
def achievements():
    return jsonify(get_achievements_list())


@app.route('/stats/reset', methods=['POST'])
def stats_reset():
    if os.path.exists(STATS_FILE):
        os.remove(STATS_FILE)
    return jsonify(load_stats())


@app.route('/upload_bg', methods=['POST'])
def upload_bg():
    if 'bg' not in request.files:
        return jsonify({'ok': False, 'message': 'Файл не выбран'})
    file = request.files['bg']
    if not file.filename or '.' not in file.filename:
        return jsonify({'ok': False, 'message': 'Некорректное имя файла'})

        ext = file.filename.rsplit('.', 1)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify({'ok': False, 'message': 'Разрешены только JPG, JPEG и PNG'})

    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_bg.*')):
        os.remove(old_file)

    save_path = os.path.join(STATIC_DIR, f'custom_bg.{ext}')
    file.save(save_path)

    new_ach = []
    ach = unlock_achievement('artist')
    if ach:
        new_ach.append(ach)

    return jsonify({'ok': True, 'bg_url': get_custom_bg_url(), 'message': 'Фон успешно обновлён', 'new_achievements': new_ach})


@app.route('/reset_bg', methods=['POST'])
def reset_bg():
    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_bg.*')):
        os.remove(old_file)
    return jsonify({'ok': True})


@app.route('/difficulty', methods=['POST'])
def set_difficulty():
    data = request.json or {}
    if data.get('difficulty') in ('easy', 'hard'):
        game.difficulty = data['difficulty']
    return jsonify(get_payload())


@app.route('/hint', methods=['POST'])
def hint():
    best = game.get_hint()
    if best:
        return jsonify({'ok': True, 'hint': [best[0], best[1], best[2], best[3]]})
    return jsonify({'ok': False, 'message': 'Нет доступных ходов для подсказки'})


@app.route('/undo', methods=['POST'])
def undo():
    if game.undo():
        return jsonify({'ok': True, 'state': get_payload()})
    return jsonify({'ok': False, 'message': 'Нечего отменять'})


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
    if 'seconds' in data:
        game.elapsed_seconds = data['seconds']
        game.start_timestamp = time.time()
    valid = [m for m in game.get_valid_moves('white') if m[0] == r1 and m[1] == c1 and m[2] == r2 and m[3] == c2]
    if valid:
        if game.must_continue_from is None:
            game.save_snapshot()
        if game.apply_move(valid[0]):
            game.status = 'Рубите дальше!'
        else:
            if not game.get_valid_moves('black'):
                game.finish_game(True, 'Победа! У бота не осталось ходов.')
            else:
                game.status = 'Бот думает...'
    return jsonify(get_payload())


@app.route('/bot_move', methods=['POST'])
def bot_move():
    game.bot_step()
    return jsonify(get_payload())


if __name__ == '__main__':
    app.run(debug=False)


