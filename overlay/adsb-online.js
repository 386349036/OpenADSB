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

    function setEnabled() {
        window.adsbSourceColors = toggle.checked;
        legend.hidden = !toggle.checked;
        layer?.setVisible(toggle.checked);
        if (typeof refreshFeatures === 'function' && OLMap) refreshFeatures();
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
        status.textContent = `接口返回 ${lastCount} 个目标 · 可显示 ${features.length} 架在线航班 · 当前画面 ${visible} 架`;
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
            feature.setStyle([
                new ol.style.Style({
                    image: new ol.style.Circle({
                        radius: 5, declutterMode: 'none',
                        fill: new ol.style.Fill({color: '#F37A2A'}),
                        stroke: new ol.style.Stroke({color: '#733116', width: 1.5}),
                    }),
                }),
                new ol.style.Style({
                    text: new ol.style.Text({
                        text: a.flight.trim(), offsetX: 9, offsetY: 7, textAlign: 'left',
                        font: 'bold 12px sans-serif',
                        fill: new ol.style.Fill({color: '#8B380E'}),
                        stroke: new ol.style.Stroke({color: '#fff', width: 3}),
                    }),
                }),
            ]);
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
            operators ??= await json('db2/operators.js');
            const payload = await json('http://127.0.0.1:8769/online-aircraft');
            if (payload.reason === 'station-unconfigured') {
                lastCount = undefined;
                lastOnline = [];
                locate.hidden = true;
                layer.getSource().clear();
                if (toggle.checked) status.textContent = '请先配置接收站经纬度，再查询在线航班。';
                return;
            }
            if (!payload.ok) throw new Error('Online feed unavailable');
            lastCount = payload.aircraft.length;
            lastOnline = payload.aircraft.filter(a => {
                const flight = typeof a.flight === 'string' ? a.flight.trim().toUpperCase() : '';
                return typeof a.hex === 'string' && Number.isFinite(a.lat) && Number.isFinite(a.lon)
                    && Number.isFinite(a.seen_pos) && a.seen_pos < 60
                    && !(a.dbFlags & 1) && /^[A-Z]{3}[0-9]/.test(flight)
                    && Object.hasOwn(operators, flight.slice(0, 3));
            });
            if (toggle.checked) await render();
        } catch {
            lastCount = undefined;
            locate.hidden = true;
            lastOnline = [];
            layer.getSource().clear();
            if (toggle.checked) status.textContent = '在线航班接口暂不可用，本机接收照常显示。';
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
        layer = new ol.layer.Vector({source: new ol.source.Vector(), declutter: true, zIndex: 190});
        OLMap.addLayer(layer);
        OLMap.on('moveend', updateViewportStatus);
        setEnabled();
        update();
        setInterval(update, 30000);
    }, 300);
})();
