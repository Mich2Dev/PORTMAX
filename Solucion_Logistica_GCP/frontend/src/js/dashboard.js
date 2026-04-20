/* ==============================================================================
   ARCHIVO: dashboard.js — LÓGICA PRINCIPAL DEL MAPA TÁCTICO PORT-MAS v3.0
   CONTIENE: INICIALIZACIÓN DE MAPLIBRE GL, ACTUALIZACIÓN DE BARCOS VÍA API,
   FILTROS POR PUERTO, PENTÁGONOS DE VIGILANCIA, POPUPS Y SELECTORES DE PAÍS/PUERTO
   ============================================================================== */

const API_URL   = '/api/vessels';
const AUDIT_URL = '/api/audit-vessel';
const MODE_URL  = '/api/mode';

// API key del operador — en producción cargar desde variable de entorno o login
const OPERATOR_KEY = '7c7a7880bdaac88980eb8b1ede62b6d083c0ecb86e13336ce395ecc903b3e5a4';
const AUTH_HEADERS = {
    'Content-Type': 'application/json',
    'X-API-Key': OPERATOR_KEY,
};

let map, activePopup = null;
let allVessels = [];

const PORTS = {
    WORLD: { lat: 8,    lng: -76,   name: 'GLOBAL MARITIME WATCH', zoom: 6  },
    BAQ:   { lat: 11.10, lng: -74.85, name: 'BARRANQUILLA — Puerto Fluvial del Caribe', zoom: 8 },
    CTG:   { lat: 10.32, lng: -75.52, name: 'CARTAGENA — Terminal de Contenedores',     zoom: 8 },
    SMR:   { lat: 11.24, lng: -74.21, name: 'SANTA MARTA — Puerto Bananero',            zoom: 8 },
    BUN:   { lat: 3.86,  lng: -77.08, name: 'BUENAVENTURA — Puerto del Pacífico',       zoom: 8 },
};

// Polígonos amplios (~200km) para ver barcos en tránsito hacia el puerto
const PORT_ZONES = {
    BAQ: {
        color: '#00f2ff',
        coords: [
            [-76.500, 13.000], [-72.500, 13.000],
            [-72.500, 10.000], [-76.500, 10.000],
            [-76.500, 13.000]
        ]
    },
    CTG: {
        color: '#00f2ff',
        coords: [
            [-77.500, 12.000], [-73.500, 12.000],
            [-73.500,  9.000], [-77.500,  9.000],
            [-77.500, 12.000]
        ]
    },
    SMR: {
        color: '#00f2ff',
        coords: [
            [-76.000, 13.500], [-72.000, 13.500],
            [-72.000, 10.000], [-76.000, 10.000],
            [-76.000, 13.500]
        ]
    },
    BUN: {
        color: '#00f2ff',
        coords: [
            [-79.000, 5.500], [-75.000, 5.500],
            [-75.000, 2.000], [-79.000, 2.000],
            [-79.000, 5.500]
        ]
    },
};

// --- MODO BADGE ---
function loadModeBadge() {
    fetch(MODE_URL)
        .then(r => r.json())
        .then(d => {
            updateModeBadge(d.mode);
            localStorage.setItem('portmas_mode', d.mode);
        })
        .catch(() => {
            // fallback a localStorage si el backend no responde aún
            const saved = localStorage.getItem('portmas_mode') || 'demo';
            updateModeBadge(saved);
        });
}

function updateModeBadge(mode) {
    const badge = document.getElementById('mode-badge');
    const btn   = document.getElementById('mode-toggle-btn');
    if (!badge) return;
    // Guardar estado actual en el botón como data attribute
    btn && btn.setAttribute('data-current-mode', mode);
    if (mode === 'live') {
        badge.textContent = '🛰 LIVE SAT';
        badge.style.color = 'var(--accent-green)';
        if (btn) { btn.textContent = '⇄ DEMO'; btn.style.borderColor = '#f59e0b'; btn.style.color = '#f59e0b'; }
    } else {
        badge.textContent = '🧪 DEMO MODE';
        badge.style.color = '#f59e0b';
        if (btn) { btn.textContent = '⇄ LIVE'; btn.style.borderColor = 'var(--accent-green)'; btn.style.color = 'var(--accent-green)'; }
    }
}

async function toggleMode() {
    const btn = document.getElementById('mode-toggle-btn');
    // Leer el modo actual desde el data attribute (fuente de verdad)
    const currentMode = btn ? btn.getAttribute('data-current-mode') || 'demo' : 'demo';
    const newMode = currentMode === 'live' ? 'demo' : 'live';
    try {
        const res = await fetch('/api/mode', {
            method: 'POST',
            headers: AUTH_HEADERS,
            body: JSON.stringify({ mode: newMode })
        });
        const data = await res.json();
        updateModeBadge(data.mode);
        localStorage.setItem('portmas_mode', data.mode);
        showToast(`Modo cambiado a ${data.mode.toUpperCase()}`);
        setTimeout(updateVessels, 800);
    } catch (e) {
        showToast('Error cambiando modo — backend no disponible');
    }
}

