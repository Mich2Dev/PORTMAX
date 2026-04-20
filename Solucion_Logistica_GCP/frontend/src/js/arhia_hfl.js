/**
 * ARHIA HFL — GlassBox Dashboard Logic
 * Simulates data from the Shadow Pilot results.
 */

// --- DATA SIMULATION ---
const TOTAL_VAR = 305258;
const UNIT_VAR_AVG = 6105;
const CONTAINERS_COUNT = 50;

const CONTAINER_DATA = [
    { id: "MSKU-4821", type: "Perishable", dwell: "406h", limit: "48h", var: 14520, status: "High Risk" },
    { id: "MSKU-9912", type: "Flowers", dwell: "239h", limit: "24h", var: 8430, status: "High Risk" },
    { id: "MSKU-1054", type: "Hazardous", dwell: "274h", limit: "72h", var: 9210, status: "Escalated" },
    { id: "MSKU-2287", type: "General", dwell: "251h", limit: "120h", var: 4320, status: "Warning" },
    { id: "MSKU-6634", type: "Perishable", dwell: "318h", limit: "48h", var: 8900, status: "Action Rec." },
    { id: "MSKU-7712", type: "General", dwell: "182h", limit: "120h", var: 2100, status: "Monitor" },
];

const AUDIT_LOGS = [
    { type: "escalate", msg: "POL-M1: Exceso de permanencia 406h > límite 48h (MSKU-4821) — Requiere intervención inmediata", time: "09:36:12" },
    { type: "escalate", msg: "POL-M1: Alerta perecederos 239h > límite 24h (MSKU-9912) — Escalado a Pricing Agent", time: "09:36:12" },
    { type: "permit", msg: "POL-2: Nivel de Autonomía 2 verificado. Agente autorizado para recomendar subasta.", time: "09:35:45" },
    { type: "audit", msg: "POL-M3: Auditoría de Gain-share completada para transportista TRANS-COL-001", time: "09:34:20" },
    { type: "deny", msg: "POL-5: Decommitment denegado (Multa $820 > Ahorro VaR $500) — No es rentable", time: "09:33:12" },
    { type: "escalate", msg: "POL-3: Excepción en política de retención detectada para auditoría histórica", time: "09:32:01" },
];

// --- INITIALIZATION ---
document.addEventListener('DOMContentLoaded', () => {
    initDashboard();
    initDeepDynamics();
    startLiveFeed();
});

let currentAutonomyLevel = 2; // Default: Recommend (L2)
let currentDnD = 0;
let targetDnD = 0;

