import json, os, random, math, time
from collections import defaultdict

# 設定
BOARD_SIZE = 8
WIN_LEN = 5
MEMORY_FILE = r"C:\Users\qwety\OneDrive\Desktop\作業用フォルダー\自由研究\gomoku_project\counter_memory.json"
TOTAL_GAMES = 10000000         # 総試合数
SAVE_EVERY  = 10          # 何試合ごとに保存するか
REPORT_EVERY = 1              # 進捗表示
SEARCH_DEPTH = 3              # ミニマックスの深さ

EMPTY, P1, P2 = 0, 1, 2       

def create_board():
    return [[EMPTY]*BOARD_SIZE for _ in range(BOARD_SIZE)]

def on_board(r,c):
    return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE

def check_win(board, who):
    # 横・縦・斜めの5連
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if all(on_board(r, c+i) and board[r][c+i]==who for i in range(WIN_LEN)): return True
            if all(on_board(r+i, c) and board[r+i][c]==who for i in range(WIN_LEN)): return True
            if all(on_board(r+i, c+i) and board[r+i][c+i]==who for i in range(WIN_LEN)): return True
            if all(on_board(r+i, c-i) and board[r+i][c-i]==who for i in range(WIN_LEN)): return True
    return False

def has_empty(board):
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if board[r][c] == EMPTY:
                return True
    return False

def board_copy(board):
    return [row[:] for row in board]

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
            return {}
    except Exception:
        return {}

def save_memory(memory):
    os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)


def memory_key(opponent_history, i):
    if len(opponent_history) < i: return None
    return str(opponent_history[-i:])

def add_experience(memory, opponent_history, ai_moves, result):  # result: "win"/"lose"/"draw"
    delta = 1 if result=="win" else (-1 if result=="lose" else 0)
    if delta == 0 and not ai_moves: 
        return
    for i in (1,2,3):
        k = memory_key(opponent_history, i)
        if not k: 
            continue
        bucket = memory.setdefault(k, {})
        for mv in ai_moves:
            mv_key = f"{mv[0]},{mv[1]}"
            bucket[mv_key] = bucket.get(mv_key, 0) + delta

def get_counter_scores(memory, opponent_history):
    scores = defaultdict(int)
    for i in (1,2,3):
        k = memory_key(opponent_history, i)
        if not k or k not in memory: 
            continue
        for mv_key, sc in memory[k].items():
            try:
                r,c = map(int, mv_key.split(","))
                scores[(r,c)] += sc
            except:
                pass
    return dict(scores)

# 候補の手を計算（高速化のため周辺に限定）
def has_stone(board):
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if board[r][c] != EMPTY:
                return True
    return False

