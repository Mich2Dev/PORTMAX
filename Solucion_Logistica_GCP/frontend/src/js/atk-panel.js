/* ==============================================================================
   ARCHIVO: atk-panel.js — LÓGICA DEL PANEL ATK TOWER PORT-MAS v3.0
   CONTIENE: TACÓMETRO DE AUTONOMÍA, MULTA POR ZONA Y POR BARCO,
   AHORRO ARHIA, TABLA DE RIESGO CLICKEABLE Y FEED DE GOBERNANZA
   ============================================================================== */

const ATK_API = '/api/vessels';

let atkPanelOpen     = false;
let atkAutonomyLevel = 2;
let atkDnDCurrent    = 0;
let atkDnDTarget     = 0;
let atkVessels       = [];
let atkAuditVessel   = null;

// Stats de zona — se preservan aunque haya auditoría activa
let atkZoneStats = { total: 0, avg: 0, high: 0, dndTotal: 0 };

const ATK_AUTONOMY_MAP = {
    1: { label: 'MONITOR (L1)',    color: 'var(--accent-red)',   needle: -70 },
    2: { label: 'RECOMMEND (L2)', color: '#f59e0b',             needle: -25 },
    3: { label: 'DELEGATE (L3)',  color: 'var(--accent-cyan)',  needle: 25  },
    4: { label: 'AUTONOMOUS (L4)',color: 'var(--accent-green)', needle: 70  },
};

function toggleAtkPanel() {
    atkPanelOpen = !atkPanelOpen;
    document.getElementById('atk-panel').classList.toggle('open', atkPanelOpen);
    document.getElementById('btn-atk-panel').classList.toggle('active', atkPanelOpen);
    if (atkPanelOpen) fetchAtkData();
}

async function loadAutonomyLevel() {
    try {
        var res  = await fetch('/api/autonomy');
        var data = await res.json();
        updateAtkAutonomy(data.level || 2);
        for (var i = 1; i <= 4; i++) {
            var btn = document.getElementById('atk-lvl-btn-' + i);
            if (btn) btn.classList.toggle('active', i === data.level);
        }
    } catch (e) { /* backend no disponible aún */ }
}

async function fetchAtkData() {
    if (typeof allVessels !== 'undefined' && allVessels.length > 0) {
        var filtered = allVessels;
        if (typeof activePortFilter !== 'undefined' && activePortFilter && typeof isInsidePentagon === 'function') {
            var parts = activePortFilter.split(':');
            var port  = WORLD_PORTS[parts[0]]?.ports[parts[1]];
            if (port) filtered = allVessels.filter(function(v) { return isInsidePentagon(v.lon, v.lat, port.pentagon); });
        }
        processAtkData(filtered);
        return;
    }
    try {
        var res = await fetch(ATK_API);
        processAtkData(await res.json());
    } catch (e) {
        addAtkFeedItem({ type: 'deny', msg: 'Error conectando al backend: ' + e.message, ts: atkNow() });
    }
}

function updateAtkContext(label, badge, isAudit) {
    var val = document.getElementById('atk-context-value');
    var bdg = document.getElementById('atk-context-badge');
    if (val) val.textContent = label;
    if (bdg) { bdg.textContent = badge; bdg.className = 'atk-context-badge' + (isAudit ? ' audit' : ''); }
}

