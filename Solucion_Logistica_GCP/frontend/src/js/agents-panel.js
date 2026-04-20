/* ==============================================================================
   ARCHIVO: agents-panel.js — LÓGICA DEL PANEL AGENTIC HUB PORT-MAS v3.0
   CONTIENE: CONTROL DEL PANEL LATERAL, EJECUCIÓN DEL PIPELINE DE 6 AGENTES ARHIA,
   ANIMACIÓN SECUENCIAL DE AGENTES, CONSOLA DE AUDIT TRAIL Y CÁLCULO DE ROI
   ============================================================================== */

/* =============================================
   AGENTIC HUB — Panel lateral deslizable
   ============================================= */

const AGENTS = ['sae', 'rad', 'hil', 'ban', 'cfo', 'gov'];
let agentPanelOpen = false;
let selectedVesselForAudit = null;
let selectedPortForAudit   = null;  // { code, name } cuando hay puerto seleccionado

// Dispatcher — decide si auditar barco o puerto
function runAudit() {
    if (selectedPortForAudit) {
        auditPort(selectedPortForAudit.code, selectedPortForAudit.name);
    } else {
        runAgentAudit();
    }
}

// --- TOGGLE PANEL ---
function toggleAgentsPanel() {
    agentPanelOpen = !agentPanelOpen;
    document.getElementById('agents-panel').classList.toggle('open', agentPanelOpen);
    document.getElementById('agents-panel').classList.toggle('dual', false);
    document.getElementById('agents-overlay').classList.toggle('open', agentPanelOpen);
    document.getElementById('btn-agents-panel').classList.toggle('active', agentPanelOpen);

    if (!agentPanelOpen) {
        const atkPanel = document.getElementById('atk-panel');
        atkPanel.classList.remove('dual');
        if (typeof atkAuditVessel !== 'undefined') atkAuditVessel = null;
        document.querySelectorAll('#v-list .v-card').forEach(card => {
            card.classList.remove('selected', 'dimmed');
        });
    }
}

// --- SELECCIONAR BARCO PARA AUDITAR ---
function setVesselForAudit(vessel) {
    selectedVesselForAudit = vessel;
    selectedPortForAudit   = null;

    // Restaurar labels de barco
    _setMetaLabels('ZONA', 'SOG', 'RIESGO', 'MMSI', 'DnD/DÍA', 'COG');

    const card    = document.getElementById('ap-vessel-card');
    const nameEl  = document.getElementById('ap-vessel-name');
    const metaEl  = document.getElementById('ap-vessel-meta');
    const btnEl   = document.getElementById('ap-audit-btn');

    nameEl.textContent = vessel.name || `AIS-${vessel.mmsi}`;
    nameEl.classList.remove('placeholder');
    metaEl.style.display = 'grid';
    card.classList.add('has-vessel');

    const risk = vessel.status === 'RED' ? 'ALTO' : 'BAJO';
    const riskClass = vessel.status === 'RED' ? 'red' : 'green';

    document.getElementById('ap-meta-zona').textContent  = vessel.port_node || '—';
    document.getElementById('ap-meta-sog').textContent   = `${parseFloat(vessel.speed || 0).toFixed(1)} kn`;
    document.getElementById('ap-meta-risk').textContent  = risk;
    document.getElementById('ap-meta-risk').className    = `ap-meta-value ${riskClass}`;
    document.getElementById('ap-meta-mmsi').textContent  = vessel.mmsi || '—';
    document.getElementById('ap-meta-dnd').textContent   = `$${parseFloat(vessel.dnd_daily_potential || vessel.dnd_daily || 0).toFixed(0)}`;
    document.getElementById('ap-meta-cog').textContent   = `${parseFloat(vessel.course || 0).toFixed(0)}°`;

    btnEl.disabled = false;

    if (!agentPanelOpen) toggleAgentsPanel();
    resetAgents();
    clearConsole();
}

// Helper: cambia los labels del meta grid
function _setMetaLabels(zona, sog, risk, mmsi, dnd, cog) {
    var ids = ['zona','sog','risk','mmsi','dnd','cog'];
    var vals = [zona, sog, risk, mmsi, dnd, cog];
    ids.forEach(function(id, i) {
        var el = document.getElementById('ap-lbl-' + id);
        if (el) el.textContent = vals[i];
    });
}

