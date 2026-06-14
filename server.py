from flask import Flask, jsonify, request, send_file
import os
from model import PolicyValueNet
from mcts import MCTS
from game import ShogiGame
try:
    import shogi
except Exception:
    shogi = None

app = Flask(__name__)
BASE_DIR = os.path.dirname(__file__)
MODELS_DIR = os.path.join(BASE_DIR, 'models')

# シンプルなセッション保持（単一セッション）
SESSION = {}


@app.route('/')
def index():
    # シンプルな HTML UI を返す
    html = '''
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8">
      <title>Shogi Learner - Models</title>
    </head>
    <body>
      <h1>Available Models</h1>
      <div id="list">Loading...</div>
      <form id="playForm">
        <label>Select opponent model:</label>
        <select id="modelSelect"></select>
        <button type="button" onclick="play()">Play 1 game</button>
      </form>
      <pre id="result"></pre>
    <script>
    async function fetchModels(){
      const r = await fetch('/models');
      const data = await r.json();
      const sel = document.getElementById('modelSelect');
      sel.innerHTML = '';
      data.models.forEach(m => {
        const o = document.createElement('option'); o.value = m; o.text = m; sel.appendChild(o);
      });
      document.getElementById('list').textContent = data.models.length + ' models';
    }
    async function play(){
      const sel = document.getElementById('modelSelect');
      const name = sel.value;
      const r = await fetch('/play', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({opponent: name})});
      const res = await r.json();
      document.getElementById('result').textContent = JSON.stringify(res, null, 2);
    }
    fetchModels();
    </script>
    </body>
    </html>
    '''
    return html


@app.route('/models')
def list_models():
    if not os.path.exists(MODELS_DIR):
        return jsonify({'models': []})
    files = sorted([f for f in os.listdir(MODELS_DIR) if os.path.isfile(os.path.join(MODELS_DIR, f))])
    return jsonify({'models': files})


@app.route('/play', methods=['POST'])
def play():
    data = request.get_json() or {}
    opponent = data.get('opponent')
    if not opponent:
        return jsonify({'error': 'no opponent specified'}), 400
    path = os.path.join(MODELS_DIR, opponent)
    if not os.path.exists(path):
        return jsonify({'error': 'model not found'}), 404

    # サーバー側の最新モデルを 'current_model.pt' として想定するか、最新のファイルを使う
    # ここでは models 内で一番新しいファイルを自分側モデルとする
    my_model_file = None
    model_files = sorted([f for f in os.listdir(MODELS_DIR) if os.path.isfile(os.path.join(MODELS_DIR, f))])
    if model_files:
        my_model_file = os.path.join(MODELS_DIR, model_files[-1])

    try:
        opponent_net = PolicyValueNet.load(path)
    except Exception as e:
        return jsonify({'error': f'failed to load opponent model: {e}'}), 500

    try:
        my_net = PolicyValueNet.load(my_model_file) if my_model_file else PolicyValueNet()
    except Exception:
        my_net = PolicyValueNet()

    # MCTS を用いた簡易対戦（1ゲーム）
    game = ShogiGame()
    mcts_my = MCTS(my_net)
    mcts_op = MCTS(opponent_net)

    game.reset()
    turn = 0
    while not game.is_game_over() and turn < 200:
        if game is None:
            break
        # 交互に MCTS で動かす
        if turn % 2 == 0:
            pi = mcts_my.get_action_probs(game)
            move = mcts_my.select_move(pi)
        else:
            pi = mcts_op.get_action_probs(game)
            move = mcts_op.select_move(pi)
        game.apply_move(move)
        turn += 1

    winner = game.get_winner()
    return jsonify({'winner': int(winner), 'turns': turn})


