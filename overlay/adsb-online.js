(() => {
    const toggle = document.getElementById('adsb-online-toggle');
    const status = document.getElementById('adsb-online-status');
    const legend = document.getElementById('adsb-source-legend');
    const locate = document.getElementById('adsb-online-locate');
    let layer;
    let lastOnline = [];
    let operators;
    let busy = false;
    let lastCount;
    const silhouettes = [
        { name: 'turboprop', size: 20 },
        { name: 'narrowbody', size: 24 },
        { name: 'widebody', size: 29 },
        { name: 'very-heavy', size: 34 },
    ];
    let sprites;

    function silhouetteIndex(type) {
        if (/^(?:A38|B74)/.test(type)) return 3;
        if (/^(?:A3[0135]|B76|B77|B78|DC10|MD11|IL96)/.test(type)) return 2;
        if (/^(?:AT[457]|DH8|SF34|SB20|JS[34]|B190|E120)/.test(type)) return 0;
        return 1;
    }

    async function loadSprites() {
        const sheet = new Image();
        sheet.src = 'images/adsb-online-aircraft.png';
        await sheet.decode();
        const cellWidth = sheet.naturalWidth / 2;
        const cellHeight = sheet.naturalHeight / 2;
        return silhouettes.map((_, index) => {
            const cell = document.createElement('canvas');
            cell.width = cell.height = 96;
            const context = cell.getContext('2d');
            context.imageSmoothingQuality = 'high';
            context.drawImage(sheet, index % 2 * cellWidth, Math.floor(index / 2) * cellHeight,
                cellWidth, cellHeight, 0, 0, cell.width, cell.height);
            return cell;
        });
    }

    function setEnabled() {
        legend.classList.toggle('adsb-online-hidden', !toggle.checked);
        layer?.setVisible(toggle.checked);
        if (!toggle.checked) {
            status.textContent = '在线航班已关闭。';
            locate.hidden = true;
        }
    }

    function updateViewportStatus() {
        if (!toggle.checked || lastCount === undefined) return;
        const extent = OLMap.getView().calculateExtent(OLMap.getSize());
        const features = layer.getSource().getFeatures();
        const [west, south, east, north] = extent;
        const visible = features.filter(feature => {
            const [x, y] = feature.getGeometry().getCoordinates();
            return x >= west && x <= east && y >= south && y <= north;
        }).length;
        status.textContent = `FlightRadarAPI · 返回 ${lastCount} 个目标 · 可显示 ${features.length} 架在线航班 · 当前画面 ${visible} 架`;
        locate.hidden = features.length === 0 || visible === features.length;
    }

    async function json(url) {
        const response = await fetch(url, {cache: 'no-store', signal: AbortSignal.timeout(12000)});
        if (!response.ok) throw new Error('Request failed');
        return response.json();
    }

    async function render() {
        const local = await json('data/aircraft.json');
        const localIds = new Set(local.aircraft
            .filter(a => Number.isFinite(a.lat) && Number.isFinite(a.lon) && a.seen_pos < 60)
            .map(a => String(a.hex).toLowerCase()));
        const features = lastOnline.filter(a => !localIds.has(a.hex.toLowerCase())).map(a => {
            const feature = new ol.Feature(new ol.geom.Point(ol.proj.fromLonLat([a.lon, a.lat])));
            const type = a.aircraft_type || '';
            const index = silhouetteIndex(type);
            const silhouette = silhouettes[index];
            const regionalJet = /^(?:CRJ|E1[3479]|E7[057]|E29[05]|F[057]|SU95|AJ27|C909)/.test(type);
            const size = regionalJet ? 20 : silhouette.size;
            feature.setProperties({ aircraftType: type, silhouette: regionalJet ? 'regional-jet' : silhouette.name });
            const styles = [
                new ol.style.Style({
                    image: new ol.style.Icon({
                        img: window.adsbAltitudeSprite(sprites[index], a.altitude_ft),
                        scale: size / 70,
                        declutterMode: 'none',
                        rotateWithView: true,
                        rotation: Number.isFinite(a.heading) ? a.heading * Math.PI / 180 : 0,
                    }),
                }),
                new ol.style.Style({
                    text: new ol.style.Text({
                        text: (a.flight || a.number).trim(), offsetX: size / 2 + 4, offsetY: 6, textAlign: 'left',
                        font: 'bold 12px sans-serif',
                        fill: new ol.style.Fill({color: '#f5f8ff'}),
                        stroke: new ol.style.Stroke({color: '#172637', width: 3}),
                    }),
                }),
            ];
            const flag = window.adsbFlagStyle?.(a.hex, size + 5, 1);
            if (flag) styles.push(flag);
            feature.setStyle(styles);
            return feature;
        });
        layer.getSource().clear();
        layer.getSource().addFeatures(features);
        updateViewportStatus();
    }

    async function update() {
        if (!toggle.checked || !layer || busy) return;
        busy = true;
        try {
            sprites ??= await loadSprites();
            operators ??= await json('db2/operators.js');
            const payload = await json('http://127.0.0.1:8769/online-aircraft');
            if (!payload.ok) {
                const messages = {
                    'station-unconfigured': '请先配置接收站经纬度。',
                    'sdk-unavailable': 'FlightRadarAPI 未安装，请重新运行安装脚本。',
                };
                throw new Error(messages[payload.reason] || 'FlightRadarAPI 暂未返回数据，本机接收照常显示。');
            }
            lastCount = payload.aircraft.length;
            lastOnline = payload.aircraft.filter(a => {
                const flight = typeof a.flight === 'string' ? a.flight.trim().toUpperCase() : '';
                const scheduled = /^[A-Z]{3}$/.test(a.airline_icao || '')
                    && /^[A-Z0-9]{2}\d/.test(a.number || '');
                const knownCallsign = /^[A-Z]{3}[0-9]/.test(flight)
                    && Object.hasOwn(operators, flight.slice(0, 3));
                return typeof a.hex === 'string' && Number.isFinite(a.lat) && Number.isFinite(a.lon)
                    && Number.isFinite(a.seen_pos) && a.seen_pos < 60
                    && (scheduled || knownCallsign);
            });
            if (toggle.checked) await render();
        } catch (error) {
            lastCount = undefined;
            locate.hidden = true;
            lastOnline = [];
            layer.getSource().clear();
            if (toggle.checked) status.textContent = error.message.startsWith('FlightRadarAPI') || error.message.startsWith('请先')
                ? error.message : '在线航班接口暂不可用，本机接收照常显示。';
        } finally {
            busy = false;
        }
    }

    toggle.addEventListener('change', () => { setEnabled(); update(); });
    locate.onclick = () => {
        if (layer.getSource().isEmpty()) return;
        OLMap.getView().fit(layer.getSource().getExtent(), {
            duration: 350, maxZoom: 10, padding: [60, 80, 60, 80],
        });
    };
    const ready = setInterval(() => {
        if (!OLMap) return;
        clearInterval(ready);
        layer = new ol.layer.Vector({name: 'adsb-online', source: new ol.source.Vector(), declutter: true, zIndex: 190});
        OLMap.addLayer(layer);
        OLMap.on('moveend', updateViewportStatus);
        setEnabled();
        update();
        setInterval(update, 30000);
    }, 300);
})();