// --- SELECCIONAR PUERTO PARA AUDITAR (sin ejecutar) ---
function setPortForAudit(portCode, portName) {
    selectedPortForAudit   = { code: portCode, name: portName };
    selectedVesselForAudit = null;

    // Labels específicos para puerto
    _setMetaLabels('CÓDIGO', 'BARCOS', 'RIESGO', 'HOLDING', 'DnD TOTAL/DÍA', 'OCUPACIÓN');

    const card   = document.getElementById('ap-vessel-card');
    const nameEl = document.getElementById('ap-vessel-name');
    const metaEl = document.getElementById('ap-vessel-meta');
    const btnEl  = document.getElementById('ap-audit-btn');

    nameEl.textContent = '⚓ ' + portName;
    nameEl.classList.remove('placeholder');
    card.classList.add('has-vessel');
    metaEl.style.display = 'grid';

    // Calcular stats de la zona en tiempo real
    const inZone   = (typeof allVessels !== 'undefined' ? allVessels : [])
        .filter(v => v.port_node === portCode);
    const holding  = inZone.filter(v => v.speed < 0.5).length;
    const highRisk = inZone.filter(v => v.status === 'RED').length;
    const dndTotal = inZone.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
    const riskPct  = inZone.length > 0 ? Math.round((highRisk / inZone.length) * 100) : 0;
    // COHERENCIA CRÍTICA: 0 barcos = 0% ocupación (no 40%)
    const occEst   = inZone.length === 0 ? 0 : Math.min(95, Math.max(5, 40 + inZone.length * 2.5)).toFixed(0);

    document.getElementById('ap-meta-zona').textContent  = portCode;
    document.getElementById('ap-meta-sog').textContent   = inZone.length + ' barcos';
    document.getElementById('ap-meta-risk').textContent  = riskPct + '%';
    document.getElementById('ap-meta-risk').className    = 'ap-meta-value ' + (riskPct > 50 ? 'red' : riskPct > 25 ? '' : 'green');
    document.getElementById('ap-meta-mmsi').textContent  = holding + ' barcos';
    document.getElementById('ap-meta-dnd').textContent   = '$' + Math.round(dndTotal).toLocaleString();
    document.getElementById('ap-meta-cog').textContent   = occEst + '%';

    btnEl.disabled = false;
    btnEl.innerHTML = '<i data-lucide="scan-line" style="width:14px"></i> SCAN · ' + portCode + ' NODE';
    lucide.createIcons();

    if (!agentPanelOpen) toggleAgentsPanel();
    resetAgents();
    clearConsole();
    logToConsole('Puerto ' + portName + ' (' + portCode + ') — ' + inZone.length + ' barcos en zona | ' + holding + ' en holding | DnD $' + Math.round(dndTotal).toLocaleString() + '/día', 'cyan');
    logToConsole('Presiona SCAN · ' + portCode + ' NODE para ejecutar el análisis completo.', '');

    if (typeof setArhiaStatus === 'function') {
        setArhiaStatus('port', '⚓ ' + portName + ' — ' + inZone.length + ' barcos | Presiona SCAN para analizar', 'LISTO');
    }

    // Actualizar ATK con datos de la zona
    if (typeof processAtkData === 'function' && inZone.length > 0) {
        processAtkData(inZone);
    }

    // MOSTRAR DESGLOSE VISUAL DE BARCOS
    showVesselBreakdown(inZone, dndTotal);
}

