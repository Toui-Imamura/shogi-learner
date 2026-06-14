try:
    import shogi
except Exception:
    shogi = None


class ShogiGame:
    def __init__(self):
        if shogi is None:
            self._dummy = True
            self._moves = []
            self._turn = 1
            self._over = False
            self._winner = 1
        else:
            self.board = shogi.Board()

    def reset(self):
        if shogi is None:
            self._moves = []
            self._turn = 1
            self._over = False
            self._winner = 1
        else:
            self.board.reset()

    def get_state(self):
        if shogi is None:
            return {'moves': tuple(self._moves), 'turn': self._turn}
        else:
            return self.board.sfen()

    def legal_moves(self):
        if shogi is None:
            return [0, 1]
        else:
            return list(self.board.legal_moves)

    def apply_move(self, move):
        if shogi is None:
            self._moves.append(move)
            if len(self._moves) > 10:
                self._over = True
                self._winner = 1 if sum(self._moves) % 2 == 0 else -1
        else:
            self.board.push(move)

    def is_game_over(self):
        if shogi is None:
            return self._over
        else:
            return self.board.is_game_over()

    def get_winner(self):
        if shogi is None:
            return self._winner
        else:
            # 先手:1, 後手:-1 のように返す簡易ラッパー
            # python-shogi のバージョンによって Board.result() が存在しない場合があるため
            # 安全に呼び出してフォールバック処理を行う
            try:
                result = self.board.result()
            except Exception:
                result = None

            if result is not None:
                if result == '1-0':
                    return 1
                elif result == '0-1':
                    return -1
                else:
                    return 0

            # result が使えない場合はチェックメイト判定で勝者を推定する
            try:
                # board.turn は次に指す側（True=先手）
                if hasattr(self.board, 'is_checkmate') and self.board.is_checkmate():
                    return -1 if self.board.turn else 1
                if hasattr(self.board, 'is_mate') and self.board.is_mate():
                    return -1 if self.board.turn else 1
            except Exception:
                pass

            # 判定できなければ引き分け(0)
            return 0