// --- MAPA ---
function initMap() {
    map = new maplibregl.Map({
        container: 'map',
        style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
        center: [PORTS.WORLD.lng, PORTS.WORLD.lat],
        zoom: PORTS.WORLD.zoom,
        antialias: true,
    });

    map.on('load', () => {
        map.addSource('vessels', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: [] },
            cluster: true,
            clusterMaxZoom: 8,       // agrupa hasta zoom 8, luego muestra individuales
            clusterRadius: 40,
        });

        // Icono real: Buque.png con tinte de color según riesgo
        function loadShipIcon(name, tintColor) {
            return new Promise(resolve => {
                const img = new Image();
                img.onload = () => {
                    const size = 64;
                    const canvas = document.createElement('canvas');
                    canvas.width  = size;
                    canvas.height = size;
                    const ctx = canvas.getContext('2d');

                    // Glow exterior — más sutil
                    const grd = ctx.createRadialGradient(size/2, size/2, 8, size/2, size/2, 28);
                    grd.addColorStop(0, tintColor + '33');
                    grd.addColorStop(1, tintColor + '00');
                    ctx.fillStyle = grd;
                    ctx.beginPath();
                    ctx.ellipse(size/2, size/2, 28, 28, 0, 0, Math.PI * 2);
                    ctx.fill();

                    // Dibujar imagen original más grande
                    ctx.drawImage(img, 0, 0, 64, 64);

                    // Tinte muy suave
                    ctx.globalCompositeOperation = 'source-atop';
                    ctx.fillStyle = tintColor + '33';
                    ctx.fillRect(0, 0, size, size);
                    ctx.globalCompositeOperation = 'source-over';

                    map.addImage(name, {
                        data:   ctx.getImageData(0, 0, size, size).data,
                        width:  size,
                        height: size,
                    }, { pixelRatio: 2 });
                    resolve();
                };
                img.onerror = () => {
                    // fallback si no carga la imagen
                    console.warn('Buque.png no encontrado, usando canvas fallback');
                    const size = 48;
                    const canvas = document.createElement('canvas');
                    canvas.width = size; canvas.height = size;
                    const ctx = canvas.getContext('2d');
                    ctx.beginPath();
                    ctx.moveTo(size/2, 4);
                    ctx.lineTo(size-8, size-8);
                    ctx.lineTo(8, size-8);
                    ctx.closePath();
                    ctx.fillStyle = tintColor;
                    ctx.fill();
                    map.addImage(name, {
                        data: ctx.getImageData(0,0,size,size).data,
                        width: size, height: size
                    }, { pixelRatio: 2 });
                    resolve();
                };
                img.src = 'src/img/Buque.png';
            });
        }

        Promise.all([
            loadShipIcon('ship-red',    '#ff3e3e'),
            loadShipIcon('ship-green',  '#00ff99'),
            loadShipIcon('ship-yellow', '#f59e0b'),
            loadShipIcon('ship-blue',   '#3b82f6'),
            loadShipIcon('ship-cyan',   '#00f2ff'),  // Para barcos incoming hacia puerto seleccionado
            loadShipIcon('ship-blue',   '#00f2ff'),  // Barcos acercándose (fuera del pentágono)
        ]).then(() => {

        // Clusters — círculos agrupados a zoom bajo
        map.addLayer({
            id: 'vessels-clusters',
            type: 'circle',
            source: 'vessels',
            filter: ['has', 'point_count'],
            paint: {
                'circle-color': ['step', ['get', 'point_count'],
                    '#0d2a3a', 20, '#1a2a0d', 100, '#2a0d0d'],
                'circle-radius': ['step', ['get', 'point_count'],
                    16, 20, 22, 100, 30],
                'circle-opacity': 0.92,
                'circle-stroke-width': ['step', ['get', 'point_count'],
                    1.5, 20, 2, 100, 2.5],
                'circle-stroke-color': ['step', ['get', 'point_count'],
                    '#00f2ff', 20, '#f59e0b', 100, '#ff3e3e'],
            },
        });
        map.addLayer({
            id: 'vessels-cluster-count',
            type: 'symbol',
            source: 'vessels',
            filter: ['has', 'point_count'],
            layout: {
                'text-field': '{point_count_abbreviated}',
                'text-size': 11,
                'text-font': ['Open Sans Bold', 'Arial Unicode MS Bold'],
            },
            paint: {
                'text-color': ['step', ['get', 'point_count'],
                    '#00f2ff', 20, '#f59e0b', 100, '#ff3e3e'],
            },
        });

        // Barcos individuales
        map.addLayer({
            id: 'vessels-layer',
            type: 'symbol',
            source: 'vessels',
            filter: ['!', ['has', 'point_count']],
            layout: {
                'icon-image': ['case',
                    ['==', ['get', 'status'], 'RED'],         'ship-red',
                    ['==', ['get', 'status'], 'YELLOW'],      'ship-yellow',
                    ['==', ['get', 'status'], 'APPROACHING'], 'ship-blue',
                    ['get', 'is_incoming'],                   'ship-cyan',  // Barcos en tránsito hacia puerto seleccionado
                    'ship-green'
                ],
                'icon-size': ['interpolate', ['linear'], ['zoom'], 4, 0.6, 8, 0.9, 12, 1.2, 16, 1.6],
                'icon-rotate': ['get', 'course'],
                'icon-rotation-alignment': 'map',
                'icon-allow-overlap': true,
                'icon-ignore-placement': true,
            },
        });

        map.on('click', 'vessels-layer', (e) => {
            const v = e.features[0].properties;
            showVesselPopup(v, e.lngLat);
        });
        map.on('mouseenter', 'vessels-layer', () => { map.getCanvas().style.cursor = 'pointer'; });
        map.on('mouseleave', 'vessels-layer', () => { map.getCanvas().style.cursor = ''; });

        // ── HOVER BARCO: tooltip nombre + línea guía al puerto ──
        const hoverPopup = new maplibregl.Popup({
            closeButton: false,
            closeOnClick: false,
            offset: [0, -14],
            maxWidth: '200px',
        });

        // Fuente para la línea guía (solo 1 línea a la vez, no ensucia el mapa)
        map.addSource('hover-guide', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: [] }
        });
        map.addLayer({
            id: 'hover-guide-line',
            type: 'line',
            source: 'hover-guide',
            layout: { 'line-join': 'round', 'line-cap': 'round' },
            paint: {
                'line-color': '#00f2ff',
                'line-width': 1.2,
                'line-opacity': 0.5,
                'line-dasharray': [4, 5],
            }
        });

        const PORT_CENTERS = {
            BAQ: [-74.85, 11.10], CTG: [-75.52, 10.32],
            SMR: [-74.21, 11.24], BUN: [-77.08, 3.86],
            MIA: [-80.19, 25.77], RTM: [4.48, 51.92],
            SHA: [121.47, 31.23], SIN: [103.82, 1.26],
            SPRBAQ: [-74.85, 11.10], SPRC: [-75.52, 10.32],
            SPRBUN: [-77.08, 3.86], SPSM: [-74.21, 11.24],
            TCBUEN: [-77.08, 3.86],
        };

        map.on('mousemove', 'vessels-layer', (e) => {
            map.getCanvas().style.cursor = 'pointer';
            const v    = e.features[0].properties;
            const name = v.name || ('AIS-' + v.mmsi);
            const port = v.port_node || '';
            const dnd  = v.dnd_daily_potential ? ('$' + Math.round(v.dnd_daily_potential) + '/día') : '';
            const statusColor = v.status === 'RED' ? '#ff3e3e' : v.status === 'YELLOW' ? '#f59e0b' : '#00ff99';
            const sog  = parseFloat(v.speed || 0).toFixed(1);

            hoverPopup
                .setLngLat(e.lngLat)
                .setHTML(
                    '<div style="background:#060f1e;border:1px solid rgba(0,242,255,0.35);' +
                    'border-radius:7px;padding:7px 11px;font-family:Inter,sans-serif;' +
                    'box-shadow:0 0 16px rgba(0,242,255,0.12)">' +
                    '<div style="font-size:0.75rem;font-weight:800;color:#f8fafc;margin-bottom:3px">' + name + '</div>' +
                    '<div style="display:flex;gap:8px;align-items:center">' +
                    (port ? '<span style="font-size:0.6rem;color:#64748b">' + port + '</span>' : '') +
                    (dnd  ? '<span style="font-size:0.6rem;font-weight:700;color:' + statusColor + '">' + dnd + '</span>' : '') +
                    '<span style="font-size:0.6rem;color:#64748b">' + sog + ' kn</span>' +
                    '</div></div>'
                )
                .addTo(map);

            // Línea guía: barco → centro del puerto destino (solo si tiene destino conocido)
            const dest = PORT_CENTERS[port];
            if (dest) {
                map.getSource('hover-guide').setData({
                    type: 'FeatureCollection',
                    features: [{
                        type: 'Feature',
                        geometry: {
                            type: 'LineString',
                            coordinates: [[e.lngLat.lng, e.lngLat.lat], dest]
                        },
                        properties: {}
                    }]
                });
            } else {
                map.getSource('hover-guide').setData({ type: 'FeatureCollection', features: [] });
            }
        });

        map.on('mouseleave', 'vessels-layer', () => {
            map.getCanvas().style.cursor = '';
            hoverPopup.remove();
            // Limpiar línea guía al salir
            if (map.getSource('hover-guide')) {
                map.getSource('hover-guide').setData({ type: 'FeatureCollection', features: [] });
            }
        });

        // Click en cluster → zoom in
        map.on('click', 'vessels-clusters', async (e) => {
            const features = map.queryRenderedFeatures(e.point, { layers: ['vessels-clusters'] });
            if (!features.length) return;
            const clusterId = features[0].properties.cluster_id;
            const source    = map.getSource('vessels');
            try {
                // MapLibre usa Promise
                const zoom = await source.getClusterExpansionZoom(clusterId);
                map.easeTo({ center: features[0].geometry.coordinates, zoom: zoom + 1, duration: 600 });
            } catch (err) {
                // fallback: zoom +2 manual
                map.easeTo({ center: features[0].geometry.coordinates, zoom: map.getZoom() + 2, duration: 600 });
            }
        });
        map.on('mouseenter', 'vessels-clusters', () => { map.getCanvas().style.cursor = 'pointer'; });
        map.on('mouseleave', 'vessels-clusters', () => { map.getCanvas().style.cursor = ''; });
        }); // fin Promise.all loadShipIcon

        // Fuente y capas de trayectorias
        map.addSource('trails', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: [] }
        });
        map.addLayer({
            id: 'trails-line',
            type: 'line',
            source: 'trails',
            layout: { 'line-join': 'round', 'line-cap': 'round' },
            paint: {
                'line-color': '#00f2ff',
                'line-width': 1.5,
                'line-opacity': 0.55,
                'line-dasharray': [2, 3],
            }
        });

        // Fuente para pentágonos de todos los puertos
        map.addSource('port-zone', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: [] }
        });
        map.addLayer({
            id: 'port-zone-fill',
            type: 'fill',
            source: 'port-zone',
            paint: {
                'fill-color': ['case', ['get', 'active'], '#00f2ff', '#00f2ff'],
                'fill-opacity': ['case', ['get', 'active'], 0.08, 0.02]
            }
        });
        map.addLayer({
            id: 'port-zone-line',
            type: 'line',
            source: 'port-zone',
            paint: {
                'line-color': '#00f2ff',
                'line-width': ['case', ['get', 'active'], 2.5, 0.8],
                'line-opacity': ['case', ['get', 'active'], 0.9, 0.25],
                'line-dasharray': [5, 4]
            }
        });

        // Click en pentágono → activa el filtro de ese puerto
        map.on('click', 'port-zone-fill', (e) => {
            const props  = e.features[0].properties;
            const portId = props.id;
            if (!portId) return;
            const [countryCode, portCode] = portId.split(':');
            const port = WORLD_PORTS[countryCode]?.ports[portCode];
            if (!port) return;
            const countryEl = document.getElementById('country-select');
            const portEl    = document.getElementById('port-select');
            if (countryEl.value !== countryCode) {
                countryEl.value = countryCode;
                onCountryChange();
            }
            portEl.value    = portId;
            activePortFilter = portId;
            document.getElementById('node-name').innerText =
                `${WORLD_PORTS[countryCode].flag} ${WORLD_PORTS[countryCode].name} — ${port.name}`;
            map.flyTo({ center: [port.lon, port.lat], zoom: port.zoom, duration: 1800 });
            highlightPentagon(countryCode, portCode);
            applyPortFilter();
            localStorage.setItem('portmas_port',    portId);
            localStorage.setItem('portmas_country', countryCode);
            updateTrails(portCode);

            // Mostrar puerto en el panel sin auditar — esperar orden del usuario
            if (typeof setPortForAudit === 'function') {
                setPortForAudit(portCode, port.name);
            }
        });
        map.on('mouseleave', 'port-zone-fill', () => { map.getCanvas().style.cursor = ''; });

        // ── TOOLTIP DE ZONA al hacer hover ──
        let zoneTooltip = new maplibregl.Popup({
            closeButton: false,
            closeOnClick: false,
            className: 'zone-tooltip',
            maxWidth: '240px',
            offset: 12,
        });

        map.on('mousemove', 'port-zone-fill', (e) => {
            const props = e.features[0].properties;
            const portId = props.id; // 'CO:BAQ'
            if (!portId) return;

            const [countryCode, portCode] = portId.split(':');
            const country = WORLD_PORTS[countryCode];
            const port    = country?.ports[portCode];
            if (!port) return;

            // Calcular barcos y DnD en esta zona
            const inZone  = allVessels.filter(v => isInsidePentagon(v.lon, v.lat, port.pentagon));
            const highRisk = inZone.filter(v => v.status === 'RED').length;
            const totalDnD = inZone.reduce((s, v) => s + (v.dnd_daily_potential || 0), 0);
            const isActive = activePortFilter === portId;

            zoneTooltip
                .setLngLat(e.lngLat)
                .setHTML(`
                    <div class="zt-header">
                        <span class="zt-flag">${country.flag}</span>
                        <div>
                            <div class="zt-name">${port.name}</div>
                            <div class="zt-country">${country.name} — ${portCode}</div>
                        </div>
                        ${isActive ? '<span class="zt-active-badge">ACTIVO</span>' : ''}
                    </div>
                    <div class="zt-body">
                        <div class="zt-row">
                            <span class="zt-lbl">Barcos en zona</span>
                            <span class="zt-val">${inZone.length}</span>
                        </div>
                        <div class="zt-row">
                            <span class="zt-lbl">Riesgo alto</span>
                            <span class="zt-val" style="color:${highRisk > 0 ? '#ff3e3e' : '#00ff99'}">${highRisk}</span>
                        </div>
                        <div class="zt-row">
                            <span class="zt-lbl">DnD total/día</span>
                            <span class="zt-val">$${Math.round(totalDnD).toLocaleString()} USD</span>
                        </div>
                        <div class="zt-hint">Click para seleccionar zona</div>
                    </div>
                `)
                .addTo(map);
        });

        map.on('mouseleave', 'port-zone-fill', () => {
            map.getCanvas().style.cursor = '';
            zoneTooltip.remove();
        });

        lucide.createIcons();
        initPortSelectors();
        setTimeout(() => {
            if (map.getSource('port-zone')) {
                map.getSource('port-zone').setData(buildAllPentagonsGeoJSON());
            }
        }, 100);
        updateVessels();
        restoreSavedState();
    });
}

