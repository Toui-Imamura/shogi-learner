# shogi-learner

自己学習で強くなる将棋エンジンの簡易フレームワーク（サンプル）

参考: https://qiita.com/pocokhc/items/a1b5f66361f23b2aefe8

## 構成
- train.py: 自己対局と学習ループの雛形
- game.py: 将棋盤（python-shogi利用）ラッパー
- mcts.py: MCTSの簡易実装（プレースホルダ）
- model.py: ニューラルネットの雛形（PyTorchがあれば利用）
- replay_buffer.py: リプレイバッファ
- utils.py: ヘルパー

## 使い方
1. 仮想環境を作成・有効化

```bash
python3 -m venv shogi-learner/venv
source shogi-learner/venv/bin/activate
```

2. 依存をインストール

```bash
pip install -r shogi-learner/requirements.txt
```

3. 学習スクリプトを実行

```bash
python shogi-learner/train.py
```

※ これは学習フローの雛形です。Qiita記事のフレームワークや手法を参考に拡張してください。