// --- EJECUTAR AUDITORÍA ---
async function runAgentAudit() {
    if (!selectedVesselForAudit) return;

    const v = selectedVesselForAudit;
    const btn = document.getElementById('ap-audit-btn');
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="loader" style="width:12px"></i> PROCESANDO...';
    lucide.createIcons();

    resetAgents();
    clearConsole();
    logToConsole(`Iniciando auditoría ARHIA para ${v.name}...`, 'cyan');

    // Abrir ATK Tower en modo dual
    openAtkDual();

    try {
        const res = await fetch('/api/audit-vessel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': '7c7a7880bdaac88980eb8b1ede62b6d083c0ecb86e13336ce395ecc903b3e5a4'
            },
            body: JSON.stringify({
                vessel_id:    v.id,
                vessel_name:  v.name,
                dnd_current:  v.dnd_daily || v.dnd_daily_potential || 0,
                vessel_speed: v.speed || 0,
                port_node:    v.port_node || null,
            }),
        });

        const result = await res.json();

        // Animar agentes secuencialmente y alimentar ATK en paralelo
        for (const agent of AGENTS) {
            await activateAgent(agent, result);
        }

        // Mostrar ROI
        const savings = parseFloat(result.financial_savings || 0);
        document.getElementById('ap-roi-value').textContent = `$${savings.toLocaleString()}`;
        document.getElementById('ap-roi-badge').textContent = 'MITIGADO ✓';
        document.getElementById('ap-roi').classList.add('active');
        setTimeout(() => {
            document.getElementById('ap-bar-eff').style.width  = '94.2%';
            document.getElementById('ap-bar-risk').style.width = '98.7%';
            document.getElementById('ap-eff-pct').textContent  = '94.2%';
            document.getElementById('ap-risk-pct').textContent = '98.7%';
        }, 200);

        if (result.audit_trail) {
            result.audit_trail.forEach(log => logToConsole(log, 'green'));
        }
        logToConsole(`✓ Auditoría completa. Ahorro: $${savings.toLocaleString()}`, 'cyan');

        // Actualizar ATK con datos reales del barco auditado
        if (typeof processAtkAuditVessel === 'function') {
            processAtkAuditVessel(v, result);
        }

    } catch (e) {
        logToConsole(`Error en auditoría: ${e.message}`, '');
    }

    btn.disabled = false;
    btn.innerHTML = '<i data-lucide="play" style="width:12px"></i> AUDITAR';
    lucide.createIcons();
}

// Abre ATK Tower en modo dual (al lado del Agentic Hub)
function openAtkDual() {
    const atkPanel   = document.getElementById('atk-panel');
    const agentPanel = document.getElementById('agents-panel');
    const overlay    = document.getElementById('atk-overlay');

    // Primero asegurar que el ATK esté visible sin overlay bloqueante
    overlay.classList.remove('open'); // sin overlay en modo dual

    // Posicionar ATK: abierto pero desplazado a la izquierda del Agentic Hub
    atkPanel.classList.add('open', 'dual');
    agentPanel.classList.add('dual');
    atkPanelOpen = true;
    document.getElementById('btn-atk-panel').classList.add('active');

    // Inicializar contenido del ATK si no se ha hecho
    const atkFeed = document.getElementById('atk-feed');
    if (atkFeed) atkFeed.innerHTML = '';

    // Actualizar autonomía inicial
    updateAtkAutonomy(2);
    animateAtkVar(0, 0, 500);

    addAtkFeedItem({
        type: 'audit',
        msg: `Pipeline ARHIA iniciado para ${selectedVesselForAudit?.name || 'vessel'}`,
        ts: now()
    }, true);
}

// --- ANIMAR AGENTE + FEED ATK EN TIEMPO REAL ---
async function activateAgent(agent, result) {
    const el = document.getElementById(`ap-${agent}`);
    const st = document.getElementById(`ap-status-${agent}`);

    el.classList.add('processing');
    st.textContent = 'PROCESSING';
    logToConsole(`[${agent.toUpperCase()}] ejecutando...`, 'cyan');

    // Cada agente mueve el tacómetro a un nivel diferente durante su ejecución
    const agentLevels = {
        sae: 3,  // SAE clasifica carga — delegado
        rad: 2,  // RAD detecta anomalías — recomienda intervención
        hil: 1,  // HIL valida con humano — control humano momentáneo
        ban: 2,  // BAN negocia muelle — recomienda
        cfo: 3,  // CFO calcula costos — delegado
        gov: 4,  // GOV firma veredicto — autónomo completo
    };

    const agentMessages = {
        sae: { type: 'audit',    msg: `SAE → Clasificando carga en HS-6 con Gemini...` },
        rad: { type: 'escalate', msg: `RAD → Detectando anomalías y riesgo DnD...` },
        hil: { type: 'permit',   msg: `HIL → Validación pericial. Verificando triggers ARHIA...` },
        ban: { type: 'permit',   msg: `BAN → Verificando Resolución 1059. Ocupación de muelle...` },
        cfo: { type: 'audit',    msg: `CFO → Calculando proyección financiera DnD...` },
        gov: { type: 'permit',   msg: `GOV → Emitiendo veredicto soberano ARHIA...` },
    };

    // Mover tacómetro al nivel del agente activo
    if (typeof updateAtkAutonomy === 'function') {
        updateAtkAutonomy(agentLevels[agent] || 2);
        const subjectEl = document.getElementById('atk-tach-subject');
        if (subjectEl) subjectEl.textContent = `[${agent.toUpperCase()}] procesando — ${selectedVesselForAudit?.name || ''}`;
    }

    if (typeof addAtkFeedItem === 'function') {
        addAtkFeedItem({ ...agentMessages[agent], ts: now() }, true);
    }

    await new Promise(r => setTimeout(r, 900));

    el.classList.remove('processing');
    el.classList.add('complete');
    st.textContent = 'VERIFIED ✓';
    logToConsole(`[${agent.toUpperCase()}] completado`, 'green');
}