let activePortFilter = null; // null = mundo, 'CO:BAQ' = puerto específico
let trailsInterval = null;

async function updateTrails(portCode) {
    const source = map.getSource('trails');
    if (!source) return;
    try {
        const url = portCode
            ? `/api/vessels/trails?port_node=${portCode}`
            : '/api/vessels/trails';
        const res  = await fetch(url);
        const data = await res.json();
        source.setData(data);
    } catch (e) {
        // silencioso — las trayectorias son opcionales
    }
}

function startTrailsPolling(portCode) {
    stopTrailsPolling();
    updateTrails(portCode);
    trailsInterval = setInterval(() => updateTrails(portCode), 30000); // cada 30s
}

function stopTrailsPolling() {
    if (trailsInterval) { clearInterval(trailsInterval); trailsInterval = null; }
    const source = map.getSource('trails');
    if (source) source.setData({ type: 'FeatureCollection', features: [] });
}

// --- ACTUALIZAR BARCOS ---
async function updateVessels() {
    try {
        // Construir URL con filtro de puerto si está activo
        let url = API_URL;
        if (activePortFilter && activePortFilter !== 'WORLD') {
            // Extraer solo el código del puerto (ej: "US:NYC" → "NYC")
            const parts = activePortFilter.split(':');
            const portCode = parts.length > 1 ? parts[1] : parts[0];
            url += `?port_filter=${portCode}`;
        }
        
        const res = await fetch(url);
        const data = await res.json();
        allVessels = data;

        // Si en live no hay barcos aún, mostrar estado en el badge
        if (allVessels.length === 0) {
            const statusRes = await fetch('/api/vessels/status').catch(() => null);
            if (statusRes) {
                const st = await statusRes.json();
                if (st.mode === 'live' && !st.has_data) {
                    const badge = document.getElementById('mode-badge');
                    if (badge) {
                        badge.textContent = st.ais.connected
                            ? '🛰 LIVE — recibiendo...'
                            : '🛰 LIVE — reconectando...';
                    }
                }
            }
        }

        applyPortFilter();
        
        // Actualizar desglose de barcos si está visible
        if (typeof updateVesselBreakdownIfVisible === 'function') {
            updateVesselBreakdownIfVisible();
        }
    } catch (e) {
        console.error('Error fetching vessels:', e);
    }
    setTimeout(updateVessels, 10000);
}

