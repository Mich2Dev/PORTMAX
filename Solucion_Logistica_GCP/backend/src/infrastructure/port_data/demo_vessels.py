# ==============================================================================
# ARCHIVO: demo_vessels.py — DATOS DEMO DE BARCOS PORT-MAS v4.0
# CONTIENE: LISTA ESTÁTICA DE EMBARCACIONES EN PUERTOS GLOBALES
# SIRVE PARA: ALIMENTAR EL DASHBOARD EN MODO DEMO SIN CONEXIÓN AL STREAM AIS EN VIVO
# INCLUYE: Diferentes velocidades, estados y escenarios para testing completo
# ==============================================================================
DEMO_VESSELS_DATA = [
    # ══════════════════════════════════════════════════════════════════════════
    # COLOMBIA — PUERTOS DEL CARIBE
    # ══════════════════════════════════════════════════════════════════════════
    
    # ── BARRANQUILLA (BAQ) — Canal Bocas de Ceniza
    {"id":"735057580","name":"CAP SILVA",          "mmsi":"735057580","lat":11.106,"lon":-74.851,"speed":0.3,"course":195,"dnd_risk_score":0.85,"dnd_daily_potential":1020,"dnd_monthly_potential":30600,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BAQ"},
    {"id":"735123456","name":"MARITTIMO III",       "mmsi":"735123456","lat":11.082,"lon":-74.843,"speed":8.5,"course":175,"dnd_risk_score":0.25,"dnd_daily_potential":300, "dnd_monthly_potential":9000, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"BAQ"},
    {"id":"735001111","name":"ATLANTIC PIONEER",   "mmsi":"735001111","lat":11.058,"lon":-74.836,"speed":12.8,"course":185,"dnd_risk_score":0.10,"dnd_daily_potential":120, "dnd_monthly_potential":3600, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"BAQ"},
    {"id":"735002222","name":"MAGDALENA STAR",     "mmsi":"735002222","lat":11.130,"lon":-74.862,"speed":0.0,"course":0,  "dnd_risk_score":0.95,"dnd_daily_potential":1140,"dnd_monthly_potential":34200,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BAQ"},
    {"id":"735003333","name":"CARIBE FORTUNE",     "mmsi":"735003333","lat":11.155,"lon":-74.875,"speed":15.2,"course":170,"dnd_risk_score":0.05,"dnd_daily_potential":60,  "dnd_monthly_potential":1800, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"BAQ"},
    {"id":"735004444","name":"RIO GRANDE",         "mmsi":"735004444","lat":11.035,"lon":-74.828,"speed":0.2,"course":90, "dnd_risk_score":0.78,"dnd_daily_potential":936, "dnd_monthly_potential":28080,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BAQ"},
    {"id":"735005555","name":"BARRANQUILLA PRIDE", "mmsi":"735005555","lat":11.145,"lon":-74.868,"speed":6.8,"course":220,"dnd_risk_score":0.42,"dnd_daily_potential":504, "dnd_monthly_potential":15120,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"BAQ"},
    
    # ── CARTAGENA (CTG) — Bahía de Cartagena
    {"id":"636019825","name":"INDUSTRIAL ACE",     "mmsi":"636019825","lat":10.318,"lon":-75.538,"speed":0.1,"course":180,"dnd_risk_score":0.90,"dnd_daily_potential":1080,"dnd_monthly_potential":32400,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"CTG"},
    {"id":"636019826","name":"LIBRA COFFEE",       "mmsi":"636019826","lat":10.355,"lon":-75.558,"speed":0.2,"course":270,"dnd_risk_score":0.88,"dnd_daily_potential":1056,"dnd_monthly_potential":31680,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"CTG"},
    {"id":"636005555","name":"CARIBE TRADER",      "mmsi":"636005555","lat":10.290,"lon":-75.510,"speed":11.5,"course":350,"dnd_risk_score":0.12,"dnd_daily_potential":144, "dnd_monthly_potential":4320, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CTG"},
    {"id":"636006666","name":"BOCACHICO",          "mmsi":"636006666","lat":10.270,"lon":-75.490,"speed":0.0,"course":0,  "dnd_risk_score":0.92,"dnd_daily_potential":1104,"dnd_monthly_potential":33120,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"CTG"},
    {"id":"636007777","name":"SANTA CATALINA",     "mmsi":"636007777","lat":10.240,"lon":-75.470,"speed":14.1,"course":10, "dnd_risk_score":0.08,"dnd_daily_potential":96,  "dnd_monthly_potential":2880, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CTG"},
    {"id":"636008888","name":"MANZANILLO BAY",     "mmsi":"636008888","lat":10.380,"lon":-75.580,"speed":0.4,"course":220,"dnd_risk_score":0.72,"dnd_daily_potential":864, "dnd_monthly_potential":25920,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"CTG"},
    {"id":"636017777","name":"EMERALD QUEEN",      "mmsi":"636017777","lat":10.330,"lon":-75.545,"speed":7.5,"course":135,"dnd_risk_score":0.48,"dnd_daily_potential":576, "dnd_monthly_potential":17280,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"CTG"},
    {"id":"636018888","name":"CARTAGENA EXPRESS",  "mmsi":"636018888","lat":10.305,"lon":-75.525,"speed":0.1,"course":90, "dnd_risk_score":0.86,"dnd_daily_potential":1032,"dnd_monthly_potential":30960,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"CTG"},
    
    # ── SANTA MARTA (SMR) — Bahía de Santa Marta
    {"id":"636092588","name":"EL MONO M",          "mmsi":"636092588","lat":11.238,"lon":-74.208,"speed":9.5,"course":90, "dnd_risk_score":0.15,"dnd_daily_potential":180, "dnd_monthly_potential":5400, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"SMR"},
    {"id":"636019827","name":"SANTA MARTA EXPRESS","mmsi":"636019827","lat":11.248,"lon":-74.228,"speed":0.4,"course":200,"dnd_risk_score":0.80,"dnd_daily_potential":960, "dnd_monthly_potential":28800,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SMR"},
    {"id":"636009999","name":"SIERRA NEVADA",      "mmsi":"636009999","lat":11.228,"lon":-74.218,"speed":13.8,"course":270,"dnd_risk_score":0.18,"dnd_daily_potential":216, "dnd_monthly_potential":6480, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"SMR"},
    {"id":"636010101","name":"TAYRONA SPIRIT",     "mmsi":"636010101","lat":11.258,"lon":-74.238,"speed":0.0,"course":0,  "dnd_risk_score":0.88,"dnd_daily_potential":1056,"dnd_monthly_potential":31680,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SMR"},
    {"id":"636019999","name":"BANANA REPUBLIC",    "mmsi":"636019999","lat":11.268,"lon":-74.248,"speed":5.3,"course":180,"dnd_risk_score":0.52,"dnd_daily_potential":624, "dnd_monthly_potential":18720,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"SMR"},
    
    # ── BUENAVENTURA (BUN) — Canal de Buenaventura
    {"id":"735057581","name":"BUENAVENTURA STAR",  "mmsi":"735057581","lat":3.872, "lon":-77.068,"speed":0.0,"course":0,  "dnd_risk_score":0.95,"dnd_daily_potential":1140,"dnd_monthly_potential":34200,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BUN"},
    {"id":"636019828","name":"PACIFICO TRADER",    "mmsi":"636019828","lat":3.858, "lon":-77.082,"speed":8.8,"course":45, "dnd_risk_score":0.35,"dnd_daily_potential":420, "dnd_monthly_potential":12600,"active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"BUN"},
    {"id":"636011111","name":"ANCHICAYA",          "mmsi":"636011111","lat":3.845, "lon":-77.095,"speed":0.3,"course":315,"dnd_risk_score":0.82,"dnd_daily_potential":984, "dnd_monthly_potential":29520,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BUN"},
    {"id":"636012222","name":"TUMACO PRIDE",       "mmsi":"636012222","lat":3.888, "lon":-77.055,"speed":12.5,"course":200,"dnd_risk_score":0.10,"dnd_daily_potential":120, "dnd_monthly_potential":3600, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"BUN"},
    {"id":"636020111","name":"PACIFIC GLORY",      "mmsi":"636020111","lat":3.865, "lon":-77.075,"speed":0.2,"course":270,"dnd_risk_score":0.84,"dnd_daily_potential":1008,"dnd_monthly_potential":30240,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"BUN"},
    
    # ── CARIBE — En tránsito hacia Colombia
    {"id":"636013333","name":"MSC COLOMBIA",       "mmsi":"636013333","lat":12.500,"lon":-75.200,"speed":18.2,"course":195,"dnd_risk_score":0.05,"dnd_daily_potential":60, "dnd_monthly_potential":1800, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CARIBE_CO"},
    {"id":"636014444","name":"EVER GIVEN II",      "mmsi":"636014444","lat":13.100,"lon":-76.800,"speed":16.8,"course":180,"dnd_risk_score":0.08,"dnd_daily_potential":96, "dnd_monthly_potential":2880, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CARIBE_CO"},
    {"id":"636015555","name":"MAERSK BOGOTA",      "mmsi":"636015555","lat":11.800,"lon":-77.500,"speed":17.5,"course":160,"dnd_risk_score":0.12,"dnd_daily_potential":144,"dnd_monthly_potential":4320, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CARIBE_CO"},
    {"id":"636016666","name":"CMA CGM CARIBE",     "mmsi":"636016666","lat":12.200,"lon":-74.100,"speed":19.0,"course":210,"dnd_risk_score":0.06,"dnd_daily_potential":72, "dnd_monthly_potential":2160, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"CARIBE_CO"},
    
    # ══════════════════════════════════════════════════════════════════════════
    # USA — MIAMI (MIA)
    # ══════════════════════════════════════════════════════════════════════════
    {"id":"367123456","name":"MIAMI QUEEN",        "mmsi":"367123456","lat":25.775, "lon":-80.165,"speed":0.0,"course":0,  "dnd_risk_score":0.92,"dnd_daily_potential":1104,"dnd_monthly_potential":33120,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"MIA"},
    {"id":"367234567","name":"FLORIDA STAR",       "mmsi":"367234567","lat":25.785, "lon":-80.175,"speed":0.3,"course":90, "dnd_risk_score":0.80,"dnd_daily_potential":960, "dnd_monthly_potential":28800,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"MIA"},
    {"id":"367345678","name":"BISCAYNE BAY",       "mmsi":"367345678","lat":25.795, "lon":-80.185,"speed":8.5,"course":180,"dnd_risk_score":0.45,"dnd_daily_potential":540, "dnd_monthly_potential":16200,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"MIA"},
    {"id":"367456789","name":"EVERGLADES TRADER",  "mmsi":"367456789","lat":25.805, "lon":-80.195,"speed":13.2,"course":270,"dnd_risk_score":0.15,"dnd_daily_potential":180, "dnd_monthly_potential":5400, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"MIA"},
    {"id":"367567890","name":"SOUTH BEACH",        "mmsi":"367567890","lat":25.765, "lon":-80.155,"speed":0.1,"course":45, "dnd_risk_score":0.88,"dnd_daily_potential":1056,"dnd_monthly_potential":31680,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"MIA"},
    {"id":"367678901","name":"OCEAN DRIVE",        "mmsi":"367678901","lat":25.755, "lon":-80.145,"speed":15.5,"course":135,"dnd_risk_score":0.08,"dnd_daily_potential":96,  "dnd_monthly_potential":2880, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"MIA"},
    {"id":"367789012","name":"KEY WEST EXPRESS",   "mmsi":"367789012","lat":25.745, "lon":-80.135,"speed":0.4,"course":225,"dnd_risk_score":0.75,"dnd_daily_potential":900, "dnd_monthly_potential":27000,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"MIA"},
    
    # ══════════════════════════════════════════════════════════════════════════
    # NETHERLANDS — ROTTERDAM (RTM)
    # ══════════════════════════════════════════════════════════════════════════
    {"id":"244123456","name":"ROTTERDAM PRIDE",    "mmsi":"244123456","lat":51.905, "lon":4.485,  "speed":0.0,"course":0,  "dnd_risk_score":0.90,"dnd_daily_potential":1080,"dnd_monthly_potential":32400,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"RTM"},
    {"id":"244234567","name":"MAAS RIVER",         "mmsi":"244234567","lat":51.915, "lon":4.495,  "speed":0.2,"course":180,"dnd_risk_score":0.82,"dnd_daily_potential":984, "dnd_monthly_potential":29520,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"RTM"},
    {"id":"244345678","name":"EUROMAX STAR",       "mmsi":"244345678","lat":51.925, "lon":4.505,  "speed":9.8,"course":90, "dnd_risk_score":0.38,"dnd_daily_potential":456, "dnd_monthly_potential":13680,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"RTM"},
    {"id":"244456789","name":"DUTCH FORTUNE",      "mmsi":"244456789","lat":51.935, "lon":4.515,  "speed":14.2,"course":270,"dnd_risk_score":0.12,"dnd_daily_potential":144, "dnd_monthly_potential":4320, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"RTM"},
    {"id":"244567890","name":"HOLLAND TRADER",     "mmsi":"244567890","lat":51.895, "lon":4.475,  "speed":0.3,"course":45, "dnd_risk_score":0.78,"dnd_daily_potential":936, "dnd_monthly_potential":28080,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"RTM"},
    {"id":"244678901","name":"NORTH SEA QUEEN",    "mmsi":"244678901","lat":51.885, "lon":4.465,  "speed":16.8,"course":135,"dnd_risk_score":0.05,"dnd_daily_potential":60,  "dnd_monthly_potential":1800, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"RTM"},
    {"id":"244789012","name":"RHINE EXPRESS",      "mmsi":"244789012","lat":51.945, "lon":4.525,  "speed":0.1,"course":315,"dnd_risk_score":0.86,"dnd_daily_potential":1032,"dnd_monthly_potential":30960,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"RTM"},
    
    # ══════════════════════════════════════════════════════════════════════════
    # CHINA — SHANGHAI (SHA)
    # ══════════════════════════════════════════════════════════════════════════
    {"id":"413123456","name":"SHANGHAI DRAGON",    "mmsi":"413123456","lat":31.235, "lon":121.505,"speed":0.0,"course":0,  "dnd_risk_score":0.94,"dnd_daily_potential":1128,"dnd_monthly_potential":33840,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SHA"},
    {"id":"413234567","name":"YANGTZE STAR",       "mmsi":"413234567","lat":31.245, "lon":121.515,"speed":0.4,"course":90, "dnd_risk_score":0.76,"dnd_daily_potential":912, "dnd_monthly_potential":27360,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SHA"},
    {"id":"413345678","name":"PUDONG EXPRESS",     "mmsi":"413345678","lat":31.255, "lon":121.525,"speed":10.1,"course":180,"dnd_risk_score":0.32,"dnd_daily_potential":384, "dnd_monthly_potential":11520,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"SHA"},
    {"id":"413456789","name":"EAST CHINA SEA",     "mmsi":"413456789","lat":31.265, "lon":121.535,"speed":15.8,"course":270,"dnd_risk_score":0.10,"dnd_daily_potential":120, "dnd_monthly_potential":3600, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"SHA"},
    {"id":"413567890","name":"BUND TRADER",        "mmsi":"413567890","lat":31.225, "lon":121.495,"speed":0.2,"course":45, "dnd_risk_score":0.84,"dnd_daily_potential":1008,"dnd_monthly_potential":30240,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SHA"},
    
    # ══════════════════════════════════════════════════════════════════════════
    # SINGAPORE (SIN)
    # ══════════════════════════════════════════════════════════════════════════
    {"id":"563123456","name":"SINGAPORE LION",     "mmsi":"563123456","lat":1.265,  "lon":103.825,"speed":0.0,"course":0,  "dnd_risk_score":0.91,"dnd_daily_potential":1092,"dnd_monthly_potential":32760,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SIN"},
    {"id":"563234567","name":"MERLION STAR",       "mmsi":"563234567","lat":1.275,  "lon":103.835,"speed":0.3,"course":180,"dnd_risk_score":0.79,"dnd_daily_potential":948, "dnd_monthly_potential":28440,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SIN"},
    {"id":"563345678","name":"SENTOSA TRADER",     "mmsi":"563345678","lat":1.285,  "lon":103.845,"speed":8.6,"course":90, "dnd_risk_score":0.44,"dnd_daily_potential":528, "dnd_monthly_potential":15840,"active_agent":"HIL","status":"YELLOW","source":"DEMO","port_node":"SIN"},
    {"id":"563456789","name":"STRAITS EXPRESS",    "mmsi":"563456789","lat":1.295,  "lon":103.855,"speed":14.9,"course":270,"dnd_risk_score":0.11,"dnd_daily_potential":132, "dnd_monthly_potential":3960, "active_agent":"SAE","status":"GREEN","source":"DEMO","port_node":"SIN"},
    {"id":"563567890","name":"MARINA BAY",         "mmsi":"563567890","lat":1.255,  "lon":103.815,"speed":0.1,"course":45, "dnd_risk_score":0.87,"dnd_daily_potential":1044,"dnd_monthly_potential":31320,"active_agent":"RAD","status":"RED",  "source":"DEMO","port_node":"SIN"},
]
