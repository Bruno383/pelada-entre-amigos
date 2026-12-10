let appState = null;
let remaining = 7 * 60;
let timerInterval = null;
let timerRunning = false;
const $ = (id) => document.getElementById(id);
const palette = ['green', 'blue', 'orange', 'purple', 'red', 'teal'];
async function api(url, method = 'GET', body = null) {
  const options = { method, headers: {} };
  if (body !== null) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
  const response = await fetch(url, options); const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Não foi possível concluir a operação.');
  return data;
}
function toast(message) { const el = $('toast'); el.textContent = message; el.classList.add('show'); clearTimeout(toast.timeout); toast.timeout = setTimeout(() => el.classList.remove('show'), 2600); }
function esc(value) { return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function render(data) {
  appState = data;
  $('participantCount').textContent = `${data.participants.length} jogador${data.participants.length === 1 ? '' : 'es'}`;
  $('presenceHint').textContent = data.participants.length < 2 ? 'Mínimo de 2 participantes para sortear.' : `${data.participants.length} confirmados para a pelada.`;
  $('participantList').innerHTML = data.participants.length ? data.participants.map((p,i) => `<div class="participant-row"><span class="player-name"><span class="avatar">${esc(p.charAt(0).toUpperCase())}</span>${esc(p)}</span><button class="remove-btn" data-remove="${i}" title="Remover">×</button></div>`).join('') : '<div class="empty-state">Ainda não tem ninguém na lista.<br>Adicione os participantes para começar!</div>';
  $('drawBtn').disabled = data.participants.length < 2; $('redrawBtn').disabled = data.participants.length < 2;
  if (data.players_per_team) $('playersPerTeam').value = String(data.players_per_team);
  const hasTeams = data.teams.length > 0;
  $('finishMatch').disabled = !hasTeams;
  $('teamsGrid').innerHTML = hasTeams ? data.teams.map((team, index) => `<div class="team-card team-${palette[index % palette.length]}"><div class="team-card-head"><span class="team-dot"></span><b>${esc(team.name.toUpperCase())}</b><span>${team.players.length}</span></div><div class="team-players">${team.players.map(p => `<div class="team-player"><span>${esc(p)}</span><button class="swap-btn" data-swap="${esc(p)}" data-from="${team.id}" title="Mover jogador">⇄</button></div>`).join('') || '<p class="team-empty">Sem jogadores</p>'}</div></div>`).join('') : '<p class="team-empty">Aguardando sorteio...</p>';
  $('scoreboard').innerHTML = hasTeams ? data.teams.map((team,index) => `<div class="score-team score-team-dynamic"><div class="team-emblem ${palette[index % palette.length]}">${index + 1}</div><h3>${esc(team.name.toUpperCase())}</h3><strong>${team.score}</strong><button class="goal-btn ${palette[index % palette.length]}-btn" data-goal="${team.id}">＋ GOL</button></div>`).join('') : '<p class="empty-line">Sorteie os times para exibir o placar.</p>';
  $('goalLog').innerHTML = data.goal_log.length ? [...data.goal_log].reverse().map(g => `<div class="goal-entry"><span>⚽ <b>${esc(g.scorer)}</b> · ${esc(g.team)}</span><small>${esc(g.time)}</small></div>`).join('') : '<p class="empty-line">Nenhum gol registrado ainda.</p>';
  $('historyList').innerHTML = data.history.length ? data.history.map(h => `<div class="history-entry"><small>${esc(h.date)}</small>${(h.teams || []).map(t => `<div><b>${esc(t.name)}</b>: ${t.score} gol(s) <small>· ${t.players.length} jogadores</small></div>`).join('')}</div>`).join('') : '<p class="empty-line">As partidas finalizadas aparecerão aqui.</p>';
}
async function refresh() { render(await api('/api/state')); }
$('addForm').addEventListener('submit', async e => { e.preventDefault(); const input = $('playerName'); try { render(await api('/api/participants', 'POST', {name: input.value})); input.value = ''; input.focus(); } catch(err) { toast(err.message); } });
$('participantList').addEventListener('click', async e => { const btn = e.target.closest('[data-remove]'); if (!btn) return; try { render(await api(`/api/participants/${btn.dataset.remove}`, 'DELETE')); } catch(err) { toast(err.message); } });
async function draw() { try { render(await api('/api/draw', 'POST', {players_per_team: Number($('playersPerTeam').value)})); toast('Times sorteados! Boa partida!'); } catch(err) { toast(err.message); } }
$('drawBtn').addEventListener('click', draw); $('redrawBtn').addEventListener('click', draw);
$('teamsGrid').addEventListener('click', async e => { const btn = e.target.closest('[data-swap]'); if (!btn) return; const from = Number(btn.dataset.from); const player = btn.dataset.swap; const options = appState.teams.filter(t => t.id !== from); if (!options.length) return toast('É necessário ter pelo menos dois times.'); const choice = prompt(`Mover ${player} para qual time?\n${options.map(t => `${t.id + 1} - ${t.name}`).join('\n')}\nDigite o número do time:`); if (choice === null) return; const target = options.find(t => t.id === Number(choice) - 1); if (!target) return toast('Número de time inválido.'); try { render(await api('/api/swap', 'POST', {player, from, to: target.id})); } catch(err) { toast(err.message); } });
$('scoreboard').addEventListener('click', async e => { const btn = e.target.closest('[data-goal]'); if (!btn) return; const teamId = Number(btn.dataset.goal); const team = appState.teams.find(t => t.id === teamId); const scorer = prompt(`Quem marcou o gol para ${team.name}?\nParticipantes: ${team.players.join(', ')}`) || ''; try { render(await api('/api/goal', 'POST', {team: teamId, scorer})); } catch(err) { toast(err.message); } });
$('undoGoal').addEventListener('click', async () => { try { render(await api('/api/goal/undo', 'POST', {})); } catch(err) { toast(err.message); } });
$('resetScore').addEventListener('click', async () => { if (!confirm('Tem certeza que deseja zerar o placar e apagar os gols desta partida?')) return; try { render(await api('/api/reset', 'POST', {})); } catch(err) { toast(err.message); } });
$('finishMatch').addEventListener('click', async () => { if (!confirm('Finalizar a partida e salvar o resultado no histórico?')) return; try { render(await api('/api/finish', 'POST', {})); stopTimer(); remaining = Number($('duration').value) * 60; updateTimer(); $('timerStatus').textContent = 'PRONTO'; toast('Resultado salvo no histórico.'); } catch(err) { toast(err.message); } });
function updateTimer() { const min = Math.floor(remaining / 60).toString().padStart(2, '0'); const sec = (remaining % 60).toString().padStart(2, '0'); $('timerDisplay').textContent = `${min}:${sec}`; }
function stopTimer() { clearInterval(timerInterval); timerInterval = null; timerRunning = false; $('timerStatus').textContent = 'PAUSADO'; }
$('startTimer').addEventListener('click', () => { if (timerRunning) return; if (remaining <= 0) remaining = Number($('duration').value) * 60; timerRunning = true; $('timerStatus').textContent = 'EM JOGO'; timerInterval = setInterval(() => { if (remaining > 0) { remaining--; updateTimer(); } if (remaining <= 0) { stopTimer(); $('timerStatus').textContent = 'ENCERRADO'; toast('Tempo de jogo encerrado!'); } }, 1000); });
$('pauseTimer').addEventListener('click', () => stopTimer());
$('resetTimer').addEventListener('click', () => { stopTimer(); remaining = Number($('duration').value) * 60; updateTimer(); $('timerStatus').textContent = 'PRONTO'; });
$('duration').addEventListener('change', () => { if (timerRunning) stopTimer(); remaining = Number($('duration').value) * 60; updateTimer(); $('timerStatus').textContent = 'PRONTO'; });
refresh().catch(err => toast(err.message)); updateTimer();
