from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from pathlib import Path
import json, random
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'pelada_entre_amigos_chave_secreta_2026'

DATA_FILE = Path(__file__).with_name('data.json')
DEFAULT_DATA = {
    'users': [],
    'participants': [],
    'teams': [],
    'goal_log': [],
    'history': [],
    'players_per_team': 5
}

def load_data():
    if not DATA_FILE.exists():
        save_data(DEFAULT_DATA.copy())
    try:
        data = json.loads(DATA_FILE.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        data = DEFAULT_DATA.copy()
    
    # Migra automaticamente o formato antigo (times A e B) para a nova lista de times.
    old_teams = data.get('teams', [])
    if isinstance(old_teams, dict):
        teams = []
        for key, name in [('a', 'Time 1'), ('b', 'Time 2')]:
            players = old_teams.get(key, [])
            if players:
                teams.append({'id': len(teams), 'name': name, 'players': players, 'score': data.get('score', {}).get(key, 0)})
        data['teams'] = teams
        data['goal_log'] = [dict(g, team=(g.get('team', 'Time A').replace('Time A', 'Time 1').replace('Time B', 'Time 2'))) for g in data.get('goal_log', [])]
    
    data.setdefault('users', [])
    data.setdefault('participants', [])
    data.setdefault('teams', [])
    data.setdefault('goal_log', [])
    data.setdefault('history', [])
    data.setdefault('players_per_team', 5)
    return data

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def public_state(data):
    # Remove a lista de usuários e senhas do retorno da API pública por segurança
    return {k: v for k, v in data.items() if k != 'users'}

# Decorador para proteger rotas que exigem login
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify(error='Não autorizado. Faça login novamente.'), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- ROTAS DE AUTENTICAÇÃO ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        
        data = load_data()
        user = next((u for u in data['users'] if u['username'].lower() == username.lower()), None)
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('Usuário ou senha inválidos.', 'erro')
            
    return render_template('login.html')

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if 'user_id' in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        
        if not username or not password:
            flash('Preencha usuário e senha.', 'erro')
            return redirect(url_for('registro'))
            
        data = load_data()
        if any(u['username'].lower() == username.lower() for u in data['users']):
            flash('Este nome de usuário já está em uso.', 'erro')
            return redirect(url_for('registro'))
            
        new_user = {
            'id': len(data['users']) + 1,
            'username': username,
            'password_hash': generate_password_hash(password)
        }
        data['users'].append(new_user)
        save_data(data)
        
        flash('Conta criada com sucesso! Faça login.', 'sucesso')
        return redirect(url_for('login'))
        
    return render_template('registro.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- ROTAS DA APLICAÇÃO (PROTEGIDAS) ---

@app.get('/')
@login_required
def index():
    return render_template('index.html', username=session.get('username'))

@app.get('/api/state')
@login_required
def state():
    return jsonify(public_state(load_data()))

@app.post('/api/participants')
@login_required
def add_participant():
    name = (request.json or {}).get('name', '').strip()
    if not name:
        return jsonify(error='Digite o nome do participante.'), 400
    data = load_data()
    if any(p.lower() == name.lower() for p in data['participants']):
        return jsonify(error='Esse participante já está na lista.'), 409
    data['participants'].append(name)
    save_data(data)
    return jsonify(public_state(data))

@app.delete('/api/participants/<int:index>')
@login_required
def remove_participant(index):
    data = load_data()
    if index < 0 or index >= len(data['participants']):
        return jsonify(error='Participante não encontrado.'), 404
    name = data['participants'].pop(index)
    for team in data['teams']:
        team['players'] = [p for p in team['players'] if p != name]
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/draw')
@login_required
def draw_teams():
    data = load_data()
    players = data['participants'][:]
    try:
        per_team = int((request.json or {}).get('players_per_team', data.get('players_per_team', 5)))
    except (TypeError, ValueError):
        per_team = 5
    if per_team < 1 or per_team > 30:
        return jsonify(error='A quantidade por time deve ser entre 1 e 30.'), 400
    if len(players) < 2:
        return jsonify(error='Adicione pelo menos 2 participantes para sortear os times.'), 400
    random.SystemRandom().shuffle(players)
    data['players_per_team'] = per_team
    data['teams'] = []
    for start in range(0, len(players), per_team):
        idx = len(data['teams'])
        data['teams'].append({'id': idx, 'name': f'Time {idx + 1}', 'players': players[start:start + per_team], 'score': 0})
    data['goal_log'] = []
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/swap')
@login_required
def swap_players():
    payload = request.json or {}
    data = load_data()
    try:
        from_id, to_id = int(payload.get('from')), int(payload.get('to'))
    except (TypeError, ValueError):
        return jsonify(error='Troca inválida.'), 400
    player = payload.get('player')
    source = next((t for t in data['teams'] if t['id'] == from_id), None)
    target = next((t for t in data['teams'] if t['id'] == to_id), None)
    if not source or not target or source == target or player not in source['players']:
        return jsonify(error='Não foi possível realizar essa troca.'), 400
    source['players'].remove(player)
    target['players'].append(player)
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/goal')
@login_required
def goal():
    payload = request.json or {}
    try:
        team_id = int(payload.get('team'))
    except (TypeError, ValueError):
        return jsonify(error='Time inválido.'), 400
    scorer = (payload.get('scorer') or '').strip()
    data = load_data()
    team = next((t for t in data['teams'] if t['id'] == team_id), None)
    if not team or not team['players']:
        return jsonify(error='Sorteie os times antes de registrar gols.'), 400
    team['score'] += 1
    data['goal_log'].append({'team': team['name'], 'scorer': scorer or 'Não informado', 'time': datetime.now().strftime('%H:%M')})
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/goal/undo')
@login_required
def undo_goal():
    data = load_data()
    if not data['goal_log']:
        return jsonify(error='Não há gols para desfazer.'), 400
    last = data['goal_log'].pop()
    team = next((t for t in data['teams'] if t['name'] == last['team']), None)
    if team:
        team['score'] = max(0, team['score'] - 1)
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/finish')
@login_required
def finish_match():
    data = load_data()
    if not data['teams']:
        return jsonify(error='Não há partida para finalizar.'), 400
    data['history'].insert(0, {'date': datetime.now().strftime('%d/%m/%Y %H:%M'), 'teams': [{'name': t['name'], 'players': t['players'][:], 'score': t['score']} for t in data['teams']]})
    data['history'] = data['history'][:30]
    data['teams'] = []
    data['goal_log'] = []
    save_data(data)
    return jsonify(public_state(data))

@app.post('/api/reset')
@login_required
def reset_match():
    data = load_data()
    for team in data['teams']:
        team['score'] = 0
    data['goal_log'] = []
    save_data(data)
    return jsonify(public_state(data))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)