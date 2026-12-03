(() => {
    const dialog = document.getElementById('adsb-history-dialog');
    const from = document.getElementById('adsb-history-start');
    const to = document.getElementById('adsb-history-end');
    const info = document.getElementById('adsb-history-info');
    const rows = document.getElementById('adsb-history-rows');
    const pageLabel = document.getElementById('adsb-history-page');
    const prev = document.getElementById('adsb-history-prev');
    const next = document.getElementById('adsb-history-next');
    let range;
    let page = 1;
    let pending;

    function localMinute(date) {
        return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    }

    async function load(requestedPage) {
        pending?.abort();
        pending = new AbortController();
        const request = pending;
        rows.replaceChildren();
        prev.disabled = next.disabled = true;
        pageLabel.textContent = '';
        info.textContent = '正在查询…';
        const timeout = setTimeout(() => request.abort(), 5000);
        try {
            const query = new URLSearchParams({...range, page: requestedPage});
            const result = await fetch('http://127.0.0.1:8769/history?' + query, {
                signal: request.signal,
                cache: 'no-store',
            });
            if (!result.ok) throw new Error('History service error');
            const data = await result.json();
            if (request !== pending) return;
            page = requestedPage;
            const pages = Math.max(1, Math.ceil(data.total / data.pageSize));
            const source = data.connected ? '记录器已连接 Dump1090。' : '记录器暂未连接 Dump1090。';
            info.textContent = `此范围共 ${data.total.toLocaleString('zh-CN')} 条。${source}`;
            for (const frame of data.frames) {
                const row = rows.insertRow();
                row.insertCell().textContent = new Date(frame.time).toLocaleString('zh-CN', {hour12: false});
                row.insertCell().textContent = frame.df === 17 ? 'DF17 · ADS-B' : 'DF' + frame.df;
                const hex = document.createElement('code');
                hex.textContent = '*' + frame.raw + ';';
                row.insertCell().append(hex);
            }
            pageLabel.textContent = `第 ${page} / ${pages} 页`;
            prev.disabled = page === 1;
            next.disabled = page >= pages;
        } catch {
            if (request === pending) info.textContent = '历史记录服务不可用。请用「启动 ADS-B 地图」重新启动。';
        } finally {
            clearTimeout(timeout);
        }
    }

    function queryRange() {
        const start = new Date(from.value).getTime() / 1000;
        const endMinute = new Date(to.value).getTime() / 1000;
        if (!Number.isFinite(start) || !Number.isFinite(endMinute) || endMinute < start) {
            pending?.abort();
            pending = undefined;
            rows.replaceChildren();
            prev.disabled = next.disabled = true;
            pageLabel.textContent = '';
            info.textContent = '请选择有效的起止时间，结束时间不能早于开始时间。';
            return;
        }
        range = {start, end: Math.min(Date.now() / 1000, endMinute + 59.999)};
        load(1);
    }

    function preset(minutes) {
        const now = new Date();
        from.value = localMinute(new Date(now.getTime() - minutes * 60000));
        to.value = localMinute(now);
        queryRange();
    }

    document.getElementById('adsb-history-open').onclick = () => {
        dialog.showModal();
        preset(15);
    };
    document.getElementById('adsb-history-close').onclick = () => dialog.close();
    document.getElementById('adsb-history-form').onsubmit = event => {
        event.preventDefault();
        queryRange();
    };
    dialog.querySelectorAll('[data-history-minutes]').forEach(button => {
        button.onclick = () => preset(Number(button.dataset.historyMinutes));
    });
    prev.onclick = () => load(page - 1);
    next.onclick = () => load(page + 1);
})();
