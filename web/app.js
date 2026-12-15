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
  $('#adjacencyMatrix').innerHTML=table(['',...data.stocks],data.adjacency.map((row,i)=>[data.stocks[i],...row]));
  $('#incidenceMatrix').innerHTML=data.edgeLabels.length?table(['',...data.edgeLabels],data.incidence.map((row,i)=>[data.stocks[i],...row])):'<p class="feature-copy">This graph has no edges, so the incidence matrix has no columns.</p>';
  const options = data.stocks.map(s => `<option value="${safe(s)}">${safe(s)}</option>`).join('');
  ['walkSource','walkTarget','stateStock'].forEach(id => { const el = document.getElementById(id); if (el) el.innerHTML = options; });
  if (data.stocks.length > 1) { $('#walkSource').selectedIndex = 0; $('#walkTarget').selectedIndex = 1; }
  renderPortfolioWeights(data.stocks);
  refreshStressOptions();
}

function renderPortfolioWeights(stocks) {
  const host = $('#portfolioWeights');
  if (!host) return;
  const previous = Object.fromEntries(Array.from(host.querySelectorAll('[data-portfolio-stock]'), input => [input.dataset.portfolioStock, input.value]));
  host.innerHTML = stocks.map(symbol => `<label class="portfolio-weight"><span>${safe(symbol)}</span><input data-portfolio-stock="${safe(symbol)}" type="number" min="0" max="100" step="1" value="${safe(previous[symbol] ?? 1)}" aria-label="Weight for ${safe(symbol)}"></label>`).join('');
}

function portfolioMetric(value, percent = false) {
  if (value == null || !Number.isFinite(Number(value))) return '—';
  return percent ? `${(Number(value) * 100).toFixed(2)}%` : Number(value).toFixed(2);
}

function renderPortfolioResult(r) {
  const metrics = [
    ['Cumulative return', 'cumulativeReturn', true], ['Annualized return', 'annualizedReturn', true],
    ['Annualized volatility', 'annualizedVolatility', true], ['Maximum drawdown', 'maximumDrawdown', true],
    ['Sharpe ratio', 'sharpe', false], ['Sortino ratio', 'sortino', false],
    ['Daily VaR (95%)', 'dailyVaR95', true], ['Daily CVaR (95%)', 'dailyCVaR95', true]
  ];
  const rows = metrics.map(([label, key, percent]) => [label, portfolioMetric(r.portfolio[key], percent), portfolioMetric(r.equalWeight[key], percent)]);
  return `<div class="portfolio-result-head"><div class="result-highlight">${r.observations.toLocaleString()} daily returns</div><p class="feature-copy">${safe(r.dates[0])} to ${safe(r.dates[1])} · weights normalized to 100%</p></div>${table(['Historical measure','Your allocation','Equal weight'],rows)}<h3 class="portfolio-correlation-heading">Asset return correlations</h3>${table(['Company',...r.stocks],r.assetCorrelations.map(row=>[row.stock,...r.stocks.map(symbol=>row[symbol]==null?'—':Number(row[symbol]).toFixed(2))]))}<p class="feature-warning">${safe(r.warning)}</p>`;
}

function currentPayload() {
  return { dataset: $('#datasetSelect').value, stocks: selectedStocks(), start: $('#startDate').value,
    end: $('#endDate').value, threshold: Number($('#threshold').value), includeNegative: $('#negativeToggle').checked };
}

async function featureRequest(path, extra, outputId, render) {
  const output = document.getElementById(outputId);
  output.innerHTML = '<span class="feature-loading">Calculating…</span>';
  try { const result = await api(path, { ...currentPayload(), ...extra }); output.innerHTML = render(result); }
  catch (error) { output.innerHTML = `<p class="feature-error">${safe(error.message)}</p>`; }
}

function refreshStressOptions() {
  if (!state.data) return;
  const mode = $('#stressMode').value, select = $('#stressSubject');
  select.innerHTML = mode === 'vertex'
    ? state.data.stocks.map(name => `<option value="${safe(name)}">${safe(name)}</option>`).join('')
    : state.data.pairs.map(edge => { const pair = `${edge.source}\u0000${edge.target}`; return `<option value="${safe(pair)}">${safe(edge.source)} — ${safe(edge.target)}</option>`; }).join('');
}

