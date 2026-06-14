import random

class MCTS:
    def __init__(self, net=None):
        self.net = net

    def get_action_probs(self, game, temperature=1.0):
        legal = game.legal_moves()
        # ランダムに確率を割り当てる簡易実装
        probs = [random.random() for _ in legal]
        s = sum(probs)
        probs = [p/s for p in probs]
        # マップ move->prob
        return dict(zip(legal, probs))

    def select_move(self, pi):
        # 確率分布から選ぶ
        moves = list(pi.keys())
        probs = list(pi.values())
        import numpy as np
        return moves[int(np.random.choice(len(moves), p=probs))]