function processAtkData(vessels) {
    if (!vessels || !vessels.length) return;
    atkVessels = vessels;

    var highRisk = vessels.filter(function(v) { return v.status === 'RED'; });
    var totalVar = vessels.reduce(function(s, v) { return s + (v.dnd_daily_potential || 0); }, 0);
    var avgVar   = totalVar / vessels.length;

    // Guardar stats de zona para que la auditoría no los pise
    atkZoneStats = { total: vessels.length, avg: avgVar, high: highRisk.length, dndTotal: totalVar };

    var zoneName = (typeof activePortFilter !== 'undefined' && activePortFilter)
        ? activePortFilter.split(':')[1] || 'ZONA' : 'GLOBAL';

    if (!atkAuditVessel) {
        updateAtkContext(vessels.length + ' barcos en zona ' + zoneName, 'ZONA');
    }

    // Zona total — siempre se actualiza
    animateAtkVar(atkDnDCurrent, totalVar, 1200);
    atkDnDTarget = totalVar * 30;

    var subEl = document.getElementById('atk-var-sub');
    if (subEl && !atkAuditVessel) subEl.textContent = highRisk.length + ' barcos con riesgo de multa — zona ' + zoneName;

    // Stats de zona — siempre reflejan la zona completa
    var el = document.getElementById('atk-stat-tracked'); if (el) el.textContent = vessels.length.toLocaleString();
    el = document.getElementById('atk-stat-avg');         if (el) el.textContent = '$' + Math.round(avgVar).toLocaleString();
    el = document.getElementById('atk-stat-high');        if (el) el.textContent = highRisk.length;

    // Barco seleccionado — opaco si no hay ninguno
    var block = document.getElementById('atk-vessel-dnd-block');
    if (block && !atkAuditVessel) block.style.opacity = '0.3';

    // Ocultar ahorro si no hay auditoría
    var savingsBlock = document.getElementById('atk-savings-block');
    if (savingsBlock && !atkAuditVessel) savingsBlock.style.display = 'none';

    if (!atkAuditVessel) {
        var subjectEl = document.getElementById('atk-tach-subject');
        if (subjectEl) subjectEl.textContent = vessels.length + ' barcos en zona — sin auditoría activa';
    }

    renderAtkTable(vessels);

    addAtkFeedItem({
        type: highRisk.length > vessels.length * 0.5 ? 'escalate' : 'permit',
        msg: 'Zona ' + zoneName + ': ' + vessels.length + ' barcos | ' + highRisk.length + ' riesgo alto | DnD $' + Math.round(totalVar).toLocaleString() + '/día',
        ts: atkNow()
    }, true);
}

function processAtkAuditVessel(vessel, auditResult) {
    atkAuditVessel = vessel;
    updateAtkContext(vessel.name + ' — ' + (vessel.port_node || 'GLOBAL'), 'AUDITORÍA', true);

    var risk     = parseFloat(auditResult.risk_score || 0);
    var savings  = parseFloat(auditResult.financial_savings || 0);
    var dndDaily = parseFloat(vessel.dnd_daily_potential || vessel.dnd_daily || 0);

    // ── Barco específico (columna derecha, bloque inferior) ──
    var vesselDndEl    = document.getElementById('atk-vessel-dnd-value');
    var vesselDndLabel = document.getElementById('atk-vessel-dnd-label');
    var vesselDndBlock = document.getElementById('atk-vessel-dnd-block');
    if (vesselDndEl)    vesselDndEl.textContent    = '$' + Math.round(dndDaily).toLocaleString();
    if (vesselDndLabel) vesselDndLabel.textContent = vessel.name;
    if (vesselDndBlock) vesselDndBlock.style.opacity = '1';

    // ── Ahorro ARHIA ──
    var savingsBlock = document.getElementById('atk-savings-block');
    var savingsVal   = document.getElementById('atk-savings-value');
    var savingsPct   = document.getElementById('atk-savings-pct');
    var savingsSub   = document.getElementById('atk-savings-sub');
    if (savingsBlock) savingsBlock.style.display = 'block';
    if (savingsVal)   savingsVal.textContent = '$' + Math.round(savings).toLocaleString();
    if (savingsPct)   savingsPct.textContent = '(' + (dndDaily > 0 ? Math.round((savings / dndDaily) * 100) : 25) + '% mitigación)';
    if (savingsSub)   savingsSub.textContent = 'Agente CFO — ' + vessel.name + ' | Riesgo: ' + (risk * 100).toFixed(0) + '%';

    // ── Tacómetro según riesgo del barco ──
    var level = 4;
    if (risk > 0.7)      level = 1;
    else if (risk > 0.5) level = 2;
    else if (risk > 0.3) level = 3;
    updateAtkAutonomy(level);

    // ── Stats de zona: NO tocar — se preservan de processAtkData ──
    // Solo actualizar el subject del tacómetro
    var subjectEl = document.getElementById('atk-tach-subject');
    if (subjectEl) subjectEl.textContent = vessel.name + ' — Riesgo: ' + (risk * 100).toFixed(0) + '%';

    // ── Tabla: mostrar barco auditado + ahorro ──
    var tbody = document.getElementById('atk-tbody');
    if (tbody) {
        var sc         = vessel.status === 'RED' ? 'high' : 'low';
        var dndStr     = '$' + Math.round(dndDaily).toLocaleString();
        var savingsStr = '$' + Math.round(savings).toLocaleString();
        tbody.innerHTML =
            '<tr>' +
            '<td style="color:#f8fafc;font-weight:700">' + vessel.name + '</td>' +
            '<td style="color:#64748b">' + (vessel.port_node || 'GLOBAL') + '</td>' +
            '<td class="' + (parseFloat(vessel.speed || 0) < 0.5 ? 'atk-danger' : '') + '">' + parseFloat(vessel.speed || 0).toFixed(1) + ' kn</td>' +
            '<td style="font-weight:700;color:#f8fafc">' + dndStr + '</td>' +
            '<td><span class="atk-risk-tag ' + sc + '">' + (vessel.status === 'RED' ? 'High Risk' : 'Monitor') + '</span></td>' +
            '</tr>' +
            '<tr style="background:rgba(0,255,153,0.03)">' +
            '<td colspan="3" style="color:#475569;font-size:0.65rem">Ahorro ARHIA proyectado</td>' +
            '<td style="color:var(--accent-green);font-weight:800">' + savingsStr + '</td>' +
            '<td><span class="atk-risk-tag low">MITIGADO</span></td>' +
            '</tr>';
    }

    addAtkFeedItem({
        type: 'permit',
        msg: 'AUDITORÍA: ' + vessel.name + ' | Multa: $' + Math.round(dndDaily).toLocaleString() + '/día | Ahorro ARHIA: $' + Math.round(savings).toLocaleString(),
        ts: atkNow()
    }, true);
}

