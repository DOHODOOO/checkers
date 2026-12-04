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
ALLOWED_MUSIC_EXT = {'mp3', 'wav', 'ogg', 'm4a'}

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
    {'id': 'moves_fast', 'title': 'Спидранер', 'desc': 'Выиграть менее чем за 20 ходов', 'secret': False},
    {'id': 'moves_slow', 'title': 'Привет деменция', 'desc': 'Выиграть более чем за 60 ходов', 'secret': False},
    {'id': 'god_mode', 'title': 'Интеллект: уровень бог', 'desc': 'Обыграть сложного бота без подсказок', 'secret': False},
    {'id': 'baby_lose', 'title': 'Малышарик', 'desc': 'Проиграть лёгкому боту', 'secret': False},
    {'id': 'multi_kill', 'title': 'О, повезло повезло', 'desc': 'Срубить больше 2 шашек подряд за один ход', 'secret': False},
    {'id': 'artist', 'title': 'Я у мамы художник', 'desc': 'Поменять задний фон игры', 'secret': False},
    {'id': 'dad_artist', 'title': 'Я у папы художник', 'desc': 'Поменять фон самой доски', 'secret': False},
    {'id': 'musician', 'title': 'Я у мамы музыкант', 'desc': 'Установить свою фоновую музыку', 'secret': False},
    {'id': 'congrats', 'title': 'Поздравляю!', 'desc': 'Нажать на кнопку хлопушки', 'secret': False},
    {'id': 'boo', 'title': 'Бу!', 'desc': 'Нажать на кнопку-смайлик', 'secret': False},
    {'id': 'black_win', 'title': 'Что! почему я чёрный?', 'desc': 'Одержать победу, играя за чёрных', 'secret': False},
    {'id': 'blitz_win', 'title': 'Спидран по шашкам, поехали', 'desc': 'Победить в режиме Блиц', 'secret': False},
    {'id': 'hotseat_play', 'title': 'Сидим с братом за столом', 'desc': 'Завершить игру в режиме на двоих', 'secret': False},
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

def get_custom_board_bg_url():
    for ext in ALLOWED_EXT:
        path = os.path.join(STATIC_DIR, f'custom_board_bg.{ext}')
        if os.path.exists(path):
            return url_for('static', filename=f'custom_board_bg.{ext}') + f'?v={int(os.path.getmtime(path))}'
    return ''

def get_custom_music_url():
    for ext in ALLOWED_MUSIC_EXT:
        path = os.path.join(STATIC_DIR, f'custom_music.{ext}')
        if os.path.exists(path):
            return url_for('static', filename=f'custom_music.{ext}') + f'?v={int(os.path.getmtime(path))}'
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