function initDashboard() {
    // Populate stats
    animateValue("total-var", 0, TOTAL_VAR, 1500, "$");

    // Populate table
    const tableBody = document.getElementById('container-list');
    CONTAINER_DATA.forEach(c => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${c.id}</td>
            <td>${c.type}</td>
            <td class="${parseInt(c.dwell) > parseInt(c.limit) ? 'danger-text' : ''}">${c.dwell} / <span class="limit">${c.limit}</span></td>
            <td class="bold">$${c.var.toLocaleString()}</td>
            <td><span class="risk-tag ${getRiskClass(c.status)}">${c.status}</span></td>
        `;
        tableBody.appendChild(row);
    });

    // Initial Audit Feed
    const feed = document.getElementById('audit-feed');
    AUDIT_LOGS.reverse().forEach(log => addAuditItem(log, true));
    
    updateAutonomyUI(currentAutonomyLevel);
}

function initDeepDynamics() {
    const slider = document.getElementById('risk-slider');
    if (slider) {
        slider.addEventListener('input', (e) => {
            const val = parseInt(e.target.value);
            // Map 0-100 to level 4 to 1
            let level = 4;
            if (val > 25) level = 3;
            if (val > 50) level = 2;
            if (val > 75) level = 1;
            
            updateAutonomyUI(level);
        });
    }

    // Start micro-vibration loop
    requestAnimationFrame(vibrationLoop);
    
    // Start rolling DnD counter loop
    setInterval(updateRollingDnD, 100);
}

let vibrationAngle = 0;
function vibrationLoop() {
    const needle = document.getElementById('tach-needle');
    if (needle) {
        // Subtle mechanical jitter
        const jitter = (Math.random() - 0.5) * 1.5;
        const currentTransform = needle.style.transform;
        const baseRotation = parseInt(currentTransform.replace('rotate(', '').replace('deg)', '')) || 0;
        
        // We only apply jitter if it's not currently transitioning heavily
        // But for simplicity in this demo, we just apply a small offset
        needle.style.filter = `drop-shadow(0 0 2px hsla(0,0%,100%,${0.1 + Math.random()*0.1}))`;
    }
    requestAnimationFrame(vibrationLoop);
}

function updateRollingDnD() {
    const dndValue = document.getElementById('projected-dnd');
    if (!dndValue) return;

    if (Math.abs(currentDnD - targetDnD) > 10) {
        const step = (targetDnD - currentDnD) / 10;
        currentDnD += step;
        dndValue.innerText = "$" + Math.floor(currentDnD).toLocaleString();
    }
}

function getRiskClass(status) {
    if (status.includes("High") || status.includes("Action")) return "high";
    if (status.includes("Escalated") || status.includes("Warning")) return "med";
    return "";
}

function animateValue(id, start, end, duration, prefix = "") {
    const obj = document.getElementById(id);
    if (!obj) return;
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        const value = Math.floor(progress * (end - start) + start);
        obj.innerHTML = prefix + value.toLocaleString();
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

// --- AUTONOMY TACHOMETER LOGIC ---
function updateTachometer(level) {
    const needle = document.getElementById('tach-needle');
    const glow = document.getElementById('tach-glow');
    if (!needle) return;

    const degreeMap = { 1: -70, 2: -25, 3: 25, 4: 70 };
    const rotation = degreeMap[level] || 0;
    needle.style.transform = `rotate(${rotation}deg)`;

    // Update glow color
    if (glow) {
        glow.style.background = `radial-gradient(ellipse at bottom, var(--autonomy-l${level}), transparent 70%)`;
        glow.style.opacity = level === 1 ? "0.4" : "0.15";
    }

    // Update arc highlights
    [1, 2, 3, 4].forEach(l => {
        const arc = document.getElementById(`arc-l${l}`);
        if (arc) arc.style.opacity = (l === level) ? "1" : "0.2";
    });
}

const AUTONOMY_MAP = {
    1: { label: "MONITOR (L1)", class: "l1" },
    2: { label: "RECOMMEND (L2)", class: "l2" },
    3: { label: "DELEGATE (L3)", class: "l3" },
    4: { label: "AUTONOMOUS (L4)", class: "l4" }
};

function updateAutonomyUI(level) {
    currentAutonomyLevel = level;
    const label = document.getElementById('current-autonomy-label');
    const levels = document.querySelectorAll('#autonomy-drift-gauge .level');
    const hud = document.querySelector('.financial-hud');
    const banner = document.getElementById('intervention-banner');
    const alertBar = document.getElementById('intervention-alert');
    
    if (label) {
        label.innerText = AUTONOMY_MAP[level].label;
        label.style.color = `var(--autonomy-l${level})`;
    }

    levels.forEach((el, idx) => {
        if (idx < level) {
            el.classList.add('active');
        } else {
            el.classList.remove('active');
        }
    });

    // Crisis State Trigger (L1 - Monitor)
    if (level === 1) {
        hud.classList.add('crisis-state');
        banner.style.display = 'block';
        alertBar.style.display = 'block';
    } else {
        hud.classList.remove('crisis-state');
        banner.style.display = 'none';
        alertBar.style.display = 'none';
    }

    updateGovernanceMap(level);
    updateTachometer(level);
    updateDnDProjection(level);
}

function updateDnDProjection(level) {
    const baseline = 15200; 
    const multiplier = (5 - level) * 1.5; 
    targetDnD = baseline * multiplier;
    updateNarrative(level, targetDnD);
}

function updateNarrative(level, amount) {
    const narrative = document.getElementById('risk-narrative');
    const container = document.getElementById('narrative-container');
    if (!narrative || !container) return;

    const formattedAmount = "$" + Math.floor(amount).toLocaleString();
    let text = "";

    switch(level) {
        case 4:
            text = `<strong>Vuelo Autónomo</strong>: El riesgo es nominal. El sistema está optimizando subastas sin impacto financiero negativo proyectado.`;
            container.classList.remove('critical');
            break;
        case 3:
            text = `<strong>Delegación Activa</strong>: Riesgo moderado detectado. Se proyectan <strong>${formattedAmount}</strong> en multas potenciales. El agente está gestionando desvíos menores.`;
            container.classList.remove('critical');
            break;
        case 2:
            text = `<strong>Atención Recomendada</strong>: Tensión en DnD alta (<strong>${formattedAmount}</strong>). Se recomienda intervenir en la unidad MSKU-4821 para evitar escalamiento.`;
            container.classList.remove('critical');
            break;
        case 1:
            text = `<strong>CRISIS DETECTADA</strong>: <strong>${formattedAmount}</strong> de pérdida evitable en riesgo inminente. El agente ha entregado el mando. <strong>INTERVENCIÓN REQUERIDA YA</strong>.`;
            container.classList.add('critical');
            break;
    }

    narrative.innerHTML = text;
}

function updateGovernanceMap(level) {
    const marker = document.getElementById('gov-marker');
    if (!marker) return;

    // Map level (1-4) and VaR logic to SVG coordinates (30 to 170)
    // Low Level (1) -> Bottom Left (Risk High, Autonomy Low) -> CX: 170, CY: 170
    // High Level (4) -> Top Left (Risk Low, Autonomy High) -> CX: 30, CY: 30
    
    // We use a quadratic curve approximation for the visual path
    const targetX = 170 - ((level - 1) * (140 / 3));
    const targetY = 170 - ((level - 1) * (140 / 3));
    
    // Aesthetic adjustment to follow the curve visually
    // Curve is M 30,30 Q 30,170 170,170
    // If level is 4 (High Autonomy), x=30, y=30
    // If level is 1 (Low Autonomy), x=170, y=170
    
    marker.setAttribute('cx', targetX);
    marker.setAttribute('cy', targetY);
    marker.setAttribute('fill', `var(--autonomy-l${level})`);
}

// --- LIVE FEED SIMULATION ---
function addAuditItem(log, instant = false) {
    const feed = document.getElementById('audit-feed');
    if (!feed) return;
    const item = document.createElement('div');
    item.className = `audit-item ${log.type}`;
    if (!instant) item.className += " slide-in";
    
    item.innerHTML = `
        <span class="timestamp">${log.time} — ATK Decision</span>
        <p>${log.msg}</p>
    `;

    feed.prepend(item);
    
    // Logic to drift autonomy based on events
    if (!instant) {
        if (log.type === 'escalate' || log.type === 'deny') {
            const nextLevel = Math.max(1, currentAutonomyLevel - 1);
            updateAutonomyUI(nextLevel);
        } else if (log.type === 'permit') {
            const nextLevel = Math.min(4, currentAutonomyLevel + 1);
            updateAutonomyUI(nextLevel);
        }
    }

    if (!instant && feed.children.length > 15) {
        feed.removeChild(feed.lastChild);
    }
}

function startLiveFeed() {
    const randomMsgs = [
        { type: "permit", msg: "POL-1: Cache freshness valid (Age: 4 min) for SPRBUN" },
        { type: "audit", msg: "ShadowBroker: Broadcast event CONTAINER_GATE_OUT (MSKU-7712)" },
        { type: "escalate", msg: "VaR Threshold Breached: MSKU-3341 exceeds $5,000 baseline — Escalating autonomy" },
        { type: "permit", msg: "pricing-agent: Bid received from carrier INTER-ATL-005 ($750) — Risk low" },
        { type: "deny", msg: "POL-5: Auction blocked by ATK due to jurisdiction overlap — Reducing autonomy" },
        { type: "permit", msg: "ATK Kernel: Policy batch sync successful. Decision confidence 0.98" }
    ];

    setInterval(() => {
        const slider = document.getElementById('risk-slider');
        // Only run auto-feed if slider is at default middle
        if (slider && parseInt(slider.value) === 40) {
            const now = new Date();
            const timeStr = now.getHours().toString().padStart(2, '0') + ":" + 
                            now.getMinutes().toString().padStart(2, '0') + ":" + 
                            now.getSeconds().toString().padStart(2, '0');
            
            const randomLog = randomMsgs[Math.floor(Math.random() * randomMsgs.length)];
            addAuditItem({ ...randomLog, time: timeStr });
        }
    }, 4000);
}

function toggleInfo() {
    const overlay = document.getElementById('info-overlay');
    if (overlay) overlay.classList.toggle('item-hidden');
}