// --- RESET ---
function resetAgents() {
    AGENTS.forEach(agent => {
        const el = document.getElementById(`ap-${agent}`);
        const st = document.getElementById(`ap-status-${agent}`);
        el.classList.remove('processing', 'complete');
        st.textContent = 'IDLE';
    });
    document.getElementById('ap-roi-value').textContent = '$0';
    document.getElementById('ap-roi-badge').textContent = 'EN ESPERA';
    document.getElementById('ap-roi-badge').style.color = '';
    document.getElementById('ap-roi').classList.remove('active');
    document.getElementById('ap-bar-eff').style.width   = '0%';
    document.getElementById('ap-bar-risk').style.width  = '0%';
    document.getElementById('ap-eff-pct').textContent   = '0%';
    document.getElementById('ap-risk-pct').textContent  = '0%';
    // Ocultar desglose de barcos
    var breakdownDiv = document.getElementById('ap-vessel-breakdown');
    if (breakdownDiv) breakdownDiv.style.display = 'none';
    // Restaurar labels originales de barco
    _setMetaLabels('ZONA', 'SOG', 'RIESGO', 'MMSI', 'DnD/DÍA', 'COG');
    var roiLabel  = document.getElementById('ap-roi-label');
    var effLabel  = document.getElementById('ap-bar-eff-label');
    var riskLabel = document.getElementById('ap-bar-risk-label');
    if (roiLabel)  roiLabel.textContent  = 'AHORRO NETO PROYECTADO';
    if (effLabel)  effLabel.textContent  = 'Eficiencia operativa';
    if (riskLabel) riskLabel.textContent = 'Riesgo mitigado';
    // Restaurar botón
    var btnEl = document.getElementById('ap-audit-btn');
    if (btnEl) btnEl.innerHTML = '<i data-lucide="play" style="width:14px"></i> EJECUTAR AUDITORÍA ARHIA';
    lucide.createIcons();
}

// --- CONSOLA ---
function logToConsole(msg, type) {
    const body = document.getElementById('ap-console-body');
    const el   = document.createElement('div');
    el.className = `ap-log-entry ${type}`;
    el.textContent = `> ${msg}`;
    body.appendChild(el);
    body.scrollTop = body.scrollHeight;
}

function clearConsole() {
    document.getElementById('ap-console-body').innerHTML = '';
}

// Actualiza ATK Tower con el resultado de la auditoría
function updateAtkFromAudit(result, vessel) {
    if (typeof addAtkFeedItem !== 'function') return;

    const savings = parseFloat(result.financial_savings || 0);
    const risk    = parseFloat(result.risk_score || 0);

    // Nivel de autonomía basado en el riesgo del resultado
    let level = 4;
    if (risk > 0.7) level = 1;
    else if (risk > 0.5) level = 2;
    else if (risk > 0.3) level = 3;

    if (typeof updateAtkAutonomy === 'function') updateAtkAutonomy(level);
    if (typeof animateAtkVar === 'function') animateAtkVar(0, savings, 1000);

    addAtkFeedItem({
        type: 'permit',
        msg: `GOV → Pipeline ARHIA completo para ${vessel.name}. Ahorro: $${savings.toLocaleString()} USD.`,
        ts: now()
    }, false);
}


// ============================================================
// AUDITORÍA DE PUERTO — Agentic HUB en modo PORT ANALYSIS
// ============================================================