// Filtra y renderiza según el puerto activo
function applyPortFilter() {
    // Filtrar barcos por puerto activo para contadores y sidebar
    let filtered = allVessels;
    if (activePortFilter && activePortFilter !== 'WORLD') {
        const [countryCode, portCode] = activePortFilter.split(':');
        const port = WORLD_PORTS[countryCode]?.ports[portCode];
        if (port) {
            const portFiltered = allVessels.filter(v => {
                if (isInsidePentagon(v.lon, v.lat, port.pentagon)) return true;
                if (v.port_node === portCode) return true;
                return false;
            });
            // Solo aplicar filtro si hay resultados, sino mostrar todos
            if (portFiltered.length > 0) filtered = portFiltered;
        }
    }

    // Mapa siempre muestra TODOS los barcos, sin filtro
    const geojson = {
        type: 'FeatureCollection',
        features: allVessels.map(v => ({
            type: 'Feature',
            geometry: { type: 'Point', coordinates: [v.lon, v.lat] },
            properties: {
                id: v.id, name: v.name, mmsi: v.mmsi,
                speed: v.speed, course: v.course,
                status: v.status, port_node: v.port_node,
                dnd_daily: v.dnd_daily_potential,
                dnd_monthly: v.dnd_monthly_potential,
                lat: v.lat, lon: v.lon,
                // Marcar si está en tránsito hacia puerto seleccionado
                is_incoming: activePortFilter ? isIncomingToSelectedPort(v) : false,
            },
        })),
    };
    if (map.getSource('vessels')) map.getSource('vessels').setData(geojson);

    // Sidebar y contadores usan el filtro de zona
    const highRisk = filtered.filter(v => v.status === 'RED').length;
    document.getElementById('vessel-count').innerText = filtered.length.toLocaleString();
    document.getElementById('risk-count').innerText   = highRisk.toLocaleString();

    renderVesselList(filtered.slice(0, 50));

    // Notificar al ATK panel con los datos filtrados (zona activa)
    if (typeof processAtkData === 'function') processAtkData(filtered);
    if (typeof atkPanelOpen !== 'undefined' && atkPanelOpen && typeof fetchAtkData === 'function') {
        fetchAtkData();
    }
}

