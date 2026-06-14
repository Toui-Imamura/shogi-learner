try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH = True
except Exception:
    TORCH = False


class PolicyValueNet:
    def __init__(self):
        if TORCH:
            import torch
            # デバイスを自動選択（GPU が使えるなら CUDA）
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            self.net = SimpleNet().to(self.device)
            self.opt = torch.optim.Adam(self.net.parameters(), lr=1e-3)
        else:
            self.device = None
            self.net = None

    def predict(self, state):
        if TORCH:
            # ダミー: ランダムな出力
            import numpy as np
            return np.random.rand(10), 0
        else:
            import random
            return [0.5], 0

    def train_step(self, batch):
        if not TORCH:
            return
        # バッチは (state, policy, reward) のリスト
        # 簡易実装: state が数値配列であることを期待し、モデル出力の平均を value とみなして報酬に対して MSE を最小化する
        import torch
        import torch.nn.functional as F
        try:
            # states を数値配列に変換できるか試す
            states = []
            rewards = []
            for s, p, r in batch:
                # s がリスト/タプル/ndarray の場合のみ扱う
                if isinstance(s, (list, tuple)):
                    states.append(list(s))
                    rewards.append(float(r))
                else:
                    # 数値配列でないデータが混ざっている場合は学習スキップ
                    return
            x = torch.tensor(states, dtype=torch.float32, device=self.device)
            y = torch.tensor(rewards, dtype=torch.float32, device=self.device)
            # フォワード
            preds = self.net(x)
            # 出力をスカラに縮約して value とみなす
            values = preds.mean(dim=1)
            loss = F.mse_loss(values, y)
            self.opt.zero_grad()
            loss.backward()
            self.opt.step()
            return loss.item()
        except Exception:
            return

    def save(self, path):
        import os
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        if TORCH:
            import torch
            # state_dict を CPU に移して保存（GPU 環境での互換性確保）
            sd = {k: v.cpu() for k, v in self.net.state_dict().items()}
            torch.save(sd, path)
        else:
            # トーチ無し環境ではダミーファイルを作る
            import json
            with open(path, 'w') as f:
                json.dump({'dummy': True}, f)

    @classmethod
    def load(cls, path):
        inst = cls()
        if TORCH:
            import torch
            sd = torch.load(path, map_location='cpu')
            # load_state_dict の前にネットワークを作成しておく
            try:
                inst.net.load_state_dict(sd)
                # モデルを希望デバイスへ移動
                if hasattr(inst, 'device') and inst.device is not None:
                    inst.net.to(inst.device)
            except Exception:
                # 読み込み失敗でもインスタンスは返す
                pass
        # トーチが無ければそのままインスタンスを返す
        return inst


if TORCH:
    class SimpleNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.fc1 = nn.Linear(256, 128)
            self.fc2 = nn.Linear(128, 64)

        def forward(self, x):
            x = F.relu(self.fc1(x))
            x = self.fc2(x)
            return x
