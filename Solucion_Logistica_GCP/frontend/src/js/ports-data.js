/* ==============================================================================
   ARCHIVO: ports-data.js — BASE DE DATOS DE PUERTOS MUNDIALES PORT-MAS v3.0
   CONTIENE: DEFINICIÓN DE 30+ PUERTOS EN 14 PAÍSES CON COORDENADAS Y PENTÁGONOS
   SIRVE PARA: ALIMENTAR LOS SELECTORES DE PAÍS/PUERTO Y LOS POLÍGONOS DE VIGILANCIA
   ============================================================================== */

/**
 * PORT-MAS v3.0 — Base de datos de puertos mundiales
 * Cada puerto tiene un pentágono de vigilancia centrado en el puerto
 * Radio aproximado: ~150-200km para ver barcos en tránsito
 */

// Genera un pentágono regular centrado en [lon, lat] con radio en grados
function makePentagon(lon, lat, radiusDeg) {
    const pts = [];
    for (let i = 0; i <= 5; i++) {
        const angle = (Math.PI * 2 * i) / 5 - Math.PI / 2;
        pts.push([
            parseFloat((lon + radiusDeg * Math.cos(angle)).toFixed(4)),
            parseFloat((lat + radiusDeg * Math.sin(angle)).toFixed(4))
        ]);
    }
    pts.push(pts[0]); // cerrar
    return pts;
}

const R = 0.6; // Radio por defecto — se sobreescribe desde /api/config

// Cargar radio desde config del servidor
fetch('/api/config')
    .then(r => r.json())
    .then(d => {
        const r = d?.map?.pentagon_radius_deg;
        if (r && typeof r === 'number') {
            // Regenerar pentágonos con el radio del servidor
            Object.values(WORLD_PORTS).forEach(country => {
                Object.values(country.ports).forEach(port => {
                    port.pentagon = makePentagon(port.lon, port.lat, r);
                });
            });
        }
    })
    .catch(() => {});