// Determina si un barco está navegando hacia el puerto especificado
function isHeadingToPort(vessel, port, portCode) {
    // 1. Verificar si el barco tiene asignado este puerto como destino
    if (vessel.port_node === portCode) {
        return true;
    }
    
    // 2. Verificar rumbo y distancia
    const portLat = port.lat;
    const portLon = port.lon;
    const vesselLat = vessel.lat;
    const vesselLon = vessel.lon;
    
    // Calcular distancia al puerto (en km aproximado)
    const distance = calculateDistance(vesselLat, vesselLon, portLat, portLon);
    
    // Solo considerar barcos dentro de un radio razonable (200km)
    if (distance > 200) {
        return false;
    }
    
    // Calcular bearing hacia el puerto
    const bearingToPort = calculateBearing(vesselLat, vesselLon, portLat, portLon);
    
    // Diferencia entre rumbo del barco y bearing hacia puerto
    const courseDiff = Math.abs(vessel.course - bearingToPort);
    const normalizedDiff = Math.min(courseDiff, 360 - courseDiff);
    
    // Considerar que va hacia el puerto si:
    // - Está dentro de 200km
    // - Su rumbo está dentro de ±45° del bearing hacia el puerto
    // - Tiene velocidad > 2 nudos (está navegando)
    return distance <= 200 && normalizedDiff <= 45 && vessel.speed > 2;
}

// Verifica si un barco está en tránsito hacia el puerto seleccionado actualmente
function isIncomingToSelectedPort(vessel) {
    if (!activePortFilter) return false;
    
    const [countryCode, portCode] = activePortFilter.split(':');
    const port = WORLD_PORTS[countryCode]?.ports[portCode];
    if (!port) return false;
    
    // No está dentro del pentágono pero sí en tránsito hacia el puerto
    return !isInsidePentagon(vessel.lon, vessel.lat, port.pentagon) && 
           isHeadingToPort(vessel, port, portCode);
}

// Calcula distancia entre dos puntos en km (fórmula haversine simplificada)
function calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371; // Radio de la Tierra en km
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
              Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
              Math.sin(dLon/2) * Math.sin(dLon/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c;
}

// Calcula bearing (rumbo) desde punto 1 hacia punto 2 en grados
function calculateBearing(lat1, lon1, lat2, lon2) {
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const lat1Rad = lat1 * Math.PI / 180;
    const lat2Rad = lat2 * Math.PI / 180;
    
    const y = Math.sin(dLon) * Math.cos(lat2Rad);
    const x = Math.cos(lat1Rad) * Math.sin(lat2Rad) -
              Math.sin(lat1Rad) * Math.cos(lat2Rad) * Math.cos(dLon);
    
    let bearing = Math.atan2(y, x) * 180 / Math.PI;
    return (bearing + 360) % 360; // Normalizar a 0-360°
}

