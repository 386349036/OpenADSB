(() => {
    const panel = document.getElementById('adsb-status');
    const state = document.getElementById('adsb-status-state');
    const note = document.getElementById('adsb-status-note');
    const total = document.getElementById('adsb-total');
    const targets = document.getElementById('adsb-targets');
    const positioned = document.getElementById('adsb-positioned');
    const last = document.getElementById('adsb-last');
    const recentFor = 20_000;
    let previousCount;
    let lastIncrease;

    function showStatus(kind, title, detail) {
        panel.dataset.state = kind;
        if (state.textContent !== title) state.textContent = title;
        note.textContent = detail;
    }

    async function check() {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 3500);
        try {
            const response = await fetch('data/aircraft.json', {
                cache: 'no-store',
                signal: controller.signal,
            });
            if (!response.ok) throw new Error('Aircraft data unavailable');
            const data = await response.json();
            if (!Number.isFinite(data.messages) || !Array.isArray(data.aircraft)) {
                throw new Error('Aircraft data invalid');
            }
            const now = Date.now();
            if (previousCount !== undefined && data.messages < previousCount) lastIncrease = undefined;
            if (previousCount !== undefined && data.messages > previousCount) lastIncrease = now;
            const firstSample = previousCount === undefined;
            previousCount = data.messages;

            total.textContent = data.messages.toLocaleString('zh-CN');
            targets.textContent = data.aircraft.length;
            positioned.textContent = data.aircraft.filter(
                aircraft => Number.isFinite(aircraft.lat) && Number.isFinite(aircraft.lon)
            ).length;
            last.textContent = lastIncrease === undefined
                ? '—'
                : new Date(lastIncrease).toLocaleTimeString('zh-CN', {hour12: false});

            if (lastIncrease !== undefined && now - lastIncrease < recentFor) {
                showStatus('receiving', '近期收到报文', '过去 20 秒内报文计数增加。');
            } else if (firstSample) {
                showStatus('idle', '服务在线 · 正在确认接收', '等待下一次读取，以确认报文计数是否增加。');
            } else {
                showStatus('idle', '服务在线 · 暂无新报文', '单靠网页无法确认 USB 接收棒状态。当前也可能暂时没有收到飞机信号。');
            }
        } catch {
            previousCount = undefined;
            lastIncrease = undefined;
            for (const field of [total, targets, positioned, last]) field.textContent = '—';
            showStatus('offline', '连接中断', '无法读取本机 Dump1090 数据。检查接收程序是否仍在运行。');
        } finally {
            clearTimeout(timeout);
            setTimeout(check, 2500);
        }
    }

    check();
})();