@app.route('/human')
def human_ui():
        # シンプルな UI: モデル選択 -> ゲーム開始 -> 人間が駒をクリックして移動
        html = '''
<!doctype html>
<html>
<head>
    <meta charset="utf-8">
    <title>Shogi Learner - Human vs Model</title>
    <style>
        body{font-family:system-ui,Helvetica,Arial}
        table.board{border-collapse:collapse}
        table.board td{width:44px;height:44px;border:1px solid #666;text-align:center;vertical-align:middle;font-size:20px;cursor:pointer}
        td.highlight{background:#fffa90}
        td.selected{background:#90f0ff}
    </style>
</head>
<body>
    <h1>Human vs Model</h1>
    <div>
        <label>Opponent model: </label>
        <select id="modelSelect"></select>
        <label>Human side: </label>
        <select id="sideSelect"><option value="1">先手</option><option value="-1">後手</option></select>
        <button onclick="startGame()">Start Game</button>
    </div>
    <h2>Board</h2>
    <div id="boardWrap"></div>
    <div>
        <button onclick="resetGame()">Reset</button>
    </div>
    <h3>Legal moves</h3>
    <pre id="moves">-</pre>
    <pre id="status">Not started</pre>
    <h3>Move History</h3>
    <div id="history">-</div>
<script>
let boardMap = [];
let selectedFrom = null;
async function fetchModels(){
    const r = await fetch('/models');
    const data = await r.json();
    const sel = document.getElementById('modelSelect');
    sel.innerHTML = '';
    data.models.forEach(m => { const o = document.createElement('option'); o.value = m; o.text = m; sel.appendChild(o); });
}
function pieceToChar(sym){
    if(!sym || sym==='.') return '';
    let promoted = false;
    if(sym.startsWith('+')){ promoted = true; sym = sym.slice(1); }
    const map = {'P':'歩','L':'香','N':'桂','S':'銀','G':'金','B':'角','R':'飛','K':'玉'};
    let ch = map[sym.toUpperCase()] || sym;
    if(promoted){ if(ch==='歩') ch='と'; else if(ch==='香') ch='成香'; else if(ch==='桂') ch='成桂'; else if(ch==='銀') ch='成銀'; else if(ch==='角') ch='馬'; else if(ch==='飛') ch='龍'; }
    return ch;
}
function renderBoard(){
    const wrap = document.getElementById('boardWrap'); wrap.innerHTML='';
    const table = document.createElement('table'); table.className='board';
    // header row: files 9..1
    const header = document.createElement('tr');
    for(let c=0;c<9;c++){ const th=document.createElement('th'); th.style.width='44px'; th.textContent=9-c; header.appendChild(th); }
    table.appendChild(header);
    for(let r=0;r<9;r++){
        const tr = document.createElement('tr');
        for(let c=0;c<9;c++){
            const idx = r*9 + c;
            const cell = document.createElement('td');
            cell.dataset.idx = boardMap[idx] ? boardMap[idx].idx : idx;
            const sym = boardMap[idx] ? boardMap[idx].piece : null;
            cell.textContent = sym ? pieceToChar(sym) : '';
            if(sym && sym!=='.'){
                if(sym === sym.toLowerCase()) cell.classList.add('white'); else cell.classList.add('black');
            }
            cell.onclick = onCellClick;
            tr.appendChild(cell);
        }
        table.appendChild(tr);
    }
    wrap.appendChild(table);
}
async function onCellClick(e){
    const idx = parseInt(e.currentTarget.dataset.idx);
    if(e.currentTarget.classList.contains('highlight') && selectedFrom!==null){
        await fetch('/move', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({from: selectedFrom, to: idx})});
        selectedFrom = null; await updateState(); return;
    }
    document.querySelectorAll('td').forEach(td=>td.classList.remove('highlight','selected'));
    selectedFrom = idx; e.currentTarget.classList.add('selected');
    const r = await fetch('/legal_from?idx='+idx); const j = await r.json();
    document.getElementById('moves').textContent = j.moves.map(m=>m.usi).join(' ');
    j.moves.forEach(m=>{ if(m.to!==null){ const td = document.querySelector('td[data-idx="'+m.to+'"]'); if(td) td.classList.add('highlight'); } });
}
async function updateState(){
    const r = await fetch('/state'); const data = await r.json();
    if(data.error){ document.getElementById('status').textContent = data.error; return; }
    boardMap = data.board_map || [];
    renderBoard();
    document.getElementById('moves').textContent = data.legal_moves.join(' ');
    document.getElementById('status').textContent = 'turn: '+data.turn + (data.winner!==null?(' winner: '+data.winner):'');
    document.getElementById('history').textContent = (data.history || []).join(' ');
}
async function startGame(){
    const model = document.getElementById('modelSelect').value;
    const side = parseInt(document.getElementById('sideSelect').value);
    const r = await fetch('/start', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({opponent: model, human_side: side})});
    const j = await r.json(); if(j.error){ document.getElementById('status').textContent = j.error; return; }
    await updateState();
}
async function resetGame(){ await fetch('/reset', {method:'POST'}); await updateState(); }
fetchModels();
</script>
</body>
</html>
'''
        return html


@app.route('/start', methods=['POST'])
def start():
    data = request.get_json() or {}
    opponent = data.get('opponent')
    human_side = int(data.get('human_side', 1))
    path = os.path.join(MODELS_DIR, opponent) if opponent else None
    opponent_net = None
    if path and os.path.exists(path):
        try:
            opponent_net = PolicyValueNet.load(path)
        except Exception as e:
            return jsonify({'error': f'failed to load opponent model: {e}'}), 500

    # セッション初期化
    SESSION.clear()
    SESSION['game'] = ShogiGame()
    SESSION['human_side'] = human_side
    SESSION['opponent_net'] = opponent_net
    SESSION['mcts_op'] = MCTS(opponent_net) if opponent_net else None
    SESSION['turns'] = 0
    SESSION['last_move'] = None
    SESSION['history'] = []
    return jsonify({'ok': True})