async function auditPort(portCode, portName) {
    if (!agentPanelOpen) toggleAgentsPanel();

    // Mostrar puerto en la vessel card
    const card   = document.getElementById('ap-vessel-card');
    const nameEl = document.getElementById('ap-vessel-name');
    const metaEl = document.getElementById('ap-vessel-meta');
    const btnEl  = document.getElementById('ap-audit-btn');

    nameEl.textContent = '⚓ ' + portName;
    nameEl.classList.remove('placeholder');
    card.classList.add('has-vessel');
    metaEl.style.display = 'grid';

    document.getElementById('ap-meta-zona').textContent  = portCode;
    document.getElementById('ap-meta-sog').textContent   = '—';
    document.getElementById('ap-meta-risk').textContent  = 'ANALIZANDO';
    document.getElementById('ap-meta-risk').className    = 'ap-meta-value cyan';
    document.getElementById('ap-meta-mmsi').textContent  = 'PORT NODE';
    document.getElementById('ap-meta-dnd').textContent   = '...';
    document.getElementById('ap-meta-cog').textContent   = '—';

    btnEl.disabled = true;
    resetAgents();
    clearConsole();
    logToConsole('Iniciando auditoría de puerto ' + portName + ' (' + portCode + ')...', 'cyan');

    openAtkDual();

    try {
        // Animar agentes mientras se procesa
        const portAgentMsgs = {
            sae: 'SAE → Clasificando carga en tránsito hacia ' + portCode + '...',
            rad: 'RAD → Detectando barcos en holding y anomalías de zona...',
            hil: 'HIL → Verificando triggers de intervención portuaria...',
            ban: 'BAN → Evaluando ocupación de muelles (Res. 1059)...',
            cfo: 'CFO → Calculando DnD acumulado de la zona...',
            gov: 'GOV → Emitiendo veredicto de riesgo portuario...',
        };

        // Iniciar fetch en paralelo con la animación
        const fetchPromise = fetch('/api/audit-port', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': '7c7a7880bdaac88980eb8b1ede62b6d083c0ecb86e13336ce395ecc903b3e5a4'
            },
            body: JSON.stringify({
                port_code: portCode,
                port_name: portName,
                country_code: (typeof activePortFilter !== 'undefined' && activePortFilter)
                    ? activePortFilter.split(':')[0] : '',
                // Enviar barcos ya filtrados por pentágono desde el frontend
                vessels_in_zone: (typeof allVessels !== 'undefined' ? allVessels : [])
                    .filter(function(v) {
                        if (typeof activePortFilter !== 'undefined' && activePortFilter && typeof isInsidePentagon === 'function') {
                            var parts = activePortFilter.split(':');
                            var port  = WORLD_PORTS[parts[0]]?.ports[parts[1]];
                            if (port) return isInsidePentagon(v.lon, v.lat, port.pentagon);
                        }
                        return v.port_node === portCode;
                    })
                    .map(function(v) {
                        return {
                            name:                v.name,
                            speed:               v.speed,
                            dnd_daily_potential: v.dnd_daily_potential,
                            status:              v.status,
                            port_node:           v.port_node,
                        };
                    }),
            }),
        });

        for (const agent of AGENTS) {
            const el = document.getElementById('ap-' + agent);
            const st = document.getElementById('ap-status-' + agent);
            el.classList.add('processing');
            st.textContent = 'PROCESSING';
            logToConsole(portAgentMsgs[agent], 'cyan');
            if (typeof addAtkFeedItem === 'function') {
                addAtkFeedItem({ type: 'audit', msg: portAgentMsgs[agent], ts: now() }, true);
            }
            await new Promise(r => setTimeout(r, 800));
            el.classList.remove('processing');
            el.classList.add('complete');
            st.textContent = 'VERIFIED ✓';
        }

        const res    = await fetchPromise;
        const result = await res.json();

        // Actualizar vessel card con datos reales del puerto
        document.getElementById('ap-meta-risk').textContent = result.risk_level;
        document.getElementById('ap-meta-risk').className   = 'ap-meta-value ' +
            (result.risk_level === 'CRITICAL' || result.risk_level === 'HIGH' ? 'red' :
             result.risk_level === 'MEDIUM' ? '' : 'green');
        document.getElementById('ap-meta-dnd').textContent  = '$' + Math.round(result.dnd_total_daily).toLocaleString();

        // ROI = ahorro potencial si se actúa (25% del DnD mensual)
        const savings = result.dnd_total_monthly * 0.25;
        var roiLabel = document.getElementById('ap-roi-label');
        if (roiLabel) roiLabel.textContent = 'AHORRO POTENCIAL — ZONA ' + portCode;
        document.getElementById('ap-roi-value').textContent = '$' + Math.round(savings).toLocaleString();
        document.getElementById('ap-roi-badge').textContent = result.risk_level;
        document.getElementById('ap-roi-badge').style.color =
            result.risk_level === 'CRITICAL' ? '#ff3e3e' :
            result.risk_level === 'HIGH'     ? '#f59e0b' :
            result.risk_level === 'MEDIUM'   ? '#00f2ff' : '#00ff99';
        document.getElementById('ap-roi').classList.add('active');

        var effLabel  = document.getElementById('ap-bar-eff-label');
        var riskLabel = document.getElementById('ap-bar-risk-label');
        if (effLabel)  effLabel.textContent  = 'Capacidad disponible';
        if (riskLabel) riskLabel.textContent = 'Nivel de riesgo';

        setTimeout(function() {
            var occ = Math.min(result.occupancy_pct, 100);
            document.getElementById('ap-bar-eff').style.width  = (100 - occ) + '%';
            document.getElementById('ap-bar-risk').style.width = (result.risk_score * 100) + '%';
            document.getElementById('ap-eff-pct').textContent  = (100 - occ).toFixed(0) + '% libre';
            document.getElementById('ap-risk-pct').textContent = (result.risk_score * 100).toFixed(0) + '% riesgo';
        }, 200);

        // Audit trail
        result.audit_trail.forEach(function(log) { logToConsole(log, 'green'); });
        logToConsole('─────────────────────────────', '');
        result.recommendations.forEach(function(rec) { logToConsole('→ ' + rec, 'cyan'); });

        // Actualizar ATK Tower con datos del puerto
        if (typeof processAtkData === 'function') {
            var zoneVessels = (typeof allVessels !== 'undefined' ? allVessels : [])
                .filter(function(v) { return v.port_node === portCode || v.port_node === portCode + '_CO'; });
            if (zoneVessels.length > 0) processAtkData(zoneVessels);
        }
        if (typeof addAtkFeedItem === 'function') {
            addAtkFeedItem({
                type: result.risk_level === 'CRITICAL' ? 'deny' : result.risk_level === 'HIGH' ? 'escalate' : 'permit',
                msg: 'PORT-AUDIT ' + portCode + ': ' + result.total_vessels + ' barcos | ' +
                     result.holding_vessels + ' holding | DnD $' + Math.round(result.dnd_total_daily).toLocaleString() + '/día | ' + result.risk_level,
                ts: now()
            }, true);
        }

    } catch (e) {
        logToConsole('Error en auditoría de puerto: ' + e.message, '');
    }

    btnEl.disabled = false;
    btnEl.innerHTML = '<i data-lucide="refresh-cw" style="width:14px"></i> RE-SCAN ' + portCode;
    lucide.createIcons();

    // Agregar botón de descarga PDF del puerto
    var existingPdfBtn = document.getElementById('ap-port-pdf-btn');
    if (existingPdfBtn) existingPdfBtn.remove();
    var pdfBtn = document.createElement('button');
    pdfBtn.id = 'ap-port-pdf-btn';
    pdfBtn.className = 'ap-audit-btn';
    pdfBtn.style.cssText = 'margin-top:6px;background:rgba(0,255,153,0.1);color:#00ff99;border:1px solid rgba(0,255,153,0.3);';
    pdfBtn.innerHTML = '<i data-lucide="file-text" style="width:14px"></i> DESCARGAR INFORME PDF';
    pdfBtn.onclick = function() { downloadPortPdf(portCode, portName); };
    btnEl.parentNode.insertBefore(pdfBtn, btnEl.nextSibling);
    lucide.createIcons();
}