def record_game_result(won, moves, seconds, used_hint, difficulty, player_color='white', mode='bot'):
    if used_hint or mode == 'hotseat':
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
        ('moves_fast', won and moves < 20),
        ('moves_slow', won and moves > 60),
        ('god_mode', won and difficulty == 'hard'),
        ('baby_lose', (not won) and difficulty == 'easy'),
        ('black_win', won and player_color == 'black'),
        ('blitz_win', won and mode == 'blitz'),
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
        self.mode = 'bot'
        self.player_color = 'white'
        self.blitz_limit = 180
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
        self.last_move = None
        self.last_sound = None
        self.game_over = False
        self.timer_started = False
        self.move_count = 0
        self.captured_by_white = 0
        self.captured_by_black = 0
        self.turn_capture_streak = 0
        self.elapsed_seconds = 0
        self.start_timestamp = None
        self.used_hint = False
        self.stats_recorded = False
        self.pending_achievements = []
        self.history = []
        self.update_turn_status()

    def update_turn_status(self):
        if self.game_over:
            return
        if self.mode == 'hotseat':
            label = 'Белые' if self.turn == 'white' else 'Чёрные'
            self.status = f'Ход игрока ({label})'
        else:
            if self.turn == self.player_color:
                label = 'Белые' if self.player_color == 'white' else 'Чёрные'
                self.status = f'Ваш ход ({label})'
            else:
                self.status = 'Бот думает...'

    def pop_achievements(self):
        items = self.pending_achievements[:]
        self.pending_achievements = []
        return items

    def pop_sound(self):
        s = self.last_sound
        self.last_sound = None
        return s

    def get_current_seconds(self):
        if not self.timer_started or self.game_over or self.start_timestamp is None:
            return self.elapsed_seconds
        return int(self.elapsed_seconds + (time.time() - self.start_timestamp))

    def save_snapshot(self):
        snapshot = {
            'board': [row[:] for row in self.board],
            'turn': self.turn,
            'must_continue_from': self.must_continue_from,
            'last_move': self.last_move,
            'status': self.status,
            'game_over': self.game_over,
            'timer_started': self.timer_started,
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
        self.last_move = snapshot.get('last_move')
        self.status = snapshot['status']
        self.game_over = snapshot['game_over']
        self.timer_started = snapshot.get('timer_started', self.timer_started)
        if not self.timer_started:
            self.elapsed_seconds = 0
            self.start_timestamp = None
        self.move_count = snapshot['move_count']
        self.captured_by_white = snapshot['captured_by_white']
        self.captured_by_black = snapshot['captured_by_black']
        self.used_hint = snapshot.get('used_hint', self.used_hint)
        self.turn_capture_streak = 0
        self.last_sound = 'move'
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
            if nxt:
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

    def get_hint(self):
        if self.game_over:
            return None
        if self.mode != 'hotseat' and self.turn != self.player_color:
            return None
        moves = self.get_valid_moves(self.turn)
        if not moves:
            return None
        self.used_hint = True
        if len(moves) == 1:
            return moves[0]
        maximizing = (self.turn == 'black')
        deadline = time.time() + 0.5
        _, best_move = self.minimax(self.board, 4, -999999, 999999, maximizing, self.must_continue_from, deadline)
        return best_move if best_move else moves[0]

    def finish_game(self, won, status_text):
        if not self.game_over:
            self.elapsed_seconds = self.get_current_seconds()
            self.game_over = True
        self.status = status_text
        self.last_sound = 'win' if won else 'lose'
        if not self.stats_recorded:
            self.stats_recorded = True
            if self.mode == 'hotseat':
                ach = unlock_achievement('hotseat_play')
                if ach:
                    self.pending_achievements.append(ach)
            else:
                unlocked = record_game_result(
                    won, self.move_count, self.elapsed_seconds,
                    self.used_hint, self.difficulty, self.player_color, self.mode
                )
                self.pending_achievements.extend(unlocked)

    def apply_move(self, move):
        r1, c1, r2, c2, cap = move
        p = self.board[r1][c1]
        self.board[r1][c1] = EMPTY
        self.board[r2][c2] = p
        self.last_move = [r1, c1, r2, c2]
        sound = 'move'

        if cap:
            cap_r, cap_c = cap
            self.board[cap_r][cap_c] = EMPTY
            sound = 'capture'
            if self.turn == 'white':
                self.captured_by_white += 1
            else:
                self.captured_by_black += 1

            if self.mode != 'hotseat' and self.turn == self.player_color:
                self.turn_capture_streak += 1
                if self.turn_capture_streak > 2:
                    ach = unlock_achievement('multi_kill')
                    if ach:
                        self.pending_achievements.append(ach)

        if p == W_MAN and r2 == 0:
            self.board[r2][c2] = W_KING
            sound = 'king'
        elif p == B_MAN and r2 == 7:
            self.board[r2][c2] = B_KING
            sound = 'king'

        self.last_sound = sound

        if cap:
            self.must_continue_from = (r2, c2)
            nxt = self.get_valid_moves(self.turn)
            if nxt:
                return True

        self.must_continue_from = None
        if self.mode == 'hotseat':
            if self.turn == 'white':
                self.move_count += 1
        elif self.turn == self.player_color:
            self.move_count += 1
            self.turn_capture_streak = 0

        self.turn = 'black' if self.turn == 'white' else 'white'
        return False
    def bot_step(self):
        bot_color = 'black' if self.player_color == 'white' else 'white'
        if self.mode == 'hotseat' or self.turn != bot_color or self.game_over:
            return

        moves = self.get_valid_moves(bot_color)
        if not moves:
            self.finish_game(True, 'Победа! У бота не осталось ходов.')
            return

        if len(moves) == 1:
            chosen = moves[0]
        elif self.difficulty == 'hard':
            maximizing = (bot_color == 'black')
            deadline = time.time() + 0.4
            _, chosen = self.minimax(self.board, 3, -999999, 999999, maximizing, self.must_continue_from, deadline)
            if not chosen:
                chosen = random.choice(moves)
        else:
            chosen = random.choice(moves)

        continue_turn = self.apply_move(chosen)
        if continue_turn:
            self.status = 'Бот продолжает рубить...'
        else:
            if not self.get_valid_moves(self.player_color):
                self.finish_game(False, 'Вы проиграли! Нет доступных ходов.')
            else:
                self.update_turn_status()

    def save_to_file(self, seconds):
        if self.timer_started:
            self.elapsed_seconds = seconds
            self.start_timestamp = time.time()
        else:
            self.elapsed_seconds = 0
            self.start_timestamp = None
        data = {
            'board': self.board,
            'turn': self.turn,
            'must_continue_from': list(self.must_continue_from) if self.must_continue_from else None,
            'last_move': self.last_move,
            'status': self.status,
            'game_over': self.game_over,
            'timer_started': self.timer_started,
            'move_count': self.move_count,
            'captured_by_white': self.captured_by_white,
            'captured_by_black': self.captured_by_black,
            'elapsed_seconds': self.elapsed_seconds,
            'difficulty': self.difficulty,
            'mode': self.mode,
            'player_color': self.player_color,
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
            self.last_move = data.get('last_move')
            self.status = data.get('status', 'Ваш ход')
            self.game_over = data.get('game_over', False)
            self.move_count = data.get('move_count', 0)
            self.captured_by_white = data.get('captured_by_white', 0)
            self.captured_by_black = data.get('captured_by_black', 0)
            self.elapsed_seconds = data.get('elapsed_seconds', 0)
            self.timer_started = data.get('timer_started', self.elapsed_seconds > 0 or self.move_count > 0)
            self.start_timestamp = time.time() if self.timer_started else None
            self.difficulty = data.get('difficulty', 'easy')
            self.mode = data.get('mode', 'bot')
            self.player_color = data.get('player_color', 'white')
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
<title>Русские шашки</title>
<style>
  :root {
    --dark-cell: #769656;
    --light-cell: #eeeed2;
    --board-border: #5c3a21;
  }
  body.theme-wood {
    --dark-cell: #b58863;
    --light-cell: #f0d9b5;
    --board-border: #4a2e16;
  }
  body.theme-neon {
    --dark-cell: #1e293b;
    --light-cell: #334155;
    --board-border: #06b6d4;
  }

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
    padding-top: 12px;
    box-sizing: border-box;
    overflow-x: hidden;
  }
  body.has-bg { box-shadow: inset 0 0 0 2000px rgba(15, 15, 25, 0.55); }
  h2 { margin: 5px 0 10px 0; text-shadow: 0 2px 6px rgba(0, 0, 0, 0.8); z-index: 2; }

  .top-bar {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 12px;
    margin-bottom: 6px;
    text-shadow: 0 1px 4px rgba(0,0,0,0.8);
    max-width: 820px;
    z-index: 2;
  }
  .setting-group { display: flex; align-items: center; gap: 6px; font-size: 14px; }
  select {
    padding: 6px 10px;
    font-size: 14px;
    border-radius: 6px;
    background: rgba(42, 42, 60, 0.92);
    color: #fbbf24;
    border: 1px solid #555;
    font-weight: bold;
    cursor: pointer;
  }
  select:disabled { opacity: 0.45; cursor: not-allowed; }

  .stats-panel { display: flex; gap: 20px; background: rgba(42, 42, 60, 0.9); padding: 10px 24px; border-radius: 10px; margin: 8px 0; font-size: 15px; border: 1px solid #444; backdrop-filter: blur(4px); z-index: 2; }
  .stat-box { display: flex; flex-direction: column; align-items: center; }
  .stat-val { font-size: 19px; font-weight: bold; color: #fbbf24; margin-top: 3px; }
  .stat-val.danger { color: #f87171; animation: blink 1s infinite; }
  @keyframes blink { 50% { opacity: 0.5; } }

  #status { font-size: 18px; font-weight: bold; margin: 6px 0; color: #e2e8f0; text-shadow: 0 2px 6px rgba(0, 0, 0, 0.9); z-index: 2; }
  #hint-warn { font-size: 13px; color: #f87171; height: 18px; margin-bottom: 2px; text-shadow: 0 1px 4px rgba(0,0,0,0.9); z-index: 2; }

  .board-wrapper {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 4px 0 15px 0;
    z-index: 2;
  }
  .ny-side {
    display: none;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    height: 460px;
    padding: 0 18px;
    font-size: 46px;
    user-select: none;
    filter: drop-shadow(0 4px 8px rgba(0,0,0,0.65));
  }
  body.ny-mode .ny-side { display: flex; }
  .ny-bounce { animation: nySway 2.6s ease-in-out infinite; }
  .ny-bounce-alt { animation: nySway 2.6s ease-in-out infinite reverse; }
  @keyframes nySway {
    0%, 100% { transform: rotate(-6deg) translateY(0px); }
    50% { transform: rotate(6deg) translateY(-5px); }
  }

  #board {
    display: grid;
    grid-template-columns: repeat(8, 60px);
    border: 4px solid var(--board-border);
    box-shadow: 0 10px 25px rgba(0,0,0,0.6);
    transition: border-color 0.3s, box-shadow 0.3s;
  }
  body.ny-mode #board {
    border-color: #dc2626;
    box-shadow: 0 0 25px rgba(239, 68, 68, 0.55), 0 0 45px rgba(255, 255, 255, 0.25);
  }

  .cell { width: 60px; height: 60px; display: flex; align-items: center; justify-content: center; font-size: 36px; cursor: pointer; user-select: none; box-sizing: border-box; position: relative; }
  .dark { background: var(--dark-cell); }
  .light { background: var(--light-cell); }
  #board.has-board-bg .dark { background: rgba(118, 150, 86, 0.45); }
  #board.has-board-bg .light { background: rgba(238, 238, 210, 0.35); }
  .last-move { box-shadow: inset 0 0 0 3px rgba(56, 189, 248, 0.85); background-color: rgba(56, 189, 248, 0.25) !important; }
  .selected { background: #baca44 !important; }
  .target { background: #f6f669 !important; box-shadow: inset 0 0 0 3px rgba(202, 138, 4, 0.5); }

  body.ny-mode .cell.has-piece::after {
    content: '🎅';
    position: absolute;
    top: -6px;
    right: 2px;
    font-size: 20px;
    pointer-events: none;
    filter: drop-shadow(0 2px 3px rgba(0,0,0,0.6));
  }

  #snow-container {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 50;
    overflow: hidden;
    display: none;
  }
  body.ny-mode #snow-container { display: block; }
  .snowflake {
    position: absolute;
    top: -30px;
    color: #ffffff;
    user-select: none;
    text-shadow: 0 0 6px rgba(255,255,255,0.8);
    animation: snowfall linear infinite;
  }
  @keyframes snowfall {
    0% { transform: translateY(-30px) rotate(0deg); }
    100% { transform: translateY(105vh) rotate(360deg); }
  }
  @keyframes pulse-hint {
    0% { box-shadow: inset 0 0 0 4px #f59e0b; }
    50% { box-shadow: inset 0 0 14px 4px #fbbf24; }
    100% { box-shadow: inset 0 0 0 4px #f59e0b; }
  }
  .hint-from { background: #fde68a !important; animation: pulse-hint 1.2s infinite; }
  .hint-to { background: #38bdf8 !important; box-shadow: inset 0 0 0 3px #0284c7; }
  .controls { display: flex; gap: 9px; flex-wrap: wrap; justify-content: center; max-width: 960px; z-index: 2; }
  button { padding: 9px 14px; font-size: 14px; background: #d97706; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; box-shadow: 0 2px 6px rgba(0,0,0,0.4); }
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
  .btn-music { background: #0d9488; }
  .btn-music:hover:not(:disabled) { background: #0f766e; }
  .btn-sound { background: #475569; }
  .btn-sound:hover:not(:disabled) { background: #334155; }
  .btn-ny { background: #15803d; }
  .btn-ny:hover:not(:disabled) { background: #166534; }
  .btn-ny.active { background: #dc2626; box-shadow: 0 0 12px rgba(239, 68, 68, 0.8); }
  .btn-popper { background: #ec4899; }
  .btn-popper:hover:not(:disabled) { background: #db2777; }
  .btn-exit { background: #334155; font-size: 16px; padding: 8px 12px; }
  .btn-exit:hover:not(:disabled) { background: #dc2626; }
  .btn-bg-reset { background: #dc2626; }
  .btn-bg-reset:hover:not(:disabled) { background: #b91c1c; }
  .btn-gh {
    display: inline-flex;
    align-items: center;
    padding: 9px 14px;
    font-size: 14px;
    background: #24292f;
    color: white;
    border: 1px solid #444c56;
    border-radius: 6px;
    text-decoration: none;
    font-weight: bold;
    box-shadow: 0 2px 6px rgba(0,0,0,0.4);
  }
  .btn-gh:hover { background: #32383f; }
  #notify { height: 22px; color: #34d399; font-size: 14px; font-weight: bold; margin-top: 8px; text-shadow: 0 1px 4px rgba(0,0,0,0.9); z-index: 2; }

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

  .ach-list { max-height: 360px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; padding-right: 4px; }
  .ach-item { display: flex; align-items: center; gap: 12px; background: #1e1e2e; border: 1px solid #3f3f5a; border-radius: 8px; padding: 10px 12px; }
  .ach-item.unlocked { border-color: #eab308; background: rgba(234, 179, 8, 0.12); }
  .ach-item.locked { opacity: 0.55; }
  .ach-icon { font-size: 24px; min-width: 30px; text-align: center; }
  .ach-info { display: flex; flex-direction: column; }
  .ach-title { font-weight: bold; font-size: 14px; color: #f3f4f6; }
  .ach-item.unlocked .ach-title { color: #fde047; }
  .ach-desc { font-size: 12px; color: #9ca3af; margin-top: 2px; }

  #toast-container { position: fixed; top: 18px; right: 18px; z-index: 200; display: flex; flex-direction: column; gap: 10px; pointer-events: none; }
  .ach-toast { background: #1e1e2e; border: 2px solid #eab308; border-radius: 10px; padding: 12px 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.8); display: flex; align-items: center; gap: 12px; min-width: 260px; animation: slideIn 0.35s ease; }
  @keyframes slideIn { from { transform: translateX(120%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }

  #fireworks-canvas {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 105;
  }
  #popper-canvas {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 250;
  }
  .ny-modal-box {
    position: relative;
    z-index: 110;
    background: linear-gradient(145deg, #7f1d1d 0%, #1e1e2e 55%, #14532d 100%);
    border: 3px solid #fbbf24;
    border-radius: 18px;
    padding: 28px 30px;
    width: 410px;
    max-width: 92vw;
    text-align: center;
    box-shadow: 0 0 35px rgba(251, 191, 36, 0.45), 0 15px 40px rgba(0,0,0,0.85);
    animation: popIn 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  }
  @keyframes popIn {
    0% { transform: scale(0.7); opacity: 0; }
    100% { transform: scale(1); opacity: 1; }
  }
  .ny-modal-icons { font-size: 46px; margin-bottom: 10px; letter-spacing: 6px; }
  .ny-modal-title { font-size: 26px; font-weight: bold; color: #fde047; margin: 0 0 10px 0; text-shadow: 0 2px 8px rgba(0,0,0,0.8); }
  .ny-modal-result { font-size: 16px; font-weight: bold; color: #ffffff; background: rgba(0, 0, 0, 0.35); padding: 8px 14px; border-radius: 8px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.15); }
  .ny-modal-text { font-size: 15px; color: #e2e8f0; line-height: 1.5; margin-bottom: 20px; }
</style>
</head>
<body>
  <audio id="bg-audio" loop></audio>
  <canvas id="popper-canvas"></canvas>
  <div id="snow-container"></div>
  <div id="toast-container"></div>
  <h2>Русские шашки</h2>
  <div class="top-bar">
    <div class="setting-group">
      <span>Режим:</span>
      <select id="mode" onchange="changeSettings()">
        <option value="bot">🤖 Против бота</option>
        <option value="blitz">⚡ Блиц (3 мин)</option>
        <option value="hotseat">👥 На двоих</option>
      </select>
    </div>

    <div class="setting-group">
      <span>Бот:</span>
      <select id="difficulty" onchange="changeSettings()">
        <option value="easy">🟢 Базовый</option>
        <option value="hard">🔴 Минимакс</option>
      </select>
    </div>

    <div class="setting-group">
      <span>Сторона:</span>
      <select id="player-color" onchange="changeSettings()">
        <option value="white">⚪ Белые</option>
        <option value="black">⚫ Чёрные</option>
      </select>
    </div>

    <div class="setting-group">
      <span>Доска:</span>
      <select id="board-theme" onchange="changeBoardTheme()">
        <option value="classic">🌿 Классика</option>
        <option value="wood">🪵 Дерево</option>
        <option value="neon">🌌 Неон</option>
      </select>
    </div>
  </div>

  <div class="stats-panel">
    <div class="stat-box">
      <span id="timer-label">⏱ Время</span>
      <span class="stat-val" id="timer">00:00</span>
    </div>
    <div class="stat-box">
      <span>🔄 Ходов</span>
      <span class="stat-val" id="moves">0</span>
    </div>
    <div class="stat-box">
      <span>⚪ Сбили белые</span>
      <span class="stat-val" id="cap-white">0</span>
    </div>
    <div class="stat-box">
      <span>⚫ Сбили чёрные</span>
      <span class="stat-val" id="cap-black">0</span>
    </div>
  </div>

  <div id="status">Ваш ход (Белые)</div>
  <div id="hint-warn"></div>

  <div class="board-wrapper">
    <div class="ny-side">
      <span class="ny-bounce">☃️</span>
      <span class="ny-bounce-alt">🎄</span>
      <span class="ny-bounce">🎁</span>
    </div>
    <div id="board"></div>
    <div class="ny-side">
      <span class="ny-bounce-alt">🎅</span>
      <span class="ny-bounce">🎄</span>
      <span class="ny-bounce-alt">⛄</span>
    </div>
  </div>

  <div class="controls">
    <button class="btn-hint" id="btn-hint" onclick="requestHint()">💡 Подсказка</button>
    <button class="btn-undo" id="btn-undo" onclick="undoMove()" disabled>↩️ Отменить</button>
    <button onclick="resetGame()">🔄 Заново</button>
    <button class="btn-save" onclick="saveGame()">💾 Сохранить</button>
    <button class="btn-load" onclick="loadGame()">📂 Загрузить</button>
    <button class="btn-stats" onclick="openStatsModal()">📊 Статистика</button>
    <button class="btn-ach" onclick="openAchModal()">🏆 Достижения</button>
    <button class="btn-sound" id="btn-sound" onclick="toggleSound()">🔊 Звук: ВКЛ</button>
    <button class="btn-ny" id="btn-ny" onclick="toggleNewYear()">🎄 Новый год</button>
    <button class="btn-popper" onclick="triggerPartyPopper()">🎉 Хлопушка</button>
    <button class="btn-bg" onclick="document.getElementById('bg-input').click()">🖼 Фон</button>
    <button class="btn-bg-reset" id="btn-bg-reset" onclick="resetBackground()" style="display: none;">✖ Сброс фона</button>
    <button class="btn-bg" onclick="document.getElementById('board-bg-input').click()">🎨 Фон доски</button>
    <button class="btn-bg-reset" id="btn-board-bg-reset" onclick="resetBoardBackground()" style="display: none;">✖ Сброс доски</button>
    <button class="btn-music" onclick="document.getElementById('music-input').click()">🎵 Своя музыка</button>
    <button class="btn-music" id="btn-music-toggle" onclick="toggleBgMusic()" style="display: none;">🎵 Музыка: ВКЛ</button>
    <button class="btn-bg-reset" id="btn-music-reset" onclick="resetMusic()" style="display: none;">✖ Сброс музыки</button>
    <button class="btn-bg-reset" onclick="resetDecor()" title="Сбросить фоны, музыку и новогоднюю тему">🧹 Сбросить всё</button>
    <a class="btn-gh" href="https://github.com" target="_blank" rel="noopener noreferrer">🐙 GitHub</a>
    <a class="btn-gh" href="https://creitivika.ru" target="_blank" rel="noopener noreferrer">🚀 Креайтивика</a>
    <button class="btn-exit" onclick="exitBrowser()" title="Закрыть игру">🙂</button>
    <input type="file" id="bg-input" accept=".jpg,.jpeg,.png,image/jpeg,image/png" style="display: none;" onchange="uploadBackground(event)">
    <input type="file" id="board-bg-input" accept=".jpg,.jpeg,.png,image/jpeg,image/png" style="display: none;" onchange="uploadBoardBackground(event)">
    <input type="file" id="music-input" accept=".mp3,.wav,.ogg,.m4a,audio/*" style="display: none;" onchange="uploadMusic(event)">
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
      <div class="modal-note">* Партии с подсказками и игры на двоих в общую статистику не засчитываются.</div>
      <div class="modal-footer">
        <button class="btn-bg-reset" onclick="resetStats()">🗑 Сбросить всё</button>
        <button onclick="closeStatsModal()">Закрыть</button>
      </div>
    </div>
  </div>

  <div class="modal-overlay" id="ach-modal" onclick="if(event.target === this) closeAchModal()">
    <div class="modal-box">
      <div class="modal-header">
        <h3>🏆 Достижения (<span id="ach-counter">0/24</span>)</h3>
        <button class="modal-close" onclick="closeAchModal()">✖</button>
      </div>
      <div class="ach-list" id="ach-list"></div>
      <div class="modal-footer" style="justify-content: flex-end;">
        <button onclick="closeAchModal()">Закрыть</button>
      </div>
    </div>
  </div>

  <div class="modal-overlay" id="ny-greet-modal" onclick="if(event.target === this) closeNyGreetModal()">
    <canvas id="fireworks-canvas"></canvas>
    <div class="ny-modal-box">
      <div class="ny-modal-icons">🎄🎅🎁</div>
      <h3 class="ny-modal-title">С Новым годом! ✨</h3>
      <div class="ny-modal-result" id="ny-greet-result">Партия окончена!</div>
      <div class="ny-modal-text" id="ny-greet-text">
        Пусть в новом году каждый ваш ход ведёт только к победам! ❄️🥂
      </div>
      <div style="display: flex; gap: 10px; justify-content: center;">
        <button class="btn-ny active" onclick="closeNyGreetModal(); resetGame();">🔄 Новая игра</button>
        <button onclick="closeNyGreetModal()">Отлично!</button>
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
let soundEnabled = localStorage.getItem('checkers_sound') !== 'false';
let nyEnabled = localStorage.getItem('checkers_ny') === 'true';
let musicEnabled = localStorage.getItem('checkers_music_on') !== 'false';
let audioCtx = null;
const symbols = {0: '', 1: '⚪', 2: '⚫', 3: '👑', 4: '🖤'};

/* --- Хлопушка по центру экрана + достижение "Поздравляю!" --- */
let popperPieces = [];
let popperAnimId = null;

async function triggerPartyPopper() {
  playSound('king');
  fetch('/trigger_popper', { method: 'POST' })
    .then(r => r.json())
    .then(data => {
      if (data.new_achievements) showAchievementToasts(data.new_achievements);
    })
    .catch(() => {});

  const canvas = document.getElementById('popper-canvas');
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;

  const cx = canvas.width / 2;
  const cy = canvas.height / 2;
  const colors = ['#f43f5e', '#fbbf24', '#34d399', '#38bdf8', '#a855f7', '#fb923c', '#ffffff'];

  for (let i = 0; i < 120; i++) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 4 + Math.random() * 13;
    popperPieces.push({
      x: cx,
      y: cy,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 3,
      w: 6 + Math.random() * 7,
      h: 4 + Math.random() * 6,
      rot: Math.random() * 360,
      vRot: (Math.random() - 0.5) * 14,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1
    });
  }

  if (!popperAnimId) {
    const step = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (let i = popperPieces.length - 1; i >= 0; i--) {
        const p = popperPieces[i];
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.28;
        p.vx *= 0.98;
        p.rot += p.vRot;
        p.alpha -= 0.012;
        if (p.alpha <= 0) {
          popperPieces.splice(i, 1);
        } else {
          ctx.save();
          ctx.globalAlpha = p.alpha;
          ctx.translate(p.x, p.y);
          ctx.rotate((p.rot * Math.PI) / 180);
          ctx.fillStyle = p.color;
          ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
          ctx.restore();
        }
      }
      if (popperPieces.length > 0) {
        popperAnimId = requestAnimationFrame(step);
      } else {
        popperAnimId = null;
      }
    };
    popperAnimId = requestAnimationFrame(step);
  }
}

/* --- Смайлик: достижение "Бу!" и закрытие --- */
async function exitBrowser() {
  try {
    const res = await fetch('/trigger_boo', { method: 'POST' });
    const data = await res.json();
    if (data.new_achievements && data.new_achievements.length > 0) {
      showAchievementToasts(data.new_achievements);
      await new Promise(r => setTimeout(r, 1400));
    }
  } catch (e) {}

  try {
    await fetch('/shutdown', { method: 'POST' });
  } catch (e) {}

  window.open('', '_self');
  window.close();
  setTimeout(() => {
    document.body.innerHTML = '<div style="margin:auto;text-align:center;font-family:sans-serif;"><h1>👻 Бу! Игра завершена</h1><p>Браузер заблокировал автоматическое закрытие вкладки — теперь её можно закрыть вручную.</p></div>';
  }, 200);
}

const nyWishes = [
  'Пусть в новом году каждый ваш ход ведёт только к победам, а в жизни всегда хватает места чудесам! ❄️🥂',
  'Желаем блестящих комбинаций, верных друзей за игровой доской и исполнения самых заветных желаний в Новом году! 🎄✨',
  'Пусть новый год принесёт море радости, крепкого здоровья и лёгких проходов в дамки! 🎅🎁',
  'С праздником! Пусть любые преграды сбиваются так же легко, как шашки на пути к победе! ⛄🎉'
];

let fwAnimId = null;
let fwParticles = [];
let fwTimer = null;

function launchFireworkBurst(w, h) {
  const colors = ['#fbbf24', '#ef4444', '#22c55e', '#38bdf8', '#f472b6', '#ffffff', '#a855f7'];
  const x = w * (0.15 + Math.random() * 0.7);
  const y = h * (0.12 + Math.random() * 0.48);
  const color = colors[Math.floor(Math.random() * colors.length)];
  const count = 48;
  for (let i = 0; i < count; i++) {
    const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.15;
    const speed = 1.8 + Math.random() * 4.5;
    fwParticles.push({
      x: x,
      y: y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      alpha: 1,
      decay: 0.013 + Math.random() * 0.012,
      color: color,
      size: 2.2 + Math.random() * 2.2
    });
  }
}

function startFireworks() {
  stopFireworks();
  const canvas = document.getElementById('fireworks-canvas');
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;

  launchFireworkBurst(canvas.width, canvas.height);
  setTimeout(() => launchFireworkBurst(canvas.width, canvas.height), 320);

  fwTimer = setInterval(() => {
    launchFireworkBurst(canvas.width, canvas.height);
  }, 850);

  function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let i = fwParticles.length - 1; i >= 0; i--) {
      const p = fwParticles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.055;
      p.vx *= 0.985;
      p.alpha -= p.decay;
      if (p.alpha <= 0) {
        fwParticles.splice(i, 1);
      } else {
        ctx.save();
        ctx.globalAlpha = p.alpha;
        ctx.fillStyle = p.color;
        ctx.shadowBlur = 8;
        ctx.shadowColor = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
    fwAnimId = requestAnimationFrame(animate);
  }
  animate();
}

function stopFireworks() {
  if (fwTimer) {
    clearInterval(fwTimer);
    fwTimer = null;
  }
  if (fwAnimId) {
    cancelAnimationFrame(fwAnimId);
    fwAnimId = null;
  }
  fwParticles = [];
  const canvas = document.getElementById('fireworks-canvas');
  if (canvas) {
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }
}

function showNyGreeting(statusText) {
  if (!nyEnabled) return;
  document.getElementById('ny-greet-result').innerText = statusText;
  const randomWish = nyWishes[Math.floor(Math.random() * nyWishes.length)];
  document.getElementById('ny-greet-text').innerText = randomWish;
  document.getElementById('ny-greet-modal').classList.add('open');
  startFireworks();
}

function closeNyGreetModal() {
  document.getElementById('ny-greet-modal').classList.remove('open');
  stopFireworks();
}

function applyMusic(url, autoPlay = false) {
  const audio = document.getElementById('bg-audio');
  const toggleBtn = document.getElementById('btn-music-toggle');
  const resetBtn = document.getElementById('btn-music-reset');

  if (url) {
    if (audio.src !== new URL(url, window.location.origin).href) {
      audio.src = url;
    }
    audio.volume = 0.35;
    if (toggleBtn) toggleBtn.style.display = 'inline-block';
    if (resetBtn) resetBtn.style.display = 'inline-block';
    updateMusicBtn();
    if (musicEnabled || autoPlay) {
      musicEnabled = true;
      localStorage.setItem('checkers_music_on', 'true');
      updateMusicBtn();
      audio.play().catch(() => {});
    }
  } else {
    audio.pause();
    audio.removeAttribute('src');
    if (toggleBtn) toggleBtn.style.display = 'none';
    if (resetBtn) resetBtn.style.display = 'none';
  }
}

function updateMusicBtn() {
  const btn = document.getElementById('btn-music-toggle');
  if (btn) btn.innerText = musicEnabled ? '🎵 Музыка: ВКЛ' : '🔇 Музыка: ВЫКЛ';
}

function toggleBgMusic() {
  const audio = document.getElementById('bg-audio');
  if (!audio.src) return;
  musicEnabled = !musicEnabled;
  localStorage.setItem('checkers_music_on', musicEnabled);
  updateMusicBtn();
  if (musicEnabled) {
    audio.play().catch(() => {});
  } else {
    audio.pause();
  }
}

async function uploadMusic(event) {
  const file = event.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append('music', file);

  const res = await fetch('/upload_music', { method: 'POST', body: formData });
  const data = await res.json();
  event.target.value = '';

  if (data.ok) {
    applyMusic(data.music_url, true);
    showNotify(data.message);
    if (data.new_achievements) showAchievementToasts(data.new_achievements);
  } else {
    showNotify(data.message, true);
  }
}

async function resetMusic() {
  const res = await fetch('/reset_music', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    applyMusic('');
    showNotify('Фоновая музыка удалена');
  }
}

document.addEventListener('click', () => {
  const audio = document.getElementById('bg-audio');
  if (audio && audio.src && musicEnabled && audio.paused) {
    audio.play().catch(() => {});
  }
}, { once: true });
function initSnowflakes() {
  const container = document.getElementById('snow-container');
  if (container.children.length > 0) return;
  const flakes = ['❄', '❅', '❆', '•'];
  for (let i = 0; i < 45; i++) {
    const span = document.createElement('span');
    span.className = 'snowflake';
    span.innerText = flakes[i % flakes.length];
    span.style.left = Math.random() * 100 + 'vw';
    span.style.fontSize = (10 + Math.random() * 16) + 'px';
    span.style.opacity = (0.45 + Math.random() * 0.55).toFixed(2);
    span.style.animationDuration = (5 + Math.random() * 8) + 's';
    span.style.animationDelay = (-Math.random() * 10) + 's';
    container.appendChild(span);
  }
}

function applyNewYearMode() {
  const btn = document.getElementById('btn-ny');
  if (nyEnabled) {
    initSnowflakes();
    document.body.classList.add('ny-mode');
    btn.classList.add('active');
    btn.innerText = '🎄 Новый год: ВКЛ';
  } else {
    document.body.classList.remove('ny-mode');
    btn.classList.remove('active');
    btn.innerText = '🎄 Новый год';
  }
}
applyNewYearMode();

function toggleNewYear() {
  nyEnabled = !nyEnabled;
  localStorage.setItem('checkers_ny', nyEnabled);
  applyNewYearMode();
  if (nyEnabled) {
    playSound('king');
    showNotify('❄️ Новогодний вайб включён!');
  } else {
    showNotify('Новогодний режим выключен');
  }
}

function updateSoundBtn() {
  const btn = document.getElementById('btn-sound');
  btn.innerText = soundEnabled ? '🔊 Звук: ВКЛ' : '🔇 Звук: ВЫКЛ';
}
updateSoundBtn();

function toggleSound() {
  soundEnabled = !soundEnabled;
  localStorage.setItem('checkers_sound', soundEnabled);
  updateSoundBtn();
  if (soundEnabled) playSound('move');
}

function playSound(type) {
  if (!soundEnabled || !type) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const now = audioCtx.currentTime;

    const tone = (freq, dur, delay = 0, wave = 'sine', vol = 0.14) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = wave;
      osc.frequency.setValueAtTime(freq, now + delay);
      gain.gain.setValueAtTime(vol, now + delay);
      gain.gain.exponentialRampToValueAtTime(0.001, now + delay + dur);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now + delay);
      osc.stop(now + delay + dur);
    };

    if (type === 'move') {
      tone(240, 0.08, 0, 'triangle', 0.18);
    } else if (type === 'capture') {
      tone(380, 0.09, 0, 'square', 0.1);
      tone(190, 0.12, 0.06, 'sawtooth', 0.12);
    } else if (type === 'king') {
      tone(523.25, 0.12, 0);
      tone(659.25, 0.12, 0.09);
      tone(783.99, 0.22, 0.18);
    } else if (type === 'win') {
      tone(523.25, 0.14, 0);
      tone(659.25, 0.14, 0.12);
      tone(783.99, 0.14, 0.24);
      tone(1046.5, 0.35, 0.36);
    } else if (type === 'lose') {
      tone(320, 0.18, 0, 'sawtooth', 0.1);
      tone(240, 0.28, 0.16, 'sawtooth', 0.1);
    }
  } catch (e) {}
}

function changeBoardTheme() {
  const theme = document.getElementById('board-theme').value;
  localStorage.setItem('checkers_theme', theme);
  document.body.classList.remove('theme-wood', 'theme-neon');
  if (theme === 'wood') document.body.classList.add('theme-wood');
  if (theme === 'neon') document.body.classList.add('theme-neon');
}
const savedTheme = localStorage.getItem('checkers_theme') || 'classic';
document.getElementById('board-theme').value = savedTheme;
changeBoardTheme();

function formatTime(totalSecs) {
  const safe = Math.max(0, totalSecs);
  const mins = String(Math.floor(safe / 60)).padStart(2, '0');
  const secs = String(safe % 60).padStart(2, '0');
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
    if (resetBtn) resetBtn.style.display = 'inline-block';
  } else {
    document.body.style.backgroundImage = 'none';
    document.body.classList.remove('has-bg');
    if (resetBtn) resetBtn.style.display = 'none';
  }
}

function applyBoardBackground(url) {
  const board = document.getElementById('board');
  const resetBtn = document.getElementById('btn-board-bg-reset');
  if (url) {
    board.style.backgroundImage = `url('${url}')`;
    board.style.backgroundSize = 'cover';
    board.style.backgroundPosition = 'center';
    board.classList.add('has-board-bg');
    if (resetBtn) resetBtn.style.display = 'inline-block';
  } else {
    board.style.backgroundImage = 'none';
    board.classList.remove('has-board-bg');
    if (resetBtn) resetBtn.style.display = 'none';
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

async function uploadBoardBackground(event) {
  const file = event.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append('board_bg', file);

  const res = await fetch('/upload_board_bg', { method: 'POST', body: formData });
  const data = await res.json();
  event.target.value = '';

  if (data.ok) {
    applyBoardBackground(data.board_bg_url);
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

async function resetBoardBackground() {
  const res = await fetch('/reset_board_bg', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    applyBoardBackground('');
    showNotify('Фон доски сброшен');
  }
}

async function resetDecor() {
  try {
    await fetch('/reset_decor', { method: 'POST' });
  } catch (e) {}
  applyBackground('');
  applyBoardBackground('');
  applyMusic('');
  nyEnabled = false;
  localStorage.setItem('checkers_ny', 'false');
  applyNewYearMode();
  showNotify('Фоны, музыка и новогодняя тема сброшены');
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
    if (state && state.timer_started && !state.game_over) {
      seconds++;
      updateTimerDisplay();
      if (state.mode === 'blitz' && seconds >= state.blitz_limit) {
        clearInterval(timerInterval);
        fetch('/timeout', {method: 'POST'})
          .then(r => r.json())
          .then(data => {
            const wasOver = state && state.game_over;
            state = data;
            if (state.sound) playSound(state.sound);
            if (state.new_achievements) showAchievementToasts(state.new_achievements);
            render();
            if (!wasOver && state.game_over) showNyGreeting(state.status);
          });
      }
    }
  }, 1000);
}

function updateTimerDisplay() {
  const timerEl = document.getElementById('timer');
  const labelEl = document.getElementById('timer-label');
  if (state && state.mode === 'blitz') {
    labelEl.innerText = '⚡ Осталось';
    const left = Math.max(0, state.blitz_limit - seconds);
    timerEl.innerText = formatTime(left);
    timerEl.classList.toggle('danger', left <= 20 && !state.game_over);
  } else {
    labelEl.innerText = '⏱ Время';
    timerEl.innerText = formatTime(seconds);
    timerEl.classList.remove('danger');
  }
}

async function changeSettings() {
  clearTimeout(botTimeout);
  selected = null;
  hintMove = null;
  const mode = document.getElementById('mode').value;
  const diff = document.getElementById('difficulty').value;
  const color = document.getElementById('player-color').value;

  const res = await fetch('/settings', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({mode: mode, difficulty: diff, player_color: color})
  });
  state = await res.json();
  render();
  startTimer(state.elapsed_seconds);
  checkBotTurn();
  showNotify('Настройки применены — новая партия');
}

async function fetchState() {
  const res = await fetch('/state');
  state = await res.json();
  applyBackground(state.bg_url);
  applyBoardBackground(state.board_bg_url);
  applyMusic(state.music_url, false);
  render();
  startTimer(state.elapsed_seconds);
  checkBotTurn();
}

function isHumanTurn() {
  if (!state || state.game_over) return false;
  if (state.mode === 'hotseat') return true;
  return state.turn === state.player_color;
}

async function requestHint() {
  if (!isHumanTurn()) return;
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
    btn.disabled = !isHumanTurn();
  }
}

async function undoMove() {
  clearTimeout(botTimeout);
  const res = await fetch('/undo', {method: 'POST'});
  const data = await res.json();
  if (data.ok) {
    state = data.state;
    if (state.sound) playSound(state.sound);
    if (!state.timer_started) {
      seconds = 0;
      updateTimerDisplay();
    }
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
  checkBotTurn();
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
  if (!state || state.mode === 'hotseat' || state.game_over) return;
  if (state.turn !== state.player_color) {
    botTimeout = setTimeout(async () => {
      const wasOver = state && state.game_over;
      const res = await fetch('/bot_move', {method: 'POST'});
      state = await res.json();
      if (state.sound) playSound(state.sound);
      if (state.new_achievements) showAchievementToasts(state.new_achievements);
      render();
      if (!wasOver && state.game_over) showNyGreeting(state.status);
      if (state.turn !== state.player_color && !state.game_over) {
        checkBotTurn();
      }
    }, 650);
  }
}

async function cellClick(r, c) {
  if (!isHumanTurn()) return;
  const p = state.board[r][c];
  const isWhitePiece = (p === 1 || p === 3);
  const isBlackPiece = (p === 2 || p === 4);
  const isOwnPiece = (state.turn === 'white' && isWhitePiece) || (state.turn === 'black' && isBlackPiece);

  if (isOwnPiece && !state.must_continue) {
    selected = [r, c];
    hintMove = null;
    render();
    return;
  }
  if (selected) {
    const wasOver = state && state.game_over;
    const res = await fetch('/move', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({from: selected, to: [r, c], seconds: seconds})
    });
    state = await res.json();
    if (state.sound) playSound(state.sound);
    if (state.new_achievements) showAchievementToasts(state.new_achievements);
    selected = state.must_continue ? state.must_continue : null;
    hintMove = null;
    render();
    if (!wasOver && state.game_over) showNyGreeting(state.status);
    checkBotTurn();
  }
}

function render() {
  document.getElementById('status').innerText = state.status;
  document.getElementById('moves').innerText = state.move_count;
  document.getElementById('cap-white').innerText = state.captured_by_white;
  document.getElementById('cap-black').innerText = state.captured_by_black;

  document.getElementById('mode').value = state.mode;
  document.getElementById('difficulty').value = state.difficulty;
  document.getElementById('player-color').value = state.player_color;

  document.getElementById('difficulty').disabled = (state.mode === 'hotseat');
  document.getElementById('player-color').disabled = (state.mode === 'hotseat');

  document.getElementById('btn-undo').disabled = !state.can_undo;
  document.getElementById('btn-hint').disabled = !isHumanTurn();
  document.getElementById('hint-warn').innerText = state.used_hint ? '⚠️ Использована подсказка — партия не пойдёт в статистику' : '';
  updateTimerDisplay();

  const boardDiv = document.getElementById('board');
  boardDiv.innerHTML = '';
  const targets = selected ? state.moves.filter(m => m[0] === selected[0] && m[1] === selected[1]).map(m => m[2] + ',' + m[3]) : [];

  const flip = (state.mode !== 'hotseat' && state.player_color === 'black');

  for (let i = 0; i < 8; i++) {
    for (let j = 0; j < 8; j++) {
      const r = flip ? 7 - i : i;
      const c = flip ? 7 - j : j;

      const div = document.createElement('div');
      div.className = 'cell ' + ((r + c) % 2 === 1 ? 'dark' : 'light');

      if (state.last_move) {
        if ((state.last_move[0] === r && state.last_move[1] === c) ||
            (state.last_move[2] === r && state.last_move[3] === c)) {
          div.classList.add('last-move');
        }
      }
      if (selected && selected[0] === r && selected[1] === c) div.classList.add('selected');
      if (targets.includes(r + ',' + c)) div.classList.add('target');
      if (hintMove) {
        if (hintMove[0] === r && hintMove[1] === c) div.classList.add('hint-from');
        else if (hintMove[2] === r && hintMove[3] === c) div.classList.add('hint-to');
      }

      const piece = state.board[r][c];
      if (piece !== 0) div.classList.add('has-piece');
      div.innerText = symbols[piece];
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
def get_custom_board_bg_url():
    for ext in ALLOWED_EXT:
        path = os.path.join(STATIC_DIR, f'custom_board_bg.{ext}')
        if os.path.exists(path):
            return url_for('static', filename=f'custom_board_bg.{ext}') + f'?v={int(os.path.getmtime(path))}'
    return ''

def get_payload():
    active_color = game.turn if game.mode == 'hotseat' else game.player_color
    return {
        'board': game.board,
        'turn': game.turn,
        'status': game.status,
        'game_over': game.game_over,
        'timer_started': game.timer_started,
        'must_continue': game.must_continue_from,
        'last_move': game.last_move,
        'move_count': game.move_count,
        'captured_by_white': game.captured_by_white,
        'captured_by_black': game.captured_by_black,
        'elapsed_seconds': game.get_current_seconds(),
        'blitz_limit': game.blitz_limit,
        'difficulty': game.difficulty,
        'mode': game.mode,
        'player_color': game.player_color,
        'can_undo': len(game.history) > 0,
        'used_hint': game.used_hint,
        'bg_url': get_custom_bg_url(),
        'board_bg_url': get_custom_board_bg_url(),
        'music_url': get_custom_music_url(),
        'sound': game.pop_sound(),
        'new_achievements': game.pop_achievements(),
        'moves': [[m[0], m[1], m[2], m[3]] for m in game.get_valid_moves(active_color)]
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

@app.route('/upload_board_bg', methods=['POST'])
def upload_board_bg():
    if 'board_bg' not in request.files:
        return jsonify({'ok': False, 'message': 'Файл не выбран'})
    file = request.files['board_bg']
    if not file.filename or '.' not in file.filename:
        return jsonify({'ok': False, 'message': 'Некорректное имя файла'})

    ext = file.filename.rsplit('.', 1)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify({'ok': False, 'message': 'Разрешены только JPG, JPEG и PNG'})

    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_board_bg.*')):
        os.remove(old_file)

    save_path = os.path.join(STATIC_DIR, f'custom_board_bg.{ext}')
    file.save(save_path)

    new_ach = []
    ach = unlock_achievement('dad_artist')
    if ach:
        new_ach.append(ach)

    return jsonify({'ok': True, 'board_bg_url': get_custom_board_bg_url(), 'message': 'Фон доски обновлён', 'new_achievements': new_ach})

@app.route('/reset_board_bg', methods=['POST'])
def reset_board_bg():
    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_board_bg.*')):
        os.remove(old_file)
    return jsonify({'ok': True})

@app.route('/upload_music', methods=['POST'])
def upload_music():
    if 'music' not in request.files:
        return jsonify({'ok': False, 'message': 'Аудиофайл не выбран'})
    file = request.files['music']
    if not file.filename or '.' not in file.filename:
        return jsonify({'ok': False, 'message': 'Некорректное имя файла'})

    ext = file.filename.rsplit('.', 1)[1].lower()
    if ext not in ALLOWED_MUSIC_EXT:
        return jsonify({'ok': False, 'message': 'Разрешены только MP3, WAV, OGG и M4A'})

    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_music.*')):
        os.remove(old_file)

    save_path = os.path.join(STATIC_DIR, f'custom_music.{ext}')
    file.save(save_path)

    new_ach = []
    ach = unlock_achievement('musician')
    if ach:
        new_ach.append(ach)

    return jsonify({
        'ok': True,
        'music_url': get_custom_music_url(),
        'message': 'Фоновая музыка установлена',
        'new_achievements': new_ach
    })

@app.route('/reset_music', methods=['POST'])
def reset_music():
    for old_file in glob.glob(os.path.join(STATIC_DIR, 'custom_music.*')):
        os.remove(old_file)
    return jsonify({'ok': True})

@app.route('/reset_decor', methods=['POST'])
def reset_decor():
    for pattern in ('custom_bg.*', 'custom_board_bg.*', 'custom_music.*'):
        for old_file in glob.glob(os.path.join(STATIC_DIR, pattern)):
            os.remove(old_file)
    return jsonify({'ok': True})

@app.route('/trigger_popper', methods=['POST'])
def trigger_popper():
    new_ach = []
    ach = unlock_achievement('congrats')
    if ach:
        new_ach.append(ach)
    return jsonify({'ok': True, 'new_achievements': new_ach})

@app.route('/trigger_boo', methods=['POST'])
def trigger_boo():
    new_ach = []
    ach = unlock_achievement('boo')
    if ach:
        new_ach.append(ach)
    return jsonify({'ok': True, 'new_achievements': new_ach})

@app.route('/settings', methods=['POST'])
def update_settings():
    data = request.json or {}
    if data.get('mode') in ('bot', 'blitz', 'hotseat'):
        game.mode = data['mode']
    if data.get('difficulty') in ('easy', 'hard'):
        game.difficulty = data['difficulty']
    if data.get('player_color') in ('white', 'black'):
        game.player_color = data['player_color']
    game.reset()
    return jsonify(get_payload())

@app.route('/timeout', methods=['POST'])
def timeout():
    if game.mode == 'blitz' and not game.game_over:
        game.elapsed_seconds = game.blitz_limit
        game.finish_game(False, 'Время вышло! Вы проиграли по времени.')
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

    if game.mode != 'hotseat' and game.turn != game.player_color:
        return jsonify(get_payload())

    valid = [m for m in game.get_valid_moves(game.turn) if m[0] == r1 and m[1] == c1 and m[2] == r2 and m[3] == c2]
    if valid:
        if not game.timer_started:
            game.timer_started = True
            game.elapsed_seconds = 0
            game.start_timestamp = time.time()
        elif 'seconds' in data:
            game.elapsed_seconds = data['seconds']
            game.start_timestamp = time.time()

        if game.must_continue_from is None:
            game.save_snapshot()
        mover = game.turn
        if game.apply_move(valid[0]):
            game.status = 'Рубите дальше!'
        else:
            opponent = 'black' if mover == 'white' else 'white'
            if not game.get_valid_moves(opponent):
                if game.mode == 'hotseat':
                    winner = 'Белые' if mover == 'white' else 'Чёрные'
                    game.finish_game(True, f'Победа! Выиграли {winner}.')
                else:
                    game.finish_game(True, 'Победа! У бота не осталось ходов.')
            else:
                game.update_turn_status()
    return jsonify(get_payload())

@app.route('/bot_move', methods=['POST'])
def bot_move():
    game.bot_step()
    return jsonify(get_payload())

@app.route('/shutdown', methods=['POST'])
def shutdown():
    os._exit(0)

if __name__ == '__main__':
    app.run(debug=False)
