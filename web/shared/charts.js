/* 南极秦岭站微电网调度平台 · 公共 Canvas 2D 图表渲染引擎（14 套动态主题 + 面积渐变 + 图例显隐 + 发光节点 + 圆角柱图） */
(() => {
  'use strict';

  const chartCache = new WeakMap();

  function pal() {
    return window.ScheduleTheme
      ? window.ScheduleTheme.readChartPalette()
      : {
          dark: true, bg: '#081326', canvas: '#040812', subtle: '#0E1E3A',
          grid: 'rgba(0,229,255,0.16)', axis: '#8AB8DC', text: '#E8F8FF',
          labelBg: 'rgba(8,15,28,0.93)', labelBorder: '#00E5FF', labelText: '#E8F8FF',
          cross: '#00E5FF', wind: '#00E5FF', pv: '#FFB020', fc: '#00E6A8',
          ely: '#67E8F9', diesel: '#FF4D6D', bess: '#A78BFA', load: '#E8F8FF', ok: '#00E6A8', warn: '#FFB020',
        };
  }

  function withAlpha(color, alpha) {
    if (!color) return `rgba(56,189,248,${alpha})`;
    if (color.startsWith('#')) {
      const hex = color.slice(1);
      const full = hex.length === 3 ? hex.split('').map((c) => c + c).join('') : hex.slice(0, 6);
      const r = parseInt(full.slice(0, 2), 16) || 0;
      const g = parseInt(full.slice(2, 4), 16) || 0;
      const b = parseInt(full.slice(4, 6), 16) || 0;
      return `rgba(${r},${g},${b},${alpha})`;
    }
    return color;
  }

  function rowsMetrics(rows) {
    const labels = [], wind = [], pv = [], fc = [], ely = [], diesel = [], batNet = [];
    const load = [], baseLoad = [], flexHeat = [], flexLab = [], soc = [], h2 = [], resAvail = [], resReq = [], fuelLph = [];
    (rows || []).forEach((r) => {
      labels.push(`T${r.step}`);
      const w = Number(r.renewables?.wind || 0);
      const p = Number(r.renewables?.pv || 0);
      const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const lph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
      const f = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const e = Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
      const bn = Object.values(r.batteries || {}).reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
      const fh = Number(r.flexible_loads?.flex_heat || 0);
      const fl = Number(r.flexible_loads?.flex_lab || 0);
      const flAll = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const dem = Number(r.demand_kw || 0);
      const firstBat = Object.values(r.batteries || {})[0];
      const firstH2 = Object.values(r.hydrogen || {})[0];

      wind.push(w); pv.push(p); fc.push(f); ely.push(e); diesel.push(dg); batNet.push(bn);
      baseLoad.push(dem); flexHeat.push(fh); flexLab.push(fl); load.push(dem + flAll);
      soc.push(firstBat ? Number(firstBat.soc_pct || 0) : 0);
      h2.push(firstH2 ? Number(firstH2.level_kg || 0) : 0);
      resAvail.push(Number(r.reserve_kw || 0));
      resReq.push(Number(r.reserve_required_kw || 0));
      fuelLph.push(lph);
    });
    return { labels, wind, pv, fc, ely, diesel, batNet, load, baseLoad, flexHeat, flexLab, soc, h2, resAvail, resReq, fuelLph };
  }

  function drawLine(canvas, cfg) {
    if (!canvas) return;
    chartCache.set(canvas, cfg);
    if (!canvas._hiddenSeries) canvas._hiddenSeries = new Set();
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();

    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const allSeries = (cfg.series || []).filter((s) => s.values && s.values.length);
    if (!allSeries.length) {
      ctx.fillStyle = P.axis;
      ctx.font = '12px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(cfg.emptyText || '—', W / 2, H / 2);
      return;
    }

    const visible = allSeries.filter((s, idx) => !canvas._hiddenSeries.has(s.key || idx));
    const series = visible.length ? visible : allSeries;

    const pad = { l: 46, r: 12, t: 24, b: 22 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);
    const n = allSeries[0].values.length;

    let minV = cfg.minV ?? Infinity, maxV = cfg.maxV ?? -Infinity;
    series.forEach((s) => s.values.forEach((v) => { if (v < minV) minV = v; if (v > maxV) maxV = v; }));
    if (minV > 0 && cfg.zeroBase !== false) minV = 0;
    if (maxV <= minV) maxV = minV + 10;
    const span = maxV - minV;

    ctx.strokeStyle = P.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const f = i / 4;
      const y = pad.t + ph * (1 - f);
      const val = minV + span * f;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText(Math.abs(val) >= 100 ? val.toFixed(0) : val.toFixed(1), pad.l - 5, y + 3.5);
    }
    ctx.setLineDash([]);

    if (cfg.vMarks) {
      cfg.vMarks.forEach((m) => {
        const x = pad.l + (m.idx / Math.max(1, n - 1)) * pw;
        ctx.strokeStyle = m.color || P.grid;
        ctx.setLineDash([3, 3]);
        ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
        ctx.setLineDash([]);
        if (m.label) {
          ctx.fillStyle = m.color || P.axis;
          ctx.textAlign = 'left';
          ctx.fillText(m.label, x + 3, pad.t + 11);
        }
      });
    }

    if (typeof cfg.highlightIdx === 'number' && cfg.highlightIdx >= 0 && cfg.highlightIdx < n) {
      const hx = pad.l + (cfg.highlightIdx / Math.max(1, n - 1)) * pw;
      const bw = Math.max(10, pw / Math.max(1, n));
      ctx.fillStyle = withAlpha(P.warn, 0.18);
      ctx.fillRect(hx - bw / 2, pad.t, bw, ph);
      ctx.strokeStyle = P.warn;
      ctx.lineWidth = 1.5;
      ctx.strokeRect(hx - bw / 2, pad.t, bw, ph);
    }

    if (cfg.unit) {
      ctx.textAlign = 'left';
      ctx.fillStyle = P.axis;
      ctx.fillText(cfg.unit, 5, 13);
    }

    // 顶部可交互紧凑图例（点击切换单条曲线显隐）
    let lx = pad.l + 30;
    const legendHits = [];
    ctx.font = '10.5px Inter, sans-serif';
    allSeries.forEach((s, idx) => {
      const key = s.key || idx;
      const tw = ctx.measureText(s.label).width;
      const itemW = tw + 20;
      if (lx + itemW > W - 8) return;
      const hidden = canvas._hiddenSeries.has(key);
      ctx.globalAlpha = hidden ? 0.35 : 1;
      ctx.fillStyle = s.color;
      ctx.fillRect(lx, 7, 10, 3);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'left';
      ctx.fillText(s.label, lx + 13, 12);
      if (hidden) {
        ctx.strokeStyle = P.axis;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(lx + 13, 9);
        ctx.lineTo(lx + 13 + tw, 9);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      legendHits.push({ x1: lx - 2, x2: lx + itemW, y1: 0, y2: 20, key });
      lx += itemW + 6;
    });
    canvas._legendHits = legendHits;

    ctx.fillStyle = P.axis;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'center';
    const xc = Math.min(7, n);
    for (let i = 0; i < xc; i++) {
      const idx = Math.round((i * (n - 1)) / Math.max(1, xc - 1));
      const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.fillText(cfg.labels ? cfg.labels[idx] : `T${idx}`, x, H - 5);
    }

    // 柔和垂直面积渐变填充
    series.forEach((s) => {
      if (!s.area) return;
      const grad = ctx.createLinearGradient(0, pad.t, 0, pad.t + ph);
      grad.addColorStop(0, withAlpha(s.color, P.dark ? 0.24 : 0.16));
      grad.addColorStop(1, withAlpha(s.color, 0.01));
      ctx.fillStyle = grad;
      ctx.beginPath();
      s.values.forEach((v, i) => {
        const x = pad.l + (i / Math.max(1, n - 1)) * pw;
        const y = pad.t + ph * (1 - (v - minV) / span);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.lineTo(pad.l + pw, pad.t + ph);
      ctx.lineTo(pad.l, pad.t + ph);
      ctx.closePath();
      ctx.fill();
    });

    series.forEach((s) => {
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 1.7;
      if (typeof cfg.splitIdx === 'number' && cfg.splitIdx > 0 && cfg.splitIdx < n) {
        ctx.setLineDash([]);
        ctx.beginPath();
        for (let i = 0; i <= cfg.splitIdx; i++) {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (s.values[i] - minV) / span);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.setLineDash([5, 3]);
        ctx.beginPath();
        for (let i = cfg.splitIdx; i < n; i++) {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (s.values[i] - minV) / span);
          if (i === cfg.splitIdx) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      } else {
        ctx.setLineDash(s.dashed ? [4, 3] : []);
        ctx.beginPath();
        s.values.forEach((v, i) => {
          const x = pad.l + (i / Math.max(1, n - 1)) * pw;
          const y = pad.t + ph * (1 - (v - minV) / span);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.stroke();
        ctx.setLineDash([]);
      }
    });

    if (typeof cfg.hoverIdx === 'number' && cfg.hoverIdx >= 0 && cfg.hoverIdx < n) {
      const idx = cfg.hoverIdx;
      const hx = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.strokeStyle = P.cross;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();

      series.forEach((s) => {
        const hy = pad.t + ph * (1 - (s.values[idx] - minV) / span);
        ctx.fillStyle = withAlpha(s.color, 0.28);
        ctx.beginPath(); ctx.arc(hx, hy, 5, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = s.color;
        ctx.strokeStyle = P.bg;
        ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.arc(hx, hy, 2.9, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      });

      const lines = [cfg.labels ? cfg.labels[idx] : `T${idx}`];
      series.forEach((s) => lines.push(`${s.label}: ${s.values[idx].toFixed(1)}`));
      ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
      const bw = Math.max(...lines.map((l) => ctx.measureText(l).width)) + 14;
      const bh = lines.length * 14 + 8;
      const bx = hx + 10 + bw > W - 6 ? Math.max(pad.l + 4, hx - bw - 10) : hx + 10;
      const by = pad.t + 4;
      ctx.fillStyle = P.labelBg;
      ctx.strokeStyle = P.labelBorder;
      ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 5); ctx.fill(); ctx.stroke();
      ctx.fillStyle = P.text;
      ctx.textAlign = 'left';
      lines.forEach((ln, li) => ctx.fillText(ln, bx + 7, by + 13 + li * 14));
    }

    if (!canvas._bound) {
      canvas._bound = true;
      canvas.addEventListener('mousemove', (ev) => {
        const c = chartCache.get(canvas);
        if (!c?.series?.length) return;
        const r = canvas.getBoundingClientRect();
        const x = ev.clientX - r.left;
        const y = ev.clientY - r.top;
        const hit = (canvas._legendHits || []).find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        canvas.style.cursor = hit ? 'pointer' : 'crosshair';
        if (y <= 22) return;
        const frac = Math.min(1, Math.max(0, (x - 46) / Math.max(1, r.width - 58)));
        c.hoverIdx = Math.round(frac * (c.series[0].values.length - 1));
        drawLine(canvas, c);
      });
      canvas.addEventListener('click', (ev) => {
        const c = chartCache.get(canvas);
        if (!c || !canvas._legendHits?.length) return;
        const r = canvas.getBoundingClientRect();
        const x = ev.clientX - r.left;
        const y = ev.clientY - r.top;
        const hit = canvas._legendHits.find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        if (!hit) return;
        if (canvas._hiddenSeries.has(hit.key)) canvas._hiddenSeries.delete(hit.key);
        else canvas._hiddenSeries.add(hit.key);
        drawLine(canvas, c);
      });
      canvas.addEventListener('mouseleave', () => {
        const c = chartCache.get(canvas);
        if (!c) return;
        c.hoverIdx = null;
        drawLine(canvas, c);
      });
    }
  }

  function drawDailyBars(canvas, weeklyPlan, labels = { ren: 'Green (×100kWh)', h2: 'H2 (kg)', dg: 'Diesel (L)', empty: '—' }) {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();
    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const rows = weeklyPlan?.dispatch || [];
    if (!rows.length) {
      ctx.fillStyle = P.axis; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(labels.empty || '—', W / 2, H / 2);
      return;
    }

    const days = [];
    for (let d = 0; d < 7; d++) {
      const slice = rows.slice(d * 24, (d + 1) * 24);
      let ren = 0, h2 = 0, dg = 0;
      slice.forEach((r) => {
        ren += Object.values(r.renewables || {}).reduce((a, v) => a + Number(v || 0), 0) / 100.0;
        h2 += Object.values(r.hydrogen || {}).reduce((a, h) => a + Number(h.h2_produced_kg || 0) + Number(h.h2_consumed_kg || 0), 0);
        dg += Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
      });
      days.push({ label: `D${d + 1}`, ren, h2, dg });
    }

    const pad = { l: 42, r: 10, t: 24, b: 22 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    const maxV = Math.max(10, ...days.flatMap((d) => [d.ren, d.h2, d.dg]));

    const leg = [{ l: labels.ren, c: P.wind }, { l: labels.h2, c: P.fc }, { l: labels.dg, c: P.diesel }];
    let lx = pad.l;
    ctx.font = '10.5px Inter, sans-serif';
    leg.forEach((it) => {
      ctx.fillStyle = it.c; ctx.fillRect(lx, 7, 9, 7);
      ctx.fillStyle = P.axis; ctx.textAlign = 'left'; ctx.fillText(it.l, lx + 12, 14);
      lx += ctx.measureText(it.l).width + 20;
    });

    ctx.strokeStyle = P.grid; ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis; ctx.font = '10.5px "JetBrains Mono", Consolas, monospace'; ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + ph * (1 - i / 4);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText((maxV * i / 4).toFixed(0), pad.l - 5, y + 3.5);
    }
    ctx.setLineDash([]);

    const gw = pw / 7;
    const bw = Math.max(5, (gw - 12) / 3);
    days.forEach((d, i) => {
      const gx = pad.l + i * gw + 6;
      [{ v: d.ren, c: P.wind }, { v: d.h2, c: P.fc }, { v: d.dg, c: P.diesel }].forEach((b, bi) => {
        const bh = Math.max(0, (b.v / maxV) * ph);
        const bx = gx + bi * (bw + 1.5);
        const by = pad.t + ph - bh;
        if (bh > 1) {
          const grad = ctx.createLinearGradient(0, by, 0, pad.t + ph);
          grad.addColorStop(0, b.c);
          grad.addColorStop(1, withAlpha(b.c, 0.45));
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.roundRect(bx, by, bw, bh, [3, 3, 0, 0]);
          ctx.fill();
          if (b.v >= 1 && bw >= 11) {
            ctx.fillStyle = P.axis;
            ctx.font = '9px "JetBrains Mono", Consolas, monospace';
            ctx.textAlign = 'center';
            ctx.fillText(b.v.toFixed(0), bx + bw / 2, Math.max(pad.t + 8, by - 3));
          }
        }
      });
      ctx.fillStyle = P.axis;
      ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
      ctx.textAlign = 'center';
      ctx.fillText(d.label, gx + bw * 1.5, H - 6);
    });
  }

  function drawWeeklyGantt(canvas, weeklyPlan, emptyText = '—') {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 12 || rect.height < 12) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();
    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const rows = weeklyPlan?.dispatch || [];
    if (!rows.length) {
      ctx.fillStyle = P.axis; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(emptyText, W / 2, H / 2);
      return;
    }

    const pad = { l: 58, r: 46, t: 18, b: 22 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
    const lanes = [
      { label: 'DG-1', color: P.diesel, fn: (r) => Number(r.generators?.dg1?.on || 0) > 0 },
      { label: 'DG-2', color: '#F97316', fn: (r) => Number(r.generators?.dg2?.on || 0) > 0 },
      { label: 'PEM-ELY', color: P.ely, fn: (r) => Object.values(r.hydrogen || {}).some((h) => Number(h.electrolyzer_on || 0) > 0) },
      { label: 'H2-FC', color: P.fc, fn: (r) => Object.values(r.hydrogen || {}).some((h) => Number(h.fuel_cell_on || 0) > 0) },
    ];

    const lh = ph / lanes.length;
    const stepW = pw / rows.length;
    ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';

    lanes.forEach((lane, li) => {
      const y = pad.t + li * lh;
      ctx.fillStyle = P.canvas;
      ctx.fillRect(pad.l, y + 3, pw, lh - 8);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'right';
      ctx.fillText(lane.label, pad.l - 6, y + lh / 2 + 3);
      ctx.fillStyle = lane.color;
      rows.forEach((r, ti) => {
        if (lane.fn(r)) ctx.fillRect(pad.l + ti * stepW, y + 3, Math.max(1.2, stepW + 0.3), lh - 8);
      });
    });

    ctx.strokeStyle = P.grid; ctx.fillStyle = P.axis; ctx.textAlign = 'center';
    for (let d = 0; d <= 7; d++) {
      const x = pad.l + (d * 24 / rows.length) * pw;
      ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
      if (d < 7) ctx.fillText(`D${d + 1}`, x + (12 / rows.length) * pw, H - 6);
    }

    const cum = weeklyPlan.fuel_summary?.cumulative_liters || [];
    if (cum.length) {
      const maxF = Math.max(10, ...cum);
      ctx.strokeStyle = P.warn; ctx.lineWidth = 2;
      ctx.beginPath();
      cum.forEach((v, i) => {
        const x = pad.l + (i / Math.max(1, cum.length - 1)) * pw;
        const y = pad.t + ph * (1 - v / maxF);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.fillStyle = P.warn; ctx.textAlign = 'left';
      ctx.fillText(`${maxF.toFixed(0)}L`, W - pad.r + 4, pad.t + 10);
      ctx.fillText('0L', W - pad.r + 4, pad.t + ph);
    }
  }

  window.ScheduleCharts = {
    rowsMetrics,
    drawLine,
    drawDailyBars,
    drawWeeklyGantt,
  };
})();