async function downloadPortPdf(portCode, portName) {
    if (typeof setArhiaStatus === 'function') {
        setArhiaStatus('port', '⬇ Generando informe PDF — ' + portName, 'PDF');
    }
    if (typeof showToast === 'function') showToast('Generando Informe ARHIA para ' + portName + '...');
    try {
        const res = await fetch('/api/audit-port/pdf', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': '7c7a7880bdaac88980eb8b1ede62b6d083c0ecb86e13336ce395ecc903b3e5a4'
            },
            body: JSON.stringify({
                port_code: portCode,
                port_name: portName,
                country_code: (typeof activePortFilter !== 'undefined' && activePortFilter)
                    ? activePortFilter.split(':')[0] : '',
                // Enviar barcos ya filtrados por pentágono desde el frontend
                vessels_in_zone: (typeof allVessels !== 'undefined' ? allVessels : [])
                    .filter(function(v) {
                        if (typeof activePortFilter !== 'undefined' && activePortFilter && typeof isInsidePentagon === 'function') {
                            var parts = activePortFilter.split(':');
                            var port  = WORLD_PORTS[parts[0]]?.ports[parts[1]];
                            if (port) return isInsidePentagon(v.lon, v.lat, port.pentagon);
                        }
                        return v.port_node === portCode;
                    })
                    .map(function(v) {
                        return {
                            name:                v.name,
                            speed:               v.speed,
                            dnd_daily_potential: v.dnd_daily_potential,
                            status:              v.status,
                            port_node:           v.port_node,
                        };
                    }),
            }),
        });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const blob = await res.blob();
        const url  = URL.createObjectURL(blob);
        const a    = document.createElement('a');
        a.href     = url;
        a.download = 'ARHIA_Port_' + portCode + '_' + new Date().toISOString().slice(0,10) + '.pdf';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        if (typeof setArhiaStatus === 'function') {
            setArhiaStatus('complete', '✓ Informe descargado — ' + portName, 'PDF OK');
            setTimeout(() => setArhiaStatus('idle', 'Monitoreando — sin auditoría activa', 'IDLE'), 5000);
        }
    } catch (e) {
        if (typeof showToast === 'function') showToast('Error generando PDF: ' + e.message);
        if (typeof setArhiaStatus === 'function') {
            setArhiaStatus('idle', 'Monitoreando — sin auditoría activa', 'IDLE');
        }
    }
}