@app.route('/state')
def state():
    g = SESSION.get('game')
    if not g:
        return jsonify({'error': 'no active session'}), 400
    sfen = g.get_state()
    # legal moves
    legal = []
    board_map = []
    if shogi is not None:
        try:
            legal = [m.usi() for m in g.board.legal_moves]
        except Exception:
            legal = []
        # Build board map: for each square index 0..80 include piece symbol and square name
        try:
            for idx in range(81):
                p = g.board.piece_at(idx)
                piece = p.symbol() if p is not None else '.'
                sqname = shogi.SQUARE_NAMES[idx] if hasattr(shogi, 'SQUARE_NAMES') else str(idx)
                board_map.append({'idx': idx, 'sq': sqname, 'piece': piece})
        except Exception:
            board_map = []
    else:
        legal = g.legal_moves()
        # dummy board map
        for i, v in enumerate(g.get_state().get('moves', [])):
            board_map.append({'idx': i, 'sq': str(i), 'piece': v})
    winner = None
    if g.is_game_over():
        winner = int(g.get_winner())
    return jsonify({'sfen': sfen, 'legal_moves': legal, 'turn': SESSION.get('turns', 0), 'winner': winner, 'board_map': board_map, 'history': SESSION.get('history', []), 'last_move': SESSION.get('last_move')})


@app.route('/legal_from')
def legal_from():
    idx = request.args.get('idx')
    if idx is None:
        return jsonify({'moves': []})
    try:
        idx = int(idx)
    except Exception:
        return jsonify({'moves': []})

    g = SESSION.get('game')
    if not g:
        return jsonify({'moves': []})

    moves = []
    if shogi is not None:
        try:
            for m in g.board.legal_moves:
                if getattr(m, 'from_square', None) == idx:
                    moves.append({'usi': m.usi(), 'to': getattr(m, 'to_square', None)})
        except Exception:
            pass
    else:
        moves = [{'usi': str(m), 'to': None} for m in g.legal_moves()]
    return jsonify({'moves': moves})


@app.route('/move', methods=['POST'])
def move():
    data = request.get_json() or {}
    mv = data.get('move')
    mv_from = data.get('from')
    mv_to = data.get('to')
    g = SESSION.get('game')
    if not g:
        return jsonify({'error': 'no active session'}), 400

    if not mv and (mv_from is None or mv_to is None):
        return jsonify({'error': 'no move provided'}), 400

    # 人間の手を適用
    try:
        if shogi is not None:
            if mv:
                move_obj = shogi.Move.from_usi(mv)
            else:
                move_obj = None
                for m in g.board.legal_moves:
                    if getattr(m, 'from_square', None) == int(mv_from) and getattr(m, 'to_square', None) == int(mv_to):
                        move_obj = m
                        break
                if move_obj is None:
                    return jsonify({'error': 'illegal move'}), 400
            g.board.push(move_obj)
            # record human move
            try:
                usi = move_obj.usi()
            except Exception:
                usi = str(mv or (mv_from, mv_to))
            SESSION.setdefault('history', []).append(usi)
            SESSION['last_move'] = usi
        else:
            # ダミー
            hm = mv or (mv_from, mv_to)
            g.apply_move(hm)
            SESSION.setdefault('history', []).append(str(hm))
            SESSION['last_move'] = str(hm)
    except Exception as e:
        return jsonify({'error': f'failed to apply move: {e}'}), 400

    SESSION['turns'] = SESSION.get('turns', 0) + 1

    # 対戦相手の手（モデル）を一手指す
    try:
        if SESSION.get('mcts_op'):
            mcts = SESSION['mcts_op']
            pi = mcts.get_action_probs(g)
            mv_obj = mcts.select_move(pi)
            if shogi is not None:
                g.board.push(mv_obj)
                try:
                    usi2 = mv_obj.usi()
                except Exception:
                    usi2 = str(mv_obj)
                SESSION.setdefault('history', []).append(usi2)
                SESSION['last_move'] = usi2
            else:
                g.apply_move(mv_obj)
                SESSION.setdefault('history', []).append(str(mv_obj))
                SESSION['last_move'] = str(mv_obj)
            SESSION['turns'] += 1
    except Exception as e:
        # モデルがない、または失敗した場合はスキップ
        pass

    return jsonify({'ok': True})


@app.route('/reset', methods=['POST'])
def reset():
    g = SESSION.get('game')
    if g:
        g.reset()
    SESSION['turns'] = 0
    SESSION['history'] = []
    return jsonify({'ok': True})


if __name__ == '__main__':
    # デフォルトで localhost:5000 で起動
    app.run(host='0.0.0.0', port=5000)
