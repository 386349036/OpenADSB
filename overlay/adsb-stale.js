(() => {
    const inactiveAfter = 15;
    const holdFor = 180;
    const retained = new Map();
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28"><path fill="#9da3a9" stroke="#3d444c" stroke-linejoin="round" d="M14 1c1 0 2 2 2 4v5l11 8v2l-11-4v5l4 3v2l-6-2-6 2v-2l4-3v-5L1 20v-2l11-8V5c0-2 1-4 2-4z"/></svg>';
    const aircraftIcon = 'data:image/svg+xml,' + encodeURIComponent(svg);
    let source;

    function inLiveView() {
        return !globeIndex && !replay && !showTrace && !pTracks;
    }

    window.adsbStaleState = plane => {
        if (!inLiveView() || !plane.adsbLastReportedPosition || !Number.isFinite(plane.last_message_time)) return;
        const age = Date.now() / 1000 - plane.last_message_time;
        if (age >= inactiveAfter + holdFor) return 'expired';
        if (age >= inactiveAfter) return 'retained';
    };

    function style(plane, seconds) {
        const clock = Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
        const bitmap = window.adsbLocalMarker?.(plane, true);
        const offset = bitmap ? Math.round(bitmap.size / 2 + 5) : 17;
        const styles = [
            new ol.style.Style({
                image: new ol.style.Icon({
                    ...(bitmap ? {img: bitmap.image, scale: bitmap.size / 70}
                        : {src: aircraftIcon, width: 24, height: 24}),
                    rotation: (Number(plane.rotation) || 0) * Math.PI / 180,
                    rotateWithView: true,
                }),
            }),
            new ol.style.Style({
                image: new ol.style.Circle({
                    radius: 13, displacement: [offset, offset],
                    fill: new ol.style.Fill({color: '#38434e'}),
                    stroke: new ol.style.Stroke({color: '#ffffff', width: 1.5}),
                }),
                text: new ol.style.Text({
                    text: clock, offsetX: offset, offsetY: -offset,
                    font: 'bold 10px system-ui, sans-serif',
                    fill: new ol.style.Fill({color: '#ffffff'}),
                }),
            }),
        ];
        const flag = window.adsbFlagStyle?.(plane.icao, bitmap?.size || 24, 1, .75);
        if (flag) styles.push(flag);
        return styles;
    }

    function updateRetained() {
        if (!source || !g.planesOrdered) return;
        const current = new Set();
        for (const plane of g.planesOrdered) {
            const state = window.adsbStaleState(plane);
            if (state === 'expired') {
                if (plane.markerDrawn) plane.updateTick(false);
                continue;
            }
            if (state !== 'retained' || plane.isFiltered()) continue;
            if (plane.markerDrawn) plane.clearMarker();

            const position = plane.adsbLastReportedPosition;
            const seconds = Math.max(1, Math.min(holdFor, Math.ceil(
                plane.last_message_time + inactiveAfter + holdFor - Date.now() / 1000
            )));
            current.add(plane.icao);
            let record = retained.get(plane.icao);
            if (!record) {
                const feature = new ol.Feature(new ol.geom.Point(ol.proj.fromLonLat(position)));
                feature.hex = plane.icao;
                record = {feature};
                retained.set(plane.icao, record);
                source.addFeature(feature);
            }
            if (record.position !== position) {
                record.feature.getGeometry().setCoordinates(ol.proj.fromLonLat(position));
                record.position = position;
            }
            if (record.seconds !== seconds || record.rotation !== plane.rotation || record.type !== plane.icaoType) {
                record.feature.setStyle(style(plane, seconds));
                record.seconds = seconds;
                record.rotation = plane.rotation;
                record.type = plane.icaoType;
            }
        }
        for (const [icao, record] of retained) {
            if (!current.has(icao)) {
                source.removeFeature(record.feature);
                retained.delete(icao);
            }
        }
    }

    const bootstrap = setInterval(() => {
        if (!OLMap) return;
        clearInterval(bootstrap);
        source = new ol.source.Vector();
        OLMap.addLayer(new ol.layer.Vector({
            name: 'adsb-retained', source, zIndex: 201,
        }));
        updateRetained();
        setInterval(updateRetained, 1000);
    }, 250);
})();