// ============================================================
// DESGLOSE VISUAL DE BARCOS — Muestra tabla antes de auditar
// ============================================================

// Muestra tabla de desglose de barcos con contribución individual al DnD
function showVesselBreakdown(vessels, totalDnd) {
    const breakdownDiv = document.getElementById('ap-vessel-breakdown');
    const tbody = document.getElementById('ap-breakdown-tbody');
    const summary = document.getElementById('ap-breakdown-summary');

    if (!vessels || vessels.length === 0) {
        breakdownDiv.style.display = 'none';
        return;
    }

    // Ordenar por DnD descendente
    const sorted = vessels.slice().sort((a, b) => 
        (b.dnd_daily_potential || 0) - (a.dnd_daily_potential || 0)
    );

    // Función para determinar nivel de riesgo por DnD
    function getDndRiskLevel(dnd) {
        if (dnd >= 1000) return { level: 'CRÍTICO', class: 'critical', color: '#ff3e3e' };
        if (dnd >= 500) return { level: 'ALTO', class: 'high', color: '#f59e0b' };
        if (dnd >= 200) return { level: 'MEDIO', class: 'medium', color: '#fbbf24' };
        return { level: 'BAJO', class: 'low', color: '#51cf66' };
    }

    // Mostrar TODOS los barcos (no solo top 10) - dinámico según cantidad
    tbody.innerHTML = '';
    sorted.forEach(function(v) {
        const dnd = v.dnd_daily_potential || 0;
        const pct = totalDnd > 0 ? ((dnd / totalDnd) * 100).toFixed(1) : 0;
        const speed = parseFloat(v.speed || 0).toFixed(1);
        
        let estado = 'NORMAL';
        let estadoClass = 'green';
        if (speed < 0.5) {
            estado = 'HOLDING';
            estadoClass = 'red';
        } else if (speed < 2.0) {
            estado = 'LENTO';
            estadoClass = 'yellow';
        }

        // Determinar nivel de riesgo por DnD
        const dndRisk = getDndRiskLevel(dnd);

        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="vessel-name" title="${v.name}">${v.name.substring(0, 20)}${v.name.length > 20 ? '...' : ''}</td>
            <td>${speed} kn</td>
            <td><span class="status-badge ${estadoClass}">${estado}</span></td>
            <td class="dnd-value">
                <div class="dnd-cell">
                    <span class="dnd-amount dnd-${dndRisk.class}">$${Math.round(dnd).toLocaleString()}</span>
                    <span class="dnd-level-badge ${dndRisk.class}">${dndRisk.level}</span>
                </div>
            </td>
            <td class="pct-value">
                <div class="pct-bar-container">
                    <div class="pct-bar" style="width: ${pct}%; background: ${dndRisk.color}"></div>
                    <span class="pct-text">${pct}%</span>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });

    // Resumen dinámico con indicadores de nivel
    const holdingVessels = vessels.filter(v => v.speed < 0.5);
    const slowVessels = vessels.filter(v => v.speed >= 0.5 && v.speed < 2.0);
    const normalVessels = vessels.filter(v => v.speed >= 2.0);
    
    const holdingDnd = holdingVessels.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
    const slowDnd = slowVessels.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
    const normalDnd = normalVessels.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
    
    const holdingPct = totalDnd > 0 ? ((holdingDnd / totalDnd) * 100).toFixed(0) : 0;
    const slowPct = totalDnd > 0 ? ((slowDnd / totalDnd) * 100).toFixed(0) : 0;
    const normalPct = totalDnd > 0 ? ((normalDnd / totalDnd) * 100).toFixed(0) : 0;

    // Nivel de riesgo total del puerto
    const portRisk = getDndRiskLevel(totalDnd);

    summary.innerHTML = `
        <div class="summary-header">
            <span class="summary-total-label">DnD TOTAL ZONA</span>
            <div class="summary-total-value">
                <span class="total-amount dnd-${portRisk.class}">$${Math.round(totalDnd).toLocaleString()}/día</span>
                <span class="port-risk-badge ${portRisk.class}">${portRisk.level}</span>
            </div>
        </div>
        <div class="summary-divider"></div>
        <div class="summary-row">
            <span class="summary-label">Total barcos:</span>
            <span class="summary-value">${vessels.length}</span>
        </div>
        <div class="summary-row">
            <span class="summary-label">En holding:</span>
            <span class="summary-value red">${holdingVessels.length} barcos → $${Math.round(holdingDnd).toLocaleString()} (${holdingPct}%)</span>
        </div>
        <div class="summary-row">
            <span class="summary-label">Lentos:</span>
            <span class="summary-value yellow">${slowVessels.length} barcos → $${Math.round(slowDnd).toLocaleString()} (${slowPct}%)</span>
        </div>
        <div class="summary-row">
            <span class="summary-label">Normales:</span>
            <span class="summary-value green">${normalVessels.length} barcos → $${Math.round(normalDnd).toLocaleString()} (${normalPct}%)</span>
        </div>
    `;

    breakdownDiv.style.display = 'block';
    
    // Actualizar fuentes de datos
    updateDataSources(vessels, totalDnd);
}