function table(headers, rows) {
  return `<div class="feature-table-wrap"><table class="feature-table"><thead><tr>${headers.map(h => `<th>${safe(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${safe(cell)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function graphPattern(shape, nodes) {
  const pairs = [], add = (i,j) => pairs.push([nodes[i], nodes[j]]);
  if (shape === 'complete') { for(let i=0;i<nodes.length;i++) for(let j=i+1;j<nodes.length;j++) add(i,j); }
  if (shape === 'path' || shape === 'cycle') { for(let i=0;i<nodes.length-1;i++) add(i,i+1); if(shape==='cycle') add(nodes.length-1,0); }
  if (shape === 'star') for(let i=1;i<nodes.length;i++) add(0,i);
  if (shape === 'bipartite') { const split=Math.floor(nodes.length/2); for(let i=0;i<split;i++) for(let j=split;j<nodes.length;j++) add(i,j); }
  return pairs;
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

$('#runThresholdSweep').addEventListener('click',()=>featureRequest('/api/threshold-sweep',{},'thresholdOutput',r=>table(['τ','Edges','Components','Largest group'],r.thresholds.map(x=>[x.threshold,x.edges,x.components,x.largestComponent]))));
$('#runRolling').addEventListener('click',()=>featureRequest('/api/rolling-windows',{window:Number($('#rollingWindow').value),step:Number($('#rollingStep').value)},'rollingOutput',r=>r.windows.length?table(['Window','Edges','Components','Largest'],r.windows.map(x=>[`${x.start} – ${x.end}`,x.edges,x.components,x.largestComponent])):'<p class="feature-copy">No complete windows in this date range.</p>'));
$('#runUncertainty').addEventListener('click',()=>featureRequest('/api/edge-uncertainty',{replicates:Number($('#bootstrapReplicates').value),blockLength:Number($('#bootstrapBlock').value)},'uncertaintyOutput',r=>`${table(['Pair','r','Lower','Upper','Threshold status'],r.rows.map(x=>[`${x['Company A']} — ${x['Company B']}`,x.Correlation==null?'—':Number(x.Correlation).toFixed(3),x['Lower bound']==null?'—':Number(x['Lower bound']).toFixed(3),x['Upper bound']==null?'—':Number(x['Upper bound']).toFixed(3),x.Status]))}<p class="feature-warning">${safe(r.warning)} · ${r.replicates} replicates · block ${r.blockLength} · certain edges ${r.certainEdges}, possible ${r.possibleEdges}</p>`));
$('#stressMode').addEventListener('change',refreshStressOptions);
$('#runStress').addEventListener('click',()=>{const mode=$('#stressMode').value, raw=$('#stressSubject').value, subject=mode==='edge'?raw.split('\u0000'):raw; featureRequest('/api/stress-test',{mode,subject},'stressOutput',r=>{const beforeNodes=state.data.vertices,afterNodes=beforeNodes-(mode==='vertex'?1:0);return `<div class="stress-results"><div><strong>Before</strong><p>${beforeNodes} vertices · ${r.before.edges} edges · ${r.before.components} components · largest ${r.before.largest_component}</p></div><div><strong>After removal</strong><p>${afterNodes} vertices · ${r.after.edges} edges · ${r.after.components} components · largest ${r.after.largest_component}</p></div></div>`})});
$('#runBound').addEventListener('click',()=>featureRequest('/api/path-bound',{threshold:Number($('#boundThreshold').value),length:Number($('#boundLength').value)},'boundOutput',r=>`<div class="result-highlight">Endpoint correlation ≥ <strong>${r.endpointLowerBound.toFixed(4)}</strong></div><p class="feature-copy">Each path edge ≥ ${r.threshold.toFixed(2)} · ${r.length} edges · edge angle ${r.edgeAngleDegrees.toFixed(1)}°</p><p class="feature-copy">${r.guaranteedAtThreshold?'The bound also reaches the selected edge threshold.':'The bound does not guarantee an edge at the same threshold.'}</p>`));
$('#runFeasibility').addEventListener('click',()=>{const n=Number($('#feasibleVertices').value), nodes=Array.from({length:n},(_,i)=>`v${i+1}`), edges=graphPattern($('#feasibleShape').value,nodes); featureRequest('/api/graph-feasibility',{nodes,edges,threshold:Number($('#feasibleThreshold').value)},'feasibilityOutput',r=>{if(!r.matrix)return `<p class="feature-error">${safe(r.message||r.status)}</p>`;return `<div class="result-highlight">${safe(r.status)} · margin ${Number(r.margin).toFixed(4)}</div>${table(['PSD witness · residual '+Number(r.residual).toExponential(1),...r.nodes],r.matrix.map((row,i)=>[r.nodes[i],...row.map(v=>Number(v).toFixed(3))]))}<p class="feature-warning">${safe(r.interpretation)}</p>`})});
$('#runWalks').addEventListener('click',()=>featureRequest('/api/walks',{source:$('#walkSource').value,target:$('#walkTarget').value,maxLength:Number($('#walkLength').value)},'walkOutput',r=>`<div class="result-highlight">${safe(r.source)} → ${safe(r.target)}</div>${table(['Length k','Walks'],r.counts.map((count,k)=>[k,count]))}<p class="feature-copy">Finite polynomial: ${safe(r.polynomial)}</p><p class="feature-warning">${safe(r.note)}</p>`));
$('#runStates').addEventListener('click',()=>featureRequest('/api/return-states',{stock:$('#stateStock').value,neutralBand:Number($('#neutralBand').value)/100},'stateOutput',r=>`${table(['From / to','Up','Down','Flat'],r.labels.map(a=>[a,...r.labels.map(b=>r.counts[a][b])]))}<p class="feature-copy">Longest run ${r.longestRun?`${r.longestRun.state} × ${r.longestRun.length}`:'—'} · ${r.observations} returns</p><p class="feature-warning">${safe(r.warning)}</p>`));
$('#runRecurrence').addEventListener('click',()=>featureRequest('/api/math',{kind:'recurrence',order:Number($('#recurrenceOrder').value),c1:Number($('#recurrenceC1').value),c2:Number($('#recurrenceC2').value),constant:Number($('#recurrenceConstant').value),a0:Number($('#recurrenceA0').value),a1:Number($('#recurrenceA1').value),terms:Number($('#recurrenceTerms').value)},'recurrenceOutput',r=>`<div class="result-highlight">${safe(r.equation)}</div><p class="feature-copy">${r.homogeneous?'Homogeneous':'Non-homogeneous'} · order ${r.order}</p><p class="feature-sequence">${r.sequence.map(safe).join(', ')}</p>`));
$('#runModular').addEventListener('click',()=>{const kind=$('#modularKind').value,payload={kind,a:Number($('#modularA').value),b:Number($('#modularB').value),exponent:Number($('#modularExponent').value),modulus:Number($('#modularModulus').value)};if(kind==='crt'){payload.residues=$('#crtResidues').value.split(',').map(Number);payload.moduli=$('#crtModuli').value.split(',').map(Number)}featureRequest('/api/math',payload,'modularOutput',r=>kind==='crt'?`<div class="result-highlight">x ≡ ${r.solution} (mod ${r.modulus})</div>${table(['Residue','Modulus','Partial product','Inverse'],r.details.map(d=>[d.residue,d.modulus,d.partial,d.inverse]))}`:`<pre class="math-result">${safe(JSON.stringify(r,null,2))}</pre>`)});

$('#runPortfolio').addEventListener('click',()=>{
  const inputs=Array.from(document.querySelectorAll('[data-portfolio-stock]'));
  if(inputs.length>15){$('#portfolioOutput').innerHTML='<p class="feature-error">Choose 15 or fewer companies in the analyzer controls to compare a portfolio.</p>';return;}
  const weights=Object.fromEntries(inputs.map(input=>[input.dataset.portfolioStock,Number(input.value)]));
  featureRequest('/api/portfolio-analysis',{weights,riskFreeRate:Number($('#portfolioRiskFree').value)/100},'portfolioOutput',renderPortfolioResult);
});

(async function boot(){
  try { const result=await api('/api/auth/me');updateUser(result.user); }
  catch { updateUser(null); }
  const hash=window.location.hash.slice(1);
  if(hash==='signup'||hash==='login'){state.authMode=hash;showView('auth');} else showView('home');
})();
