from typing import Optional, Tuple
from learnable_ai import (
    BOARD_SIZE, WIN_LEN, EMPTY, P1, P2,
    create_board, is_on_board, check_win, board_full,
    load_memory, save_memory, choose_ai_move, learn, MEMORY_FILE
)

def print_board(board):
    header = "   " + " ".join([str(c) for c in range(BOARD_SIZE)])
    print(header)
    for r in range(BOARD_SIZE):
        row = []
        for c in range(BOARD_SIZE):
            v = board[r][c]
            row.append("." if v == EMPTY else ("O" if v == P1 else "X"))
        print(f"{r:2d} " + " ".join(row))

def main():
    print("五目並べ: あなた=O (先手), AI=X (後手)  —  連続3手読み(深さ3)ミニマックス + 学習バイアス")
    print(f"学習メモリ: {MEMORY_FILE}")
    memory = load_memory()

    board = create_board()
    human = P1
    ai = P2
    last_human: Optional[Tuple[int,int]] = None
    last_ai: Optional[Tuple[int,int]] = None

    print_board(board)

    turn = human  # 人間が先手
    while True:
        if turn == human:
            while True:
                try:
                    s = input("あなたの手 (例: r c) > ")
                    r, c = map(int, s.strip().split())
                    if not is_on_board(r, c):
                        print("盤外です。再入力してください。")
                        continue
                    if board[r][c] != EMPTY:
                        print("そのマスは埋まっています。再入力してください。")
                        continue
                    break
                except Exception:
                    print("入力形式が無効です。例: 3 4")
            board[r][c] = human
            last_human = (r, c)
            print_board(board)

            if check_win(board, human):
                print("あなたの勝ち！")
                # 対局結果をメモリに学習（AI負け）
                if last_human is None:
                    # 実質ありえないが保険
                    pass
                else:
                    if last_ai is not None:
                        learn(memory, last_human, last_ai, "lose")
                    else:
                        learn(memory, None, last_ai if last_ai else last_human, "lose")
                save_memory(memory)
                break

            if board_full(board):
                print("引き分け。")
                if last_ai is not None:
                    learn(memory, last_human, last_ai, "draw")
                else:
                    learn(memory, None, (BOARD_SIZE//2, BOARD_SIZE//2), "draw")
                save_memory(memory)
                break

            turn = ai

        else:
            # AI手
            ai_move = choose_ai_move(board, ai, memory, last_human)
            board[ai_move[0]][ai_move[1]] = ai
            last_ai = ai_move
            print(f"AIの手: {ai_move[0]} {ai_move[1]}")
            print_board(board)

            if check_win(board, ai):
                print("AIの勝ち！")
                # 学習（AI勝ち）
                learn(memory, last_human, last_ai, "win")
                save_memory(memory)
                break

            if board_full(board):
                print("引き分け。")
                if last_ai is not None:
                    learn(memory, last_human, last_ai, "draw")
                save_memory(memory)
                break

            turn = human

if __name__ == "__main__":
    main()