def candidate_moves(board, radius=2):
    cand = set()
    if not has_stone(board):
        mids = [BOARD_SIZE//2, BOARD_SIZE//2 - 1]
        for r in mids:
            for c in mids:
                if on_board(r,c) and board[r][c]==EMPTY:
                    cand.add((r,c))
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                rr,cc = mids[0]+dr, mids[0]+dc
                if on_board(rr,cc) and board[rr][cc]==EMPTY:
                    cand.add((rr,cc))
        return list(cand)
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if board[r][c] != EMPTY:
                for dr in range(-radius, radius+1):
                    for dc in range(-radius, radius+1):
                        rr,cc = r+dr, c+dc
                        if on_board(rr,cc) and board[rr][cc]==EMPTY:
                            cand.add((rr,cc))
    return list(cand)

# 局面評価
W4, W3, W2 = 10000, 500, 50
VW  = 1000000  # 勝ちの価値

def evaluate(board, me):
    opp = P1 if me==P2 else P2
    if check_win(board, me):  return VW
    if check_win(board, opp): return -VW

    def line_score(who):
        total = 0
        dirs = [(1,0),(0,1),(1,1),(1,-1)]
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                for dr,dc in dirs:
                    cnt = 0
                    spaces_left = 0
                    for k in range(WIN_LEN):
                        rr,cc = r+k*dr, c+k*dc
                        if not on_board(rr,cc): 
                            cnt = -1; break
                        v = board[rr][cc]
                        if v==who: cnt += 1
                        elif v==EMPTY: spaces_left += 1
                        else: cnt = -1; break
                    if cnt >= 0:
                        if cnt>=4: total += W4
                        elif cnt==3 and spaces_left>=2: total += W3
                        elif cnt==2 and spaces_left>=3: total += W2
        return total

    return line_score(me) - line_score(opp)

# ミニマックス
def minimax(board, depth, me, to_move, alpha, beta):
    if depth == 0 or check_win(board, P1) or check_win(board, P2) or not has_empty(board):
        return evaluate(board, me), None

    best_move = None
    moves = candidate_moves(board)

    center = (BOARD_SIZE-1)/2
    moves.sort(key=lambda mv: abs(mv[0]-center)+abs(mv[1]-center))

    if to_move == me:
        best = -math.inf
        for r,c in moves:
            board[r][c] = to_move
            score,_ = minimax(board, depth-1, me, P1 if to_move==P2 else P2, alpha, beta)
            board[r][c] = EMPTY
            if score > best:
                best, best_move = score, (r,c)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best, best_move
    else:
        best = math.inf
        for r,c in moves:
            board[r][c] = to_move
            score,_ = minimax(board, depth-1, me, P1 if to_move==P2 else P2, alpha, beta)
            board[r][c] = EMPTY
            if score < best:
                best, best_move = score, (r,c)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best, best_move

# P1(学習AI)の思考パターン
def choose_p1(board, memory, opp_history):
    # カウンターの候補に点数をつけて候補を絞る
    counter_scores = get_counter_scores(memory, opp_history)
    # 候補を集める
    root_moves = candidate_moves(board)

    # まずミニマックスで集めた候補の基礎スコアを評価する
    scored = []
    for mv in root_moves:
        r,c = mv
        board[r][c] = P1
        base,_ = minimax(board, SEARCH_DEPTH-1, P1, P2, -math.inf, math.inf)
        board[r][c] = EMPTY
        bonus = counter_scores.get(mv, 0) * 5 
        scored.append((base + bonus, mv))

    if not scored:
        return None
    scored.sort(reverse=True, key=lambda x: x[0])
    return scored[0][1]

# P2(相手AI)：直近手を参考にするカウンター寄りのAI
def choose_p2(board, opp_history):
    if opp_history:
        lr, lc = opp_history[-1]
        near = []
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr==0 and dc==0: continue
                rr,cc = lr+dr, lc+dc
                if on_board(rr,cc) and board[rr][cc]==EMPTY:
                    near.append((rr,cc))
        if near:
            return random.choice(near)
    cands = candidate_moves(board)
    return random.choice(cands) if cands else None

# AI同士で対戦
def play_one(memory):
    board = create_board()
    hist_p1, hist_p2 = [], []
    moves_p1, moves_p2 = [], []

    turn = P1
    while True:
        if turn == P1:
            mv = choose_p1(board, memory, hist_p2)
            if mv is None:  
                result = 0; break
            r,c = mv
            board[r][c] = P1
            hist_p1.append(mv); moves_p1.append(mv)
            if check_win(board, P1):
                result = P1; break
            turn = P2
        else:
            mv = choose_p2(board, hist_p1)
            if mv is None:
                result = 0; break
            r,c = mv
            board[r][c] = P2
            hist_p2.append(mv); moves_p2.append(mv)
            if check_win(board, P2):
                result = P2; break
            turn = P1
        if not has_empty(board):
            result = 0; break

    # 学習
    if result == P1:
        add_experience(memory, hist_p2, moves_p1, "win")
    elif result == P2:
        add_experience(memory, hist_p2, moves_p1, "lose")
    else:
        add_experience(memory, hist_p2, moves_p1, "draw")
    return result

# メイン（10万試合、1000試合ごと保存、毎試合報告）
def main():
    memory = load_memory()
    w=l=d=0
    t0 = time.time()
    for g in range(1, TOTAL_GAMES+1):
        res = play_one(memory)
        if res==P1: w+=1
        elif res==P2: l+=1
        else: d+=1

        if g % REPORT_EVERY == 0:
            print(f"Game {g}: result={'P1 win' if res==P1 else ('P2 win' if res==P2 else 'draw')} | cum W/L/D = {w}/{l}/{d}")

        if g % SAVE_EVERY == 0:
            save_memory(memory)
            elapsed = time.time()-t0
            print(f"[SAVE] {g} games | W/L/D={w}/{l}/{d} | elapsed {elapsed:.1f}s | saved to: {MEMORY_FILE}")

    save_memory(memory)
    elapsed = time.time()-t0
    print(f"[DONE] {TOTAL_GAMES} games finished. Final W/L/D={w}/{l}/{d}. Saved to: {MEMORY_FILE} (elapsed {elapsed:.1f}s)")

if __name__ == "__main__":
    main()