// Point-in-polygon simple (ray casting)
function isInsidePentagon(lon, lat, polygon) {
    let inside = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
        const xi = polygon[i][0], yi = polygon[i][1];
        const xj = polygon[j][0], yj = polygon[j][1];
        if (((yi > lat) !== (yj > lat)) && (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi)) {
            inside = !inside;
        }
    }
    return inside;
}

// --- LISTA SIDEBAR ---
function renderVesselList(vessels) {
    const list = document.getElementById('v-list');
    list.innerHTML = '';
    vessels.forEach(v => {
        const color = v.status === 'RED' ? '#ff3e3e' : '#00ff99';
        const card  = document.createElement('div');
        card.className = 'v-card';
        card.dataset.id = v.id;
        card.innerHTML = `
            <div class="v-source">SAT</div>
            <div class="v-status-led" style="color:${color}"></div>
            <div class="v-name">${v.name}</div>
            <div class="v-meta">${v.port_node} | SOG: ${v.speed.toFixed(1)}kn | DnD: $${v.dnd_daily_potential.toFixed(0)}/day</div>
        `;
        
        // Agregar badge de barco entrante si aplica
        if (activePortFilter && isIncomingToSelectedPort(v)) {
            card.innerHTML += '<div class="incoming-badge">→ ENTRANTE</div>';
        }
        
        card.onclick = () => {
            selectVesselCard(v.id);
            map.flyTo({ center: [v.lon, v.lat], zoom: 12, duration: 1500 });
            showVesselPopup(v, { lng: v.lon, lat: v.lat });
        };
        list.appendChild(card);
    });
}

// --- POPUP ---
function showVesselPopup(v, lngLat) {
    if (activePopup) activePopup.remove();

    // Pasar barco al Agentic Hub panel
    if (typeof setVesselForAudit === 'function') setVesselForAudit(v);
    setArhiaStatus('vessel', '🛳 Barco seleccionado — ' + (v.name || v.mmsi), 'VESSEL');

    const risk    = parseFloat(v.dnd_risk_score || 0);
    const riskPct = Math.round(risk * 100);
    const riskCol = risk > 0.7 ? '#ff3e3e' : risk > 0.4 ? '#f59e0b' : '#00ff99';
    const dnd     = parseFloat(v.dnd_daily || v.dnd_daily_potential || 0);

    activePopup = new maplibregl.Popup({
        closeButton: true, closeOnClick: false,
        maxWidth: '260px',
        className: 'vessel-popup'
    })
        .setLngLat([lngLat.lng, lngLat.lat])
        .setHTML(`
            <div class="popup-h">${v.name || 'Unknown'}</div>
            <div class="popup-b">
                <div class="popup-row">
                    <span class="popup-lbl">MMSI</span>
                    <span class="popup-val">${v.mmsi}</span>
                </div>
                <div class="popup-row">
                    <span class="popup-lbl">SOG</span>
                    <span class="popup-val">${parseFloat(v.speed||0).toFixed(1)} kn</span>
                    <span class="popup-lbl" style="margin-left:8px">COG</span>
                    <span class="popup-val">${parseFloat(v.course||0).toFixed(0)}°</span>
                </div>
                <div class="popup-row">
                    <span class="popup-lbl">ZONA</span>
                    <span class="popup-val" style="color:#00f2ff">${v.port_node}</span>
                </div>
                <div class="popup-row">
                    <span class="popup-lbl">RIESGO DnD</span>
                    <span class="popup-val" style="color:${riskCol};font-weight:800">${riskPct}%</span>
                </div>
                <div class="popup-row">
                    <span class="popup-lbl">MULTA/DÍA</span>
                    <span class="popup-val" style="color:${riskCol}">$${Math.round(dnd).toLocaleString()} USD</span>
                </div>
                <div style="font-family:monospace;font-size:0.6rem;color:#334155;margin:6px 0 10px">
                    ${parseFloat(v.lat||lngLat.lat).toFixed(5)}, ${parseFloat(v.lon||lngLat.lng).toFixed(5)}
                </div>
                <button onclick="auditFromPopup()" style="
                    width:100%;padding:8px;background:rgba(0,242,255,0.1);
                    border:1px solid #00f2ff;color:#00f2ff;border-radius:6px;
                    font-size:0.7rem;font-weight:800;letter-spacing:2px;
                    text-transform:uppercase;cursor:pointer;transition:all 0.2s;
                " onmouseover="this.style.background='rgba(0,242,255,0.2)'"
                   onmouseout="this.style.background='rgba(0,242,255,0.1)'">
                    ⚡ AUDITAR CON ARHIA
                </button>
                <button onclick="downloadAuditPdf('${v.id}','${(v.name||'').replace(/'/g,'')}',${dnd},${parseFloat(v.speed||0)},'${v.port_node||''}')" style="
                    width:100%;padding:6px;background:rgba(0,255,153,0.06);
                    border:1px solid rgba(0,255,153,0.3);color:#00ff99;border-radius:6px;
                    font-size:0.65rem;font-weight:800;letter-spacing:1px;margin-top:5px;
                    text-transform:uppercase;cursor:pointer;transition:all 0.2s;
                " onmouseover="this.style.background='rgba(0,255,153,0.15)'"
                   onmouseout="this.style.background='rgba(0,255,153,0.06)'">
                    ⬇ DESCARGAR CERTIFICADO PDF
                </button>
            </div>
        `)
        .addTo(map);
}