function updateAtkAutonomy(level) {
    atkAutonomyLevel = level;
    var cfg = ATK_AUTONOMY_MAP[level];

    var modeEl = document.getElementById('atk-autonomy-mode');
    if (modeEl) { modeEl.textContent = cfg.label; modeEl.style.color = cfg.color; }

    for (var i = 1; i <= 4; i++) {
        var dot = document.getElementById('atk-dot-' + i);
        if (dot) dot.style.background = i <= level ? cfg.color : '#1e293b';
    }

    var needle = document.getElementById('atk-needle');
    if (needle) { needle.style.transform = 'rotate(' + cfg.needle + 'deg)'; needle.style.transformOrigin = '100px 145px'; }

    var glow = document.getElementById('atk-glow');
    if (glow) { glow.style.background = 'radial-gradient(ellipse at bottom, ' + cfg.color + ', transparent 70%)'; glow.style.opacity = level === 1 ? '0.35' : '0.12'; }

    for (var j = 1; j <= 4; j++) {
        var arc = document.getElementById('atk-arc-l' + j);
        if (arc) arc.style.opacity = j === level ? '1' : '0.2';
    }

    var banner = document.getElementById('atk-crisis-banner');
    if (banner) banner.classList.toggle('visible', level === 1);

    updateAtkNarrative(level);
}

function updateAtkNarrative(level) {
    var el = document.getElementById('atk-narrative');
    if (!el) return;
    var amount    = '$' + Math.floor(atkDnDTarget).toLocaleString();
    var highCount = atkVessels.filter(function(v) { return v.status === 'RED'; }).length;
    var total     = atkVessels.length;
    var vName     = atkAuditVessel ? atkAuditVessel.name : null;
    var texts = {
        4: '<strong>Vuelo Autónomo</strong>: Riesgo nominal. ' + (vName ? vName + ' sin exposición crítica.' : total + ' barcos monitoreados.'),
        3: '<strong>Delegación Activa</strong>: ' + (vName ? vName + ' en tránsito.' : highCount + ' barcos en holding.') + ' DnD mensual: <strong>' + amount + '</strong>.',
        2: '<strong>Atención Recomendada</strong>: ' + (vName || highCount + ' barcos') + ' con riesgo alto. Exposición: <strong>' + amount + '</strong>.',
        1: '<strong>CRISIS DETECTADA</strong>: ' + (vName || highCount + ' barcos') + '. <strong>' + amount + '</strong> en riesgo. <strong>INTERVENCIÓN REQUERIDA</strong>.',
    };
    el.innerHTML = texts[level] || texts[2];
    el.classList.toggle('crisis', level === 1);
}

