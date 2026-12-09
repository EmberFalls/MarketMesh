const $ = (selector) => document.querySelector(selector);
const state = { user: null, view: 'home', authMode: 'login', data: null, datasets: null, queuedAnalyzer: false };
const safe = (text) => String(text ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

async function api(path, body) {
  const response = await fetch(path, { method: body ? 'POST' : 'GET', headers: body ? {'Content-Type':'application/json'} : {}, body: body ? JSON.stringify(body) : undefined, credentials: 'same-origin' });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Something went wrong.');
  return result;
}

function showView(view) {
  state.view = view;
  $('.site-shell').classList.toggle('hidden', view !== 'home');
  $('#authScreen').classList.toggle('hidden', view !== 'auth');
  $('#analyzerScreen').classList.toggle('hidden', view !== 'analyzer');
  window.scrollTo({top:0, behavior:'smooth'});
  if (view === 'auth') renderAuth();
  if (view === 'analyzer') initializeAnalyzer();
}

function renderAuth() {
  const signup = state.authMode === 'signup';
  $('#authKicker').textContent = signup ? 'JOIN THE EXPLORATION' : 'YOUR WORKSPACE';
  $('#authTitle').textContent = signup ? 'Create your account' : 'Welcome back';
  $('#authDescription').textContent = signup ? 'Save your explorations and return to the networks you have been studying.' : 'Pick up where your curiosity left off. Your market network is waiting.';
  $('#authSubmit').textContent = signup ? 'Create account' : 'Log in';
  $('#authSwitch').innerHTML = signup ? 'Already have an account? <button type="button" data-view="login">Log in</button>' : 'New to MarketMesh? <button type="button" data-view="signup">Create an account</button>';
  $('#nameField').classList.toggle('hidden', !signup);
  $('#confirmField').classList.toggle('hidden', !signup);
  $('#passwordInput').autocomplete = signup ? 'new-password' : 'current-password';
  $('#authError').classList.add('hidden');
}

function updateUser(user) {
  state.user = user;
  $('#guestActions').classList.toggle('hidden', !!user);
  $('#userActions').classList.toggle('hidden', !user);
  $('#userName').textContent = user?.name || '';
  $('#analyzerUserName').textContent = user ? `Hi, ${user.name.split(' ')[0]}` : '';
}

async function submitAuth(event) {
  event.preventDefault();
  const signup = state.authMode === 'signup';
  const password = $('#passwordInput').value;
  if (signup && password !== $('#confirmInput').value) {
    $('#authError').textContent = 'Those passwords do not match.';
    $('#authError').classList.remove('hidden'); return;
  }
  const button = $('#authSubmit');
  button.disabled = true; button.textContent = signup ? 'Creating account…' : 'Logging in…';
  try {
    const result = await api(`/api/auth/${signup ? 'signup' : 'login'}`, {
      name: $('#nameInput').value, email: $('#emailInput').value, password
    });
    updateUser(result.user);
    $('#authForm').reset();
    if (state.queuedAnalyzer) { state.queuedAnalyzer = false; showView('analyzer'); }
    else showView('home');
    toast(signup ? 'Your profile is ready.' : `Welcome back, ${result.user.name.split(' ')[0]}.`);
  } catch (error) {
    $('#authError').textContent = error.message;
    $('#authError').classList.remove('hidden');
  } finally { button.disabled = false; button.textContent = signup ? 'Create account' : 'Log in'; }
}

function openAnalyzer() {
  if (!state.user) { state.queuedAnalyzer = true; state.authMode = 'login'; showView('auth'); return; }
  showView('analyzer');
}

function toast(message) {
  const element = $('#toast'); element.textContent = message; element.classList.remove('hidden');
  clearTimeout(toast.timer); toast.timer = setTimeout(() => element.classList.add('hidden'), 2600);
}

async function logout() {
  try { await api('/api/auth/logout', {}); } catch {}
  updateUser(null); state.queuedAnalyzer = false; showView('home'); toast('You have logged out.');
}

async function loadDatasetOptions() {
  const result = await api('/api/datasets'); state.datasets = result.datasets;
  populateStocks();
}

function populateStocks() {
  const list = state.datasets?.[$('#datasetSelect').value] || [];
  $('#stocksSelect').innerHTML = list.map(symbol => `<option value="${safe(symbol)}" selected>${safe(symbol)}</option>`).join('');
  $('#currentDatasetLabel').textContent = $('#datasetSelect').value === 'extended' ? 'EXTENDED HISTORY' : 'CLASSROOM SAMPLE';
}

async function initializeAnalyzer() {
  if (!state.datasets) {
    try { await loadDatasetOptions(); }
    catch (error) { showError(error.message); return; }
  }
  if (!state.data) await buildGraph();
}

function selectedStocks() { return Array.from($('#stocksSelect').selectedOptions).map(o => o.value); }
async function buildGraph() {
  const button = $('#buildButton'); button.disabled = true; button.innerHTML = '<span class="loader"></span> Building…';
  $('#analysisError').classList.add('hidden'); $('#loadingState').classList.remove('hidden');
  try {
    const data = await api('/api/analyze', {
      dataset: $('#datasetSelect').value, stocks: selectedStocks(), start: $('#startDate').value,
      end: $('#endDate').value, threshold: Number($('#threshold').value), includeNegative: $('#negativeToggle').checked
    });
    state.data = data; renderAnalysis(data);
  } catch (error) { showError(error.message); }
  finally { $('#loadingState').classList.add('hidden'); button.disabled = false; button.innerHTML = 'Build network <span>→</span>'; }
}

function showError(message) { $('#analysisError').textContent = message; $('#analysisError').classList.remove('hidden'); }

function renderGraph(data) {
  const host = $('#networkGraph'), width = Math.max(host.clientWidth, 360), height = host.clientHeight || 360;
  const cx = width/2, cy = height/2, rx = Math.max(65, width*.36), ry = Math.max(58, height*.35);
  const nodes = data.stocks.map((name, i) => {
    const angle = -Math.PI/2 + i * Math.PI*2/data.stocks.length;
    return {name, x:cx+Math.cos(angle)*rx, y:cy+Math.sin(angle)*ry};
  });
  const byName = Object.fromEntries(nodes.map(n => [n.name,n]));
  const edges = data.pairs.map(edge => {
    const a=byName[edge.source], b=byName[edge.target];
    return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${edge.weight<0?'#e6b0a6':'#b3d0ff'}" stroke-opacity="${Math.min(.84,.32+Math.abs(edge.weight)*.55)}" stroke-width="${1+Math.abs(edge.weight)*1.5}"/>`;
  }).join('');
  const componentLookup = {}; data.components.forEach((group,i)=>group.forEach(n=>componentLookup[n]=i+1));
  const circles = nodes.map(n => {
    const degree=data.degrees.find(d=>d.stock===n.name)?.degree || 0;
    return `<g><circle cx="${n.x}" cy="${n.y}" r="${Math.min(22,13+degree)}" fill="#ead9b4" stroke="#fff8e9" stroke-width="2"/><text x="${n.x}" y="${n.y+35}" text-anchor="middle" fill="#f8f5ec" font-family="DM Sans, sans-serif" font-size="${Math.max(9,Math.min(12,160/data.stocks.length))}" font-weight="600">${safe(n.name)}</text><title>${safe(n.name)} · degree ${degree} · component ${componentLookup[n.name]}</title></g>`;
  }).join('');
  host.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Relationship network with ${data.vertices} companies and ${data.edges} connections">${edges}${circles}</svg>`;
}

function renderAnalysis(data) {
  renderGraph(data);
  $('#graphCaption').textContent = `${data.vertices} companies · ${data.edges} qualifying relationships · ${data.observations.toLocaleString()} return observations · ${data.dates[0]} to ${data.dates[1]}`;
  $('#metricGrid').innerHTML = [
    ['Vertices',data.vertices],['Edges',data.edges],['Components',data.components.length],['Cycle basis',data.cycles.length]
  ].map(([label,value])=>`<div class="metric"><strong>${safe(value)}</strong><span>${label}</span></div>`).join('');
  $('#correlationTable').innerHTML = `<thead><tr><th>Company</th>${data.stocks.map(s=>`<th>${safe(s)}</th>`).join('')}</tr></thead><tbody>${data.correlations.map(row=>`<tr><td>${safe(row.stock)}</td>${data.stocks.map(s=>`<td>${row[s]===undefined?'—':Number(row[s]).toFixed(2)}</td>`).join('')}</tr>`).join('')}</tbody>`;
  const maxDegree=Math.max(1,...data.degrees.map(d=>d.degree));
  $('#degreeList').innerHTML=data.degrees.map(d=>`<div class="degree-row"><span class="degree-name">${safe(d.stock)}</span><span class="degree-bar" style="width:${Math.max(2,d.degree/maxDegree*52)}%"></span><span class="degree-count">${d.degree}</span></div>`).join('');
  $('#componentList').innerHTML=data.components.map((group,i)=>`<div class="component-row"><strong>Group ${i+1} · ${group.length} ${group.length===1?'company':'companies'}</strong><br>${group.map(s=>safe(s)).join(' · ')}</div>`).join('') || '<div class="component-row">No companies selected.</div>';
  $('#pathSummary').innerHTML=`<p class="summary-copy">A breadth-first traversal from <strong>${safe(data.stocks[0])}</strong> visits: ${data.bfs.map(s=>safe(s)).join(' → ') || 'none'}.</p><p class="summary-copy">Shortest path between ${safe(data.stocks[0])} and ${safe(data.stocks[1])}: <strong>${data.shortestPath ? data.shortestPath.map(s=>safe(s)).join(' → ') : 'no path in this graph'}</strong>.</p><p class="summary-copy">Cycle basis: <strong>${data.cycles.length}</strong> · Euler path: <strong>${data.euler.path?'Yes':'No'}</strong> · Euler circuit: <strong>${data.euler.circuit?'Yes':'No'}</strong> · Tree: <strong>${data.tree?'Yes':'No'}</strong></p>`;
}

document.addEventListener('click', event => {
  const viewButton=event.target.closest('[data-view]');
  if (viewButton) {
    event.preventDefault(); const requested=viewButton.dataset.view;
    if(requested==='login'||requested==='signup'){state.authMode=requested;state.queuedAnalyzer=false;showView('auth');}
    else if(requested==='analyzer') openAnalyzer();
    else showView('home');
    return;
  }
  const tab=event.target.closest('[data-tab]');
  if(tab){document.querySelectorAll('[data-tab]').forEach(t=>t.classList.toggle('active',t===tab));document.querySelectorAll('.tab-content').forEach(p=>p.classList.add('hidden'));$(`#${tab.dataset.tab}Tab`).classList.remove('hidden');}
});

$('#authForm').addEventListener('submit', submitAuth);
$('#openAnalyzer').addEventListener('click', openAnalyzer);
$('#openAnalyzerBottom').addEventListener('click', openAnalyzer);
$('#logoutButton').addEventListener('click', logout); $('#analyzerLogout').addEventListener('click', logout);
$('#buildButton').addEventListener('click', buildGraph);
$('#datasetSelect').addEventListener('change',()=>{populateStocks();state.data=null;});
$('#threshold').addEventListener('input',()=>$('#thresholdValue').textContent=Number($('#threshold').value).toFixed(2));
window.addEventListener('resize',()=>{if(state.view==='analyzer'&&state.data)renderGraph(state.data);});

(async function boot(){
  try { const result=await api('/api/auth/me');updateUser(result.user); }
  catch { updateUser(null); }
  const hash=window.location.hash.slice(1);
  if(hash==='signup'||hash==='login'){state.authMode=hash;showView('auth');} else showView('home');
})();