function auditFromPopup() {
    if (activePopup) { activePopup.remove(); activePopup = null; }
    if (typeof agentPanelOpen !== 'undefined' && !agentPanelOpen) toggleAgentsPanel();
    setTimeout(() => { if (typeof runAgentAudit === 'function') runAgentAudit(); }, 300);
}

async function downloadAuditPdf(id, name, dnd, speed, portNode) {
    if (activePopup) { activePopup.remove(); activePopup = null; }
    setArhiaStatus('vessel', '⬇ Generando certificado PDF — ' + name, 'PDF');
    showToast('Generando Certificado ARHIA para ' + name + '...');
    try {
        const res = await fetch('/api/audit-vessel/pdf', {
            method: 'POST',
            headers: AUTH_HEADERS,
            body: JSON.stringify({ vessel_id: id, vessel_name: name, dnd_current: dnd, vessel_speed: speed, port_node: portNode || null }),
        });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const blob = await res.blob();
        const url  = URL.createObjectURL(blob);
        const a    = document.createElement('a');
        a.href     = url;
        a.download = 'ARHIA_Audit_' + name.replace(/ /g, '_') + '.pdf';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        setArhiaStatus('complete', '✓ Certificado descargado — ' + name, 'PDF OK');
        setTimeout(() => setArhiaStatus('idle', 'Monitoreando — sin auditoría activa', 'IDLE'), 5000);
    } catch (e) {
        showToast('Error generando PDF: ' + e.message);
        setArhiaStatus('idle', 'Monitoreando — sin auditoría activa', 'IDLE');
    }
}

// --- AUDITORÍA ---
async function executeAudit(id, name, speed, dnd) {
    if (activePopup) { activePopup.remove(); activePopup = null; }
    setArhiaStatus('vessel', '⚡ Auditando barco — ' + name, 'AUDITANDO');
    showToast(`Iniciando Auditoría ARHIA para ${name}...`);

    const agents  = ['sae', 'rad', 'hil', 'ban', 'cfo', 'gov'];
    const roiCard = document.getElementById('roi-card');
    roiCard.classList.add('updating');

    for (const agent of agents) {
        const el = document.getElementById(`agent-${agent}`);
        el.classList.add('processing');
        await new Promise(r => setTimeout(r, 900));
        el.classList.remove('processing');
        el.classList.add('complete');
    }

    try {
        const res = await fetch(AUDIT_URL, {
            method: 'POST',
            headers: AUTH_HEADERS,
            body: JSON.stringify({ vessel_id: id, vessel_name: name, dnd_current: dnd, vessel_speed: speed, port_node: null }),
        });
        const result = await res.json();
        document.getElementById('roi-val').innerText = `$${parseFloat(result.financial_savings || 0).toLocaleString()}`;
        document.getElementById('roi-sub').innerText = `CFO mitigó riesgo para ${name}`;
        showToast(`Auditoría completa: $${result.financial_savings} mitigados`);
    } catch (e) {
        showToast('Error en auditoría táctica');
    }

    roiCard.classList.remove('updating');
}

// --- ARHIA STATUS BAR ---
function setArhiaStatus(state, text, badge) {
    const bar   = document.getElementById('arhia-status-bar');
    const val   = document.getElementById('arhia-status-value');
    const bdg   = document.getElementById('arhia-status-badge');
    if (!bar) return;
    bar.className = 'arhia-status ' + state;
    if (val) val.textContent = text;
    if (bdg) bdg.textContent = badge;
}

// --- TOAST ---
function showToast(msg) {
    const box = document.getElementById('notification-box');
    const t   = document.createElement('div');
    t.className = 'toast';
    t.innerText = `[LOG] ${msg}`;
    box.appendChild(t);
    setTimeout(() => t.remove(), 4000);
}

// --- SELECTORES PAÍS / PUERTO ---
function initPortSelectors() {
    const countryEl = document.getElementById('country-select');
    Object.entries(WORLD_PORTS).forEach(([code, country]) => {
        const opt = document.createElement('option');
        opt.value = code;
        opt.textContent = `${country.flag} ${country.name}`;
        countryEl.appendChild(opt);
    });
    // NO preseleccionar aquí — lo hace restoreSavedState
}

function onCountryChange() {
    const countryCode = document.getElementById('country-select').value;
    const portEl = document.getElementById('port-select');

    // MUNDO — vista global, ocultar selector de puerto
    if (countryCode === 'WORLD') {
        portEl.style.display = 'none';
        portEl.innerHTML = '<option value="WORLD">— Puerto —</option>';
        activePortFilter = null;
        document.getElementById('node-name').innerText = 'GLOBAL MARITIME WATCH';
        map.flyTo({ center: [0, 20], zoom: 2, duration: 1500 });
        clearAllPentagons();
        applyPortFilter();
        stopTrailsPolling();
        localStorage.removeItem('portmas_country');
        localStorage.removeItem('portmas_port');
        return;
    }

    // Sin país seleccionado → ocultar selector de puerto y volver a global
    if (!countryCode || !WORLD_PORTS[countryCode]) {
        portEl.style.display = 'none';
        portEl.innerHTML = '<option value="WORLD">— Puerto —</option>';
        activePortFilter = null;
        document.getElementById('node-name').innerText = 'GLOBAL MARITIME WATCH';
        map.flyTo({ center: [0, 20], zoom: 2, duration: 1500 });
        clearAllPentagons();
        applyPortFilter();
        localStorage.removeItem('portmas_country');
        localStorage.removeItem('portmas_port');
        return;
    }

    // Hay país → mostrar selector de puerto y poblarlo
    portEl.style.display = '';
    portEl.innerHTML = '<option value="WORLD">— Puerto —</option>';
    const ports = WORLD_PORTS[countryCode].ports;
    Object.entries(ports).forEach(([code, port]) => {
        const opt = document.createElement('option');
        opt.value = `${countryCode}:${code}`;
        opt.textContent = `⚓ ${port.name}`;
        portEl.appendChild(opt);
    });

    // Guardar país y volar al país (sin puerto específico aún)
    localStorage.setItem('portmas_country', countryCode);
    localStorage.removeItem('portmas_port');
    activePortFilter = null;
    applyPortFilter();
}