const WORLD_PORTS = {
    // ══════════════════════════════════════════
    // COLOMBIA
    // ══════════════════════════════════════════
    "CO": {
        name: "Colombia",
        flag: "🇨🇴",
        ports: {
            "BAQ": { name: "Barranquilla",   lat: 11.10, lon: -74.85, zoom: 8, pentagon: makePentagon(-74.85, 11.10, R) },
            "CTG": { name: "Cartagena",      lat: 10.32, lon: -75.52, zoom: 8, pentagon: makePentagon(-75.52, 10.32, R) },
            "SMR": { name: "Santa Marta",    lat: 11.24, lon: -74.21, zoom: 8, pentagon: makePentagon(-74.21, 11.24, R) },
            "BUN": { name: "Buenaventura",   lat:  3.86, lon: -77.08, zoom: 8, pentagon: makePentagon(-77.08,  3.86, R) },
        }
    },
    // ══════════════════════════════════════════
    // PANAMÁ
    // ══════════════════════════════════════════
    "PA": {
        name: "Panamá",
        flag: "🇵🇦",
        ports: {
            "PTY": { name: "Balboa / Canal",  lat:  8.95, lon: -79.57, zoom: 7, pentagon: makePentagon(-79.57,  8.95, R) },
            "COL": { name: "Colón / Cristóbal",lat: 9.36, lon: -79.90, zoom: 7, pentagon: makePentagon(-79.90,  9.36, R) },
        }
    },
    // ══════════════════════════════════════════
    // BRASIL
    // ══════════════════════════════════════════
    "BR": {
        name: "Brasil",
        flag: "🇧🇷",
        ports: {
            "SSZ": { name: "Santos",          lat: -23.95, lon: -46.33, zoom: 7, pentagon: makePentagon(-46.33, -23.95, R) },
            "RIO": { name: "Río de Janeiro",  lat: -22.88, lon: -43.18, zoom: 7, pentagon: makePentagon(-43.18, -22.88, R) },
            "ITJ": { name: "Itajaí",          lat: -26.90, lon: -48.66, zoom: 7, pentagon: makePentagon(-48.66, -26.90, R) },
        }
    },
    // ══════════════════════════════════════════
    // ESTADOS UNIDOS
    // ══════════════════════════════════════════
    "US": {
        name: "Estados Unidos",
        flag: "🇺🇸",
        ports: {
            "LAX": { name: "Los Ángeles / Long Beach", lat: 33.75, lon: -118.22, zoom: 7, pentagon: makePentagon(-118.22, 33.75, R) },
            "NYC": { name: "Nueva York / Newark",      lat: 40.65, lon: -74.10,  zoom: 7, pentagon: makePentagon(-74.10,  40.65, R) },
            "SAV": { name: "Savannah",                 lat: 32.08, lon: -81.10,  zoom: 7, pentagon: makePentagon(-81.10,  32.08, R) },
            "HOU": { name: "Houston",                  lat: 29.73, lon: -95.27,  zoom: 7, pentagon: makePentagon(-95.27,  29.73, R) },
            "MIA": { name: "Miami",                    lat: 25.77, lon: -80.19,  zoom: 7, pentagon: makePentagon(-80.19,  25.77, R) },
        }
    },
    // ══════════════════════════════════════════
    // PAÍSES BAJOS
    // ══════════════════════════════════════════
    "NL": {
        name: "Países Bajos",
        flag: "🇳🇱",
        ports: {
            "RTM": { name: "Rotterdam",       lat: 51.92, lon:  4.48, zoom: 7, pentagon: makePentagon( 4.48, 51.92, R) },
        }
    },
    // ══════════════════════════════════════════
    // ALEMANIA
    // ══════════════════════════════════════════
    "DE": {
        name: "Alemania",
        flag: "🇩🇪",
        ports: {
            "HAM": { name: "Hamburgo",        lat: 53.55, lon:  9.99, zoom: 7, pentagon: makePentagon( 9.99, 53.55, R) },
            "BRE": { name: "Bremen",          lat: 53.08, lon:  8.80, zoom: 7, pentagon: makePentagon( 8.80, 53.08, R) },
        }
    },
    // ══════════════════════════════════════════
    // NORUEGA
    // ══════════════════════════════════════════
    "NO": {
        name: "Noruega",
        flag: "🇳🇴",
        ports: {
            "BGO": { name: "Bergen",          lat: 60.39, lon:  5.32, zoom: 7, pentagon: makePentagon( 5.32, 60.39, R) },
            "OSL": { name: "Oslo",            lat: 59.91, lon: 10.75, zoom: 7, pentagon: makePentagon(10.75, 59.91, R) },
            "TRD": { name: "Trondheim",       lat: 63.43, lon: 10.40, zoom: 7, pentagon: makePentagon(10.40, 63.43, R) },
            "SVG": { name: "Stavanger",       lat: 58.97, lon:  5.73, zoom: 7, pentagon: makePentagon( 5.73, 58.97, R) },
        }
    },
    // ══════════════════════════════════════════
    // CHINA
    // ══════════════════════════════════════════
    "CN": {
        name: "China",
        flag: "🇨🇳",
        ports: {
            "SHA": { name: "Shanghái",        lat: 31.23, lon: 121.47, zoom: 7, pentagon: makePentagon(121.47, 31.23, R) },
            "SZX": { name: "Shenzhen",        lat: 22.54, lon: 114.06, zoom: 7, pentagon: makePentagon(114.06, 22.54, R) },
            "NGB": { name: "Ningbo",          lat: 29.87, lon: 121.55, zoom: 7, pentagon: makePentagon(121.55, 29.87, R) },
            "TJN": { name: "Tianjin",         lat: 39.00, lon: 117.72, zoom: 7, pentagon: makePentagon(117.72, 39.00, R) },
        }
    },
    // ══════════════════════════════════════════
    // SINGAPUR
    // ══════════════════════════════════════════
    "SG": {
        name: "Singapur",
        flag: "🇸🇬",
        ports: {
            "SIN": { name: "Singapur",        lat:  1.26, lon: 103.82, zoom: 7, pentagon: makePentagon(103.82,  1.26, R) },
        }
    },
    // ══════════════════════════════════════════
    // COREA DEL SUR
    // ══════════════════════════════════════════
    "KR": {
        name: "Corea del Sur",
        flag: "🇰🇷",
        ports: {
            "PUS": { name: "Busan",           lat: 35.10, lon: 129.04, zoom: 7, pentagon: makePentagon(129.04, 35.10, R) },
        }
    },
    // ══════════════════════════════════════════
    // EMIRATOS ÁRABES
    // ══════════════════════════════════════════
    "AE": {
        name: "Emiratos Árabes",
        flag: "🇦🇪",
        ports: {
            "DXB": { name: "Dubái (Jebel Ali)", lat: 25.01, lon: 55.06, zoom: 7, pentagon: makePentagon(55.06, 25.01, R) },
        }
    },
    // ══════════════════════════════════════════
    // ESPAÑA
    // ══════════════════════════════════════════
    "ES": {
        name: "España",
        flag: "🇪🇸",
        ports: {
            "BCN": { name: "Barcelona",       lat: 41.35, lon:  2.17, zoom: 7, pentagon: makePentagon( 2.17, 41.35, R) },
            "VLC": { name: "Valencia",        lat: 39.45, lon: -0.32, zoom: 7, pentagon: makePentagon(-0.32, 39.45, R) },
            "ALG": { name: "Algeciras",       lat: 36.13, lon: -5.45, zoom: 7, pentagon: makePentagon(-5.45, 36.13, R) },
        }
    },
    // ══════════════════════════════════════════
    // PERÚ
    // ══════════════════════════════════════════
    "PE": {
        name: "Perú",
        flag: "🇵🇪",
        ports: {
            "CAL": { name: "Callao / Lima",   lat: -12.05, lon: -77.15, zoom: 7, pentagon: makePentagon(-77.15, -12.05, R) },
        }
    },
    // ══════════════════════════════════════════
    // CHILE
    // ══════════════════════════════════════════
    "CL": {
        name: "Chile",
        flag: "🇨🇱",
        ports: {
            "IQQ": { name: "Iquique",         lat: -20.22, lon: -70.14, zoom: 7, pentagon: makePentagon(-70.14, -20.22, R) },
            "VAP": { name: "Valparaíso",      lat: -33.04, lon: -71.63, zoom: 7, pentagon: makePentagon(-71.63, -33.04, R) },
        }
    },
    // ══════════════════════════════════════════
    // MÉXICO
    // ══════════════════════════════════════════
    "MX": {
        name: "México",
        flag: "🇲🇽",
        ports: {
            "VER": { name: "Veracruz",        lat: 19.20, lon: -96.13, zoom: 7, pentagon: makePentagon(-96.13, 19.20, R) },
            "MZT": { name: "Manzanillo",      lat: 19.05, lon: -104.32,zoom: 7, pentagon: makePentagon(-104.32,19.05, R) },
        }
    },
};