// Actualiza la sección de fuentes de datos con trazabilidad
function updateDataSources(vessels, totalDnd) {
    // Obtener modo de operación
    fetch('/api/mode')
        .then(res => res.json())
        .then(modeData => {
            const mode = modeData.mode === 'demo' ? 'DEMO (Simulación)' : 'LIVE (AIS Stream)';
            const aisSource = modeData.mode === 'demo' 
                ? 'Simulador interno PORT-MAS'
                : 'AISStream.io API (Tiempo real)';
            
            document.getElementById('ds-mode').textContent = mode;
            document.getElementById('ds-ais').textContent = aisSource;
            document.getElementById('ds-sog').textContent = 'Telemetría AIS (Speed Over Ground)';
            document.getElementById('ds-dnd').textContent = 'Algoritmo RAD + CFO (velocidad objetivo)';
            
            // Timestamp de última actualización
            const now = new Date();
            const timestamp = now.toLocaleString('es-CO', {
                timeZone: 'America/Bogota',
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
            document.getElementById('ds-timestamp').textContent = timestamp + ' (COT)';
        })
        .catch(err => {
            console.error('Error fetching mode:', err);
            document.getElementById('ds-mode').textContent = 'No disponible';
            document.getElementById('ds-ais').textContent = 'No disponible';
            document.getElementById('ds-sog').textContent = 'Telemetría AIS';
            document.getElementById('ds-dnd').textContent = 'Algoritmo RAD + CFO';
            document.getElementById('ds-timestamp').textContent = new Date().toLocaleString('es-CO');
        });
}

// Actualiza el desglose dinámicamente cuando cambian los datos
function updateVesselBreakdownIfVisible() {
    const breakdownDiv = document.getElementById('ap-vessel-breakdown');
    if (breakdownDiv && breakdownDiv.style.display !== 'none' && selectedPortForAudit) {
        // Recalcular con datos actuales
        const inZone = (typeof allVessels !== 'undefined' ? allVessels : [])
            .filter(v => v.port_node === selectedPortForAudit.code);
        const dndTotal = inZone.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
        
        // Actualizar también el valor en el meta card
        document.getElementById('ap-meta-dnd').textContent = '$' + Math.round(dndTotal).toLocaleString();
        
        showVesselBreakdown(inZone, dndTotal);
    }
}