// --- NAVEGACIÓN DE PUERTOS ---
function panToPort() {
    const val = document.getElementById('port-select').value;

    if (val === 'WORLD') {
        activePortFilter = null;
        document.getElementById('node-name').innerText = 'GLOBAL MARITIME WATCH';
        map.flyTo({ center: [0, 20], zoom: 2, duration: 2000 });
        clearAllPentagons();
        applyPortFilter();
        stopTrailsPolling();
        localStorage.removeItem('portmas_port');
        localStorage.removeItem('portmas_country');
        return;
    }

    const [countryCode, portCode] = val.split(':');
    const port = WORLD_PORTS[countryCode]?.ports[portCode];
    if (!port) return;

    activePortFilter = val;
    document.getElementById('node-name').innerText =
        `${WORLD_PORTS[countryCode].flag} ${WORLD_PORTS[countryCode].name} — ${port.name}`;

    map.flyTo({ center: [port.lon, port.lat], zoom: port.zoom, duration: 2000 });
    highlightPentagon(countryCode, portCode);
    applyPortFilter();

    // Guardar estado
    localStorage.setItem('portmas_port',    val);
    localStorage.setItem('portmas_country', countryCode);

    // Iniciar polling de trayectorias para esta zona
    startTrailsPolling(portCode);
}

// --- PENTÁGONOS ---
function buildAllPentagonsGeoJSON() {
    const features = [];
    Object.entries(WORLD_PORTS).forEach(([countryCode, country]) => {
        Object.entries(country.ports).forEach(([portCode, port]) => {
            features.push({
                type: 'Feature',
                properties: {
                    id: `${countryCode}:${portCode}`,
                    name: port.name,
                    country: country.name,
                    flag: country.flag,
                    active: false,
                },
                geometry: { type: 'Polygon', coordinates: [port.pentagon] }
            });
        });
    });
    return { type: 'FeatureCollection', features };
}

function highlightPentagon(countryCode, portCode) {
    const selectedId = `${countryCode}:${portCode}`;
    const source = map.getSource('port-zone');
    if (!source) return;
    const data = buildAllPentagonsGeoJSON();
    data.features.forEach(f => {
        f.properties.active = f.properties.id === selectedId;
    });
    source.setData(data);
}

function clearAllPentagons() {
    const source = map.getSource('port-zone');
    if (source) source.setData(buildAllPentagonsGeoJSON());
}

// --- INIT ---
loadModeBadge();
initMap();

// --- RESTAURAR ESTADO GUARDADO ---
// Única fuente de verdad para el estado inicial del mapa.
// Se llama desde map.on('load') después de initPortSelectors().
function restoreSavedState() {
    const savedCountry = localStorage.getItem('portmas_country'); // null si nunca se eligió
    const savedPort    = localStorage.getItem('portmas_port');
    const countryEl    = document.getElementById('country-select');
    const portEl       = document.getElementById('port-select');

    if (!savedCountry || savedCountry === 'WORLD') {
        portEl.style.display = 'none';
        activePortFilter = null;
        document.getElementById('node-name').innerText = 'GLOBAL MARITIME WATCH';
        applyPortFilter();
        return;
    }

    // Restaurar país
    countryEl.value = savedCountry;
    portEl.style.display = '';
    portEl.innerHTML = '<option value="WORLD">— Puerto —</option>';
    const ports = WORLD_PORTS[savedCountry]?.ports || {};
    Object.entries(ports).forEach(([code, port]) => {
        const opt = document.createElement('option');
        opt.value = `${savedCountry}:${code}`;
        opt.textContent = `⚓ ${port.name}`;
        portEl.appendChild(opt);
    });

    if (savedPort && savedPort !== 'WORLD') {
        portEl.value = savedPort;
        const [countryCode, portCode] = savedPort.split(':');
        const port = WORLD_PORTS[countryCode]?.ports[portCode];
        if (port) {
            activePortFilter = savedPort;
            document.getElementById('node-name').innerText =
                `${WORLD_PORTS[countryCode].flag} ${WORLD_PORTS[countryCode].name} — ${port.name}`;
            map.flyTo({ center: [port.lon, port.lat], zoom: port.zoom, duration: 0 });
            highlightPentagon(countryCode, portCode);
        }
    } else {
        activePortFilter = null;
        document.getElementById('node-name').innerText = 'GLOBAL MARITIME WATCH';
    }

    applyPortFilter();
}
// --- SELECCIÓN SIN OPACIDAD — solo resalta el seleccionado ---
function selectVesselCard(selectedId) {
    document.querySelectorAll('#v-list .v-card').forEach(card => {
        if (card.dataset.id === String(selectedId)) {
            card.classList.add('selected');
        } else {
            card.classList.remove('selected');
        }
        // Nunca opacar — el usuario necesita ver todos los barcos
        card.classList.remove('dimmed');
    });
}

// --- TOGGLE SIDEBAR (mobile) ---
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}