function renderAtkTable(vessels) {
    var tbody = document.getElementById('atk-tbody');
    if (!tbody) return;
    var top = vessels.slice().sort(function(a, b) { return b.dnd_daily_potential - a.dnd_daily_potential; }).slice(0, 6);
    tbody.innerHTML = top.map(function(v) {
        var sc = v.status === 'RED' ? 'high' : 'low';
        return '<tr style="cursor:pointer" onclick="atkAuditFromTable(' + JSON.stringify(v).replace(/"/g, '&quot;') + ')" title="Click para auditar">' +
            '<td style="color:#f8fafc;font-weight:700">' + v.name + '</td>' +
            '<td style="color:#64748b">' + v.port_node + '</td>' +
            '<td class="' + (v.speed < 0.5 ? 'atk-danger' : '') + '">' + v.speed.toFixed(1) + ' kn</td>' +
            '<td style="font-weight:700;color:#f8fafc">$' + Math.round(v.dnd_daily_potential).toLocaleString() + '</td>' +
            '<td><span class="atk-risk-tag ' + sc + '">' + (sc === 'high' ? 'High Risk' : 'Monitor') + '</span></td>' +
            '</tr>';
    }).join('');
}

function atkAuditFromTable(vessel) {
    if (typeof setVesselForAudit === 'function') {
        setVesselForAudit(vessel);
        if (!agentPanelOpen) toggleAgentsPanel();
        setTimeout(function() { if (typeof runAgentAudit === 'function') runAgentAudit(); }, 300);
    }
}

function addAtkFeedItem(log, instant) {
    var feed = document.getElementById('atk-feed');
    if (!feed) return;
    var item = document.createElement('div');
    item.className = 'atk-feed-item ' + log.type;
    item.innerHTML = '<span class="atk-feed-ts">' + log.ts + ' — ATK</span>' + log.msg;
    feed.prepend(item);
    if (feed.children.length > 12) feed.removeChild(feed.lastChild);
}

function animateAtkVar(from, to, duration) {
    var el = document.getElementById('atk-var-value');
    if (!el) return;
    atkDnDCurrent = to;
    if (duration === 0) {
        el.textContent = '$' + Math.floor(to).toLocaleString();
        return;
    }
    var start = null;
    function step(ts) {
        if (!start) start = ts;
        var p = Math.min((ts - start) / duration, 1);
        el.textContent = '$' + Math.floor(p * (to - from) + from).toLocaleString();
        if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}

function atkNow() {
    var d = new Date();
    return [d.getHours(), d.getMinutes(), d.getSeconds()].map(function(n) { return String(n).padStart(2, '0'); }).join(':');
}

function now() { return atkNow(); }

function initAtkPanel() {
    setInterval(function() {
        if (Math.abs(atkDnDCurrent - atkDnDTarget) > 10) {
            atkDnDCurrent += (atkDnDTarget - atkDnDCurrent) / 10;
            var el = document.getElementById('atk-dnd-value');
            if (el) el.textContent = '$' + Math.floor(atkDnDCurrent).toLocaleString();
        }
    }, 100);

    setInterval(function() { if (atkPanelOpen && !atkAuditVessel) fetchAtkData(); }, 15000);

    updateAtkAutonomy(2);
    updateAtkContext('Zona global — todos los barcos', 'ZONA', false);
    addAtkFeedItem({ type: 'audit', msg: 'ATK Tower inicializado. Esperando datos...', ts: atkNow() });
    loadAutonomyLevel();
}

document.addEventListener('DOMContentLoaded', initAtkPanel);
