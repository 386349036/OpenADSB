(() => {
    const silhouettes = [
        {name: 'turboprop', size: 20},
        {name: 'narrowbody', size: 24},
        {name: 'widebody', size: 29},
        {name: 'very-heavy', size: 34},
    ];
    let colorSprites;
    let graySprites;
    let militarySprites;
    const colorCache = new WeakMap();
    const frameCache = new Map();
    const flagBadges = new Map();

    function aircraftClass(type) {
        const code = String(type || '').toUpperCase();
        if (/^(?:A38|B74)/.test(code)) return {index: 3, ...silhouettes[3]};
        if (/^(?:A3[0135]|B76|B77|B78|DC10|MD11|IL96)/.test(code)) return {index: 2, ...silhouettes[2]};
        if (/^(?:AT[457]|DH8|SF34|SB20|JS[34]|B190|E120)/.test(code)) return {index: 0, ...silhouettes[0]};
        if (/^(?:CRJ|E1[3479]|E7[057]|E29[05]|F[057]|SU95|AJ27|C909)/.test(code)) {
            return {index: 1, name: 'regional-jet', size: 20};
        }
        return {index: 1, ...silhouettes[1]};
    }

    window.adsbLocalMarker = (plane, gray = false) => {
        const sprites = gray ? graySprites : (plane.military ? militarySprites : colorSprites);
        if (!sprites || ['ais', 'adsc'].includes(plane.dataSource)
            || /^C[123]$/.test(plane.category || '') || plane.category === 'A7'
            || plane.icaoType === 'TWR' || /^H/.test(plane.typeDescription || '')) return;
        const shape = aircraftClass(plane.icaoType);
        if (plane.military && shape.name === 'narrowbody'
            && !/^(?:A2[23]|A31[89]|A32|B7[135]|B38|B39|MD8|MD9|C919)/.test(plane.icaoType || '')) return;
        const base = sprites[shape.index];
        const color = gray || plane.military ? null : altitudeTint(plane.altitude);
        return {name: shape.name, size: shape.size, image: color ? tint(base, color) : base, color: color?.join(',')};
    };

    function altitudeTint(altitude) {
        const value = Number.isFinite(altitude) ? Math.round(altitude / 250) * 250
            : altitude === 'ground' ? 'ground' : null;
        return hslToRgb(altitudeColor(value), 'array');
    }

    function tint(base, color) {
        let cache = colorCache.get(base);
        if (!cache) colorCache.set(base, cache = new Map());
        const key = color.join(',');
        if (cache.has(key)) return cache.get(key);
        const canvas = document.createElement('canvas');
        canvas.width = base.width;
        canvas.height = base.height;
        const context = canvas.getContext('2d');
        context.drawImage(base, 0, 0);
        const image = context.getImageData(0, 0, canvas.width, canvas.height);
        const pixels = image.data;
        for (let i = 0; i < pixels.length; i += 4) {
            if (!pixels[i + 3]) continue;
            const luminance = .2126 * pixels[i] + .7152 * pixels[i + 1] + .0722 * pixels[i + 2];
            const shade = Math.min(1.18, luminance / 145);
            for (let channel = 0; channel < 3; channel++) pixels[i + channel] = color[channel] * shade;
        }
        context.putImageData(image, 0, 0);
        if (cache.size >= 64) cache.delete(cache.keys().next().value);
        cache.set(key, canvas);
        return canvas;
    }

    window.adsbAltitudeSprite = (sprite, altitude) => tint(sprite, altitudeTint(altitude));

    function flagBadge(code) {
        if (flagBadges.has(code)) return flagBadges.get(code);
        const canvas = document.createElement('canvas');
        canvas.width = 100;
        canvas.height = 48;
        const context = canvas.getContext('2d');
        context.scale(2, 2);
        context.beginPath();
        context.roundRect(1, 1, 48, 22, 4);
        context.fillStyle = '#132337';
        context.fill();
        context.strokeStyle = '#e6eef8';
        context.lineWidth = 1;
        context.stroke();
        context.fillStyle = '#f8fbff';
        context.font = 'bold 10px system-ui, sans-serif';
        context.textAlign = 'center';
        context.textBaseline = 'middle';
        context.fillText(code, 39, 12);
        flagBadges.set(code, canvas);

        const image = new Image();
        image.src = `flags/3x2/${code}.svg`;
        image.decode().then(() => {
            context.imageSmoothingQuality = 'high';
            context.drawImage(image, 4, 4, 24, 16);
            if (typeof OLMap !== 'undefined') OLMap?.render();
        }).catch(() => {
            // The registration code stays legible if the flag file cannot load.
        });
        return canvas;
    }

    window.adsbFlagStyle = (hex, markerWidth, zIndex, opacity = 1) => {
        if (typeof hex !== 'string' || !/^[0-9a-f]{6}$/i.test(hex)) return;
        const countryCode = findICAORange(hex).country_code;
        if (!countryCode || !/^[a-z]{2}$/i.test(countryCode)) return;
        const offset = Math.round((markerWidth || 24) * .40 + 2);
        return new ol.style.Style({
            image: new ol.style.Icon({
                img: flagBadge(countryCode.toUpperCase()),
                scale: .5,
                displacement: [-offset - 5, offset + 5],
                rotateWithView: false,
                opacity,
                declutterMode: 'declutter',
            }),
            zIndex,
        });
    };

    window.adsbSourceFrame = (plane, width, selected) => {
        if (plane.dataSource === 'ais' || /^C[123]$/.test(plane.category || '') || plane.icaoType === 'TWR') return;
        const size = Math.max(14, Math.round(width)) + 11;
        const key = [size, Boolean(plane.military), Boolean(selected)].join(':');
        if (frameCache.has(key)) return frameCache.get(key);
        const canvas = document.createElement('canvas');
        canvas.width = canvas.height = size;
        const context = canvas.getContext('2d');
        const middle = size / 2;
        const radius = middle - 3;
        context.beginPath();
        if (plane.military) {
            context.moveTo(middle, middle - radius);
            context.lineTo(middle + radius, middle);
            context.lineTo(middle, middle + radius);
            context.lineTo(middle - radius, middle);
            context.closePath();
        } else {
            context.arc(middle, middle, radius, 0, 2 * Math.PI);
        }
        context.lineJoin = 'round';
        context.strokeStyle = '#162335';
        context.lineWidth = selected ? 4 : 3;
        context.stroke();
        context.strokeStyle = plane.military ? '#d5afff' : '#f1f7ff';
        context.lineWidth = selected ? 2.5 : 1.4;
        context.stroke();
        if (frameCache.size >= 64) frameCache.delete(frameCache.keys().next().value);
        frameCache.set(key, canvas);
        return canvas;
    };

    function cutSprites(sheet, filter) {
        const width = sheet.naturalWidth / 2;
        const height = sheet.naturalHeight / 2;
        return silhouettes.map((_, index) => {
            const canvas = document.createElement('canvas');
            canvas.width = canvas.height = 96;
            const context = canvas.getContext('2d');
            context.filter = filter;
            context.imageSmoothingQuality = 'high';
            context.drawImage(sheet, index % 2 * width, Math.floor(index / 2) * height,
                width, height, 0, 0, canvas.width, canvas.height);
            return canvas;
        });
    }

    const sheet = new Image();
    sheet.src = 'images/adsb-local-aircraft.png';
    sheet.decode().then(() => {
        colorSprites = cutSprites(sheet, 'none');
        graySprites = cutSprites(sheet, 'grayscale(1)');
        militarySprites = cutSprites(sheet, 'hue-rotate(72deg) saturate(1.18) brightness(.60)');
        if (typeof refreshFeatures === 'function') refreshFeatures();
    }).catch(() => {
        // Upstream vector symbols remain available if the bitmap cannot be loaded.
    });
})();
