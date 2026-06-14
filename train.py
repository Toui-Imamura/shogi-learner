"""簡易自己対局＋学習ループの雛形
実行: python train.py
"""
import time
import os
from collections import deque

from game import ShogiGame
from replay_buffer import ReplayBuffer
from model import PolicyValueNet
from mcts import MCTS


def self_play_episode(game, mcts, temperature=1.0):
    states = []
    policies = []
    rewards = []

    game.reset()
    while not game.is_game_over():
        pi = mcts.get_action_probs(game, temperature)
        move = mcts.select_move(pi)
        states.append(game.get_state())
        policies.append(pi)
        game.apply_move(move)
    winner = game.get_winner()
    # 簡易: 勝者に対して +1, 敗者 -1
    for _ in states:
        rewards.append(1 if winner == 1 else -1)
    return list(zip(states, policies, rewards))


def main():
    game = ShogiGame()
    net = PolicyValueNet()
    mcts = MCTS(net)
    # バッファ容量を大きく確保（デフォルトは 1,000,000）
    buffer = ReplayBuffer(1000000)

    models_dir = os.path.join(os.path.dirname(__file__), 'models')
    os.makedirs(models_dir, exist_ok=True)

    # 長めのループ: ここでは 10,000 エポックまで回す（必要に応じて調整）
    for epoch in range(1, 10001):
        episode = self_play_episode(game, mcts)
        for s, p, r in episode:
            buffer.push((s, p, r))
        if len(buffer) >= 512:
            batch = buffer.sample(128)
            net.train_step(batch)
        if epoch % 10 == 0:
            print(f"Epoch {epoch}: buffer={len(buffer)}")
        # 100 試行ごとにモデルを保存
        if epoch % 100 == 0:
            path = os.path.join(models_dir, f"model_epoch_{epoch}.pt")
            try:
                net.save(path)
                print(f"Saved model: {path}")
            except Exception as e:
                print(f"Failed to save model: {e}")
        time.sleep(0.1)


if __name__ == '__main__':
    main()
