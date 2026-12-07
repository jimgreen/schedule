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

  /**
   * 按 Canvas 当前字体宽度裁剪文本，仅超宽时末尾附加省略号。
   */
  function truncateCanvasText(ctx, text, maxW) {
    const str = String(text ?? '');
    if (!str || maxW <= 0) return '';
    if (ctx.measureText(str).width <= maxW) return str;
    const ellipsis = '…';
    const ellW = ctx.measureText(ellipsis).width;
    if (ellW > maxW) return '';
    let lo = 0;
    let hi = str.length;
    while (lo < hi) {
      const mid = Math.ceil((lo + hi) / 2);
      if (ctx.measureText(str.slice(0, mid)).width + ellW <= maxW) {
        lo = mid;
      } else {
        hi = mid - 1;
      }
    }
    return lo > 0 ? `${str.slice(0, lo)}${ellipsis}` : ellipsis;
  }

  /**
   * 计算悬浮提示框位置：自动左右翻转并严格钳位在绘图区安全边界内（含纵向防越界）。
   */
  function clampTooltipPos(hx, boxW, boxH, pad, pw, ph, preferY, gap = 10) {
    const rawX = hx + gap + boxW > pad.l + pw - 4 ? hx - boxW - gap : hx + gap;
    const minX = pad.l + 4;
    const maxX = Math.max(minX, pad.l + pw - boxW - 4);
    const bx = Math.max(minX, Math.min(maxX, rawX));

    const minY = pad.t + 4;
    const maxY = Math.max(minY, pad.t + ph - boxH - 4);
    const by = Math.max(minY, Math.min(maxY, preferY));
    return { bx, by };
  }

  function rowsMetrics(rows, intervalMinutes = 60) {
    const dtH = intervalMinutes > 0 ? intervalMinutes / 60 : 1;
    const labels = [], wind = [], pv = [], renewable = [], curtail = [], fc = [], ely = [], diesel = [], batNet = [];
    const load = [], baseLoad = [], flexHeat = [], flexLab = [], flexAll = [], soc = [], h2 = [], h2Pct = [];
    const h2ProdRate = [], h2ConsRate = [], resAvail = [], resReq = [], fuelLph = [];
    (rows || []).forEach((r) => {
      labels.push(`T${r.step}`);
      const w = Number(r.renewables?.wind || 0);
      const p = Number(r.renewables?.pv || 0);
      const renTot = r.renewable_total_kw !== undefined ? Number(r.renewable_total_kw) : (w + p);
      const curt = Object.values(r.renewable_curtailment || {}).reduce((a, v) => a + Number(v || 0), 0);
      const dg = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.power_kw || 0), 0);
      const lph = Object.values(r.generators || {}).reduce((a, g) => a + Number(g.fuel_lph || 0), 0);
      const h2Vals = Object.values(r.hydrogen || {});
      const f = h2Vals.reduce((a, h) => a + Number(h.fuel_cell_kw || 0), 0);
      const e = h2Vals.reduce((a, h) => a + Number(h.electrolyzer_kw || 0), 0);
      const prodR = h2Vals.reduce((a, h) => a + Number(h.h2_prod_rate_kg_h ?? (Number(h.h2_produced_kg || 0) / dtH)), 0);
      const consR = h2Vals.reduce((a, h) => a + Number(h.h2_cons_rate_kg_h ?? (Number(h.h2_consumed_kg || 0) / dtH)), 0);
      const batVals = Object.values(r.batteries || {});
      const bn = batVals.reduce((a, b) => a + Number(b.discharge_kw || 0) - Number(b.charge_kw || 0), 0);
      const fh = Number(r.flexible_loads?.flex_heat || 0);
      const fl = Number(r.flexible_loads?.flex_lab || 0);
      const flAll = Object.values(r.flexible_loads || {}).reduce((a, v) => a + Number(v || 0), 0);
      const dem = Number(r.demand_kw || 0);
      const avgSoc = r.battery_soc_weighted_pct !== undefined
        ? Number(r.battery_soc_weighted_pct)
        : (batVals.length ? batVals.reduce((a, b) => a + Number(b.soc_pct || 0), 0) / batVals.length : 0);
      const firstH2 = h2Vals[0];

      wind.push(w); pv.push(p); renewable.push(renTot); curtail.push(curt);
      fc.push(f); ely.push(e); diesel.push(dg); batNet.push(bn);
      baseLoad.push(dem); flexHeat.push(fh); flexLab.push(fl); flexAll.push(flAll); load.push(dem + flAll);
      soc.push(avgSoc);
      h2.push(firstH2 ? Number(firstH2.level_kg || 0) : 0);
      h2Pct.push(firstH2 ? Number(firstH2.level_pct || 0) : 0);
      h2ProdRate.push(prodR);
      h2ConsRate.push(consR);
      resAvail.push(Number(r.reserve_kw || 0));
      resReq.push(Number(r.reserve_required_kw || 0));
      fuelLph.push(lph);
    });
    return {
      labels, wind, pv, renewable, curtail, fc, ely, diesel, batNet,
      load, baseLoad, flexHeat, flexLab, flexAll, soc, h2, h2Pct, h2ProdRate, h2ConsRate,
      resAvail, resReq, fuelLph,
    };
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
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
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
    ctx.font = '11px Inter, sans-serif';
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
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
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

      const title = String(cfg.labels ? cfg.labels[idx] : `T${idx}`);
      const rows = series.map((s) => ({
        label: String(s.label ?? ''),
        val: `${Number(s.values[idx]).toFixed(1)}${s.unit ? ' ' + s.unit : ''}`,
        color: s.color,
      }));
      ctx.save();
      ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
      const titleW = ctx.measureText(title).width + 16;
      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
      const measured = rows.map((r) => {
        const labelW = ctx.measureText(r.label).width;
        const valW = ctx.measureText(r.val).width;
        // 左侧留白+色点共 19px，名称与数值间距 12px，右侧留白 8px
        return { ...r, labelW, valW, rowW: 19 + labelW + 12 + valW + 8 };
      });
      const naturalW = Math.ceil(Math.max(titleW, ...measured.map((r) => r.rowW)));
      const maxBoxW = Math.max(120, Math.floor(pw - 12));
      const bw = Math.min(maxBoxW, Math.max(124, naturalW));
      const bh = 22 + measured.length * 15;
      const { bx, by } = clampTooltipPos(hx, bw, bh, pad, pw, ph, pad.t + 4, 10);

      ctx.fillStyle = P.labelBg;
      ctx.strokeStyle = P.labelBorder;
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 5); else ctx.rect(bx, by, bw, bh);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = P.labelText || P.text;
      ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
      ctx.textAlign = 'left';
      ctx.fillText(truncateCanvasText(ctx, title, bw - 16), bx + 8, by + 14);

      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
      measured.forEach((r, ri) => {
        const ry = by + 29 + ri * 15;
        ctx.fillStyle = r.color;
        ctx.fillRect(bx + 8, ry - 7, 7, 7);
        // 优先完整绘制右侧数值，绝不截断
        ctx.fillStyle = P.labelText || P.text;
        ctx.textAlign = 'right';
        ctx.fillText(r.val, bx + bw - 8, ry);
        // 仅在左侧名称超出剩余可用宽度时省略
        const availLabelW = bw - 19 - 8 - r.valW - 10;
        ctx.textAlign = 'left';
        ctx.fillText(truncateCanvasText(ctx, r.label, availLabelW), bx + 19, ry);
      });
      ctx.restore();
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
    ctx.font = '11px Inter, sans-serif';
    leg.forEach((it) => {
      ctx.fillStyle = it.c; ctx.fillRect(lx, 7, 9, 7);
      ctx.fillStyle = P.axis; ctx.textAlign = 'left'; ctx.fillText(it.l, lx + 12, 14);
      lx += ctx.measureText(it.l).width + 20;
    });

    ctx.strokeStyle = P.grid; ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis; ctx.font = '11px "JetBrains Mono", Consolas, monospace'; ctx.textAlign = 'right';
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
            ctx.font = '10.5px "JetBrains Mono", Consolas, monospace';
            ctx.textAlign = 'center';
            ctx.fillText(b.v.toFixed(0), bx + bw / 2, Math.max(pad.t + 8, by - 3));
          }
        }
      });
      ctx.fillStyle = P.axis;
      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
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
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';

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

  /**
   * 交互式可连续拖拽编辑 Canvas 曲线引擎（支持自由横向连续涂抹、自动线性插值补点、刷子半径与表格实时双向联动）
   */
  const editCache = new WeakMap();

  function drawEditableCurve(canvas, cfg) {
    if (!canvas) return;
    editCache.set(canvas, cfg);
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 20 || rect.height < 20) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();

    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const series = cfg.series || [];
    const active = series.find((s) => s.key === cfg.activeKey) || series[0];
    if (!active || !active.values?.length) return;

    const pad = { l: 50, r: 16, t: 24, b: 24 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);
    const n = active.values.length;

    let maxV = cfg.fixedMax ?? 0;
    if (!maxV) {
      series.forEach((s) => s.values.forEach((v) => { if (v > maxV) maxV = v; }));
      maxV = Math.max(50, Math.ceil((maxV * 1.18) / 10) * 10);
    }
    const minV = 0;
    const span = maxV - minV;

    // 水平网格与 Y 轴刻度
    ctx.strokeStyle = P.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.fillStyle = P.axis;
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
      const f = i / 4;
      const y = pad.t + ph * (1 - f);
      const v = minV + span * f;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText(v.toFixed(0), pad.l - 6, y + 3.5);
    }
    ctx.setLineDash([]);

    ctx.textAlign = 'left';
    ctx.fillStyle = P.axis;
    ctx.fillText(cfg.unit || 'kW', 6, 13);

    // 顶部图例
    let lx = pad.l + 24;
    ctx.font = '11px Inter, sans-serif';
    series.forEach((s) => {
      const isAct = s.key === active.key;
      ctx.fillStyle = s.color;
      ctx.globalAlpha = isAct ? 1 : 0.45;
      ctx.fillRect(lx, 7, 10, isAct ? 4 : 2);
      ctx.fillStyle = isAct ? P.text : P.axis;
      ctx.fillText(s.label, lx + 13, 12);
      ctx.globalAlpha = 1;
      lx += ctx.measureText(s.label).width + 26;
    });

    // X 轴步长刻度
    ctx.fillStyle = P.axis;
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'center';
    const xc = Math.min(8, n);
    for (let i = 0; i < xc; i++) {
      const idx = Math.round((i * (n - 1)) / Math.max(1, xc - 1));
      const x = pad.l + (idx / Math.max(1, n - 1)) * pw;
      ctx.fillText(cfg.labels ? cfg.labels[idx] : `T${idx}`, x, H - 6);
    }

    const xOf = (idx) => pad.l + (idx / Math.max(1, n - 1)) * pw;
    const yOf = (val) => pad.t + ph * (1 - (Math.max(minV, Math.min(maxV, val)) - minV) / span);

    // 1) 非激活参考曲线（半透明虚线）
    series.forEach((s) => {
      if (s.key === active.key) return;
      ctx.save();
      ctx.strokeStyle = s.color;
      ctx.globalAlpha = 0.35;
      ctx.lineWidth = 1.4;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      s.values.forEach((v, i) => {
        const x = xOf(i), y = yOf(v);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.restore();
    });

    // 2) 激活编辑曲线（实线 + 克制面积微底 + 控制点）
    ctx.save();
    ctx.beginPath();
    active.values.forEach((v, i) => {
      const x = xOf(i), y = yOf(v);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = active.color;
    ctx.lineWidth = 2.4;
    ctx.stroke();

    ctx.lineTo(xOf(n - 1), pad.t + ph);
    ctx.lineTo(xOf(0), pad.t + ph);
    ctx.closePath();
    ctx.fillStyle = active.color;
    ctx.globalAlpha = 0.10;
    ctx.fill();
    ctx.restore();

    // 采样点圆点（点数 <= 96 时全显，168 点时隔点或悬停邻域显示，视觉清晰不拥挤）
    const stepDot = n <= 48 ? 1 : n <= 96 ? 2 : 4;
    for (let i = 0; i < n; i++) {
      const nearHover = typeof cfg.hoverIdx === 'number' && Math.abs(i - cfg.hoverIdx) <= (cfg.brushRadius || 2);
      if (i % stepDot !== 0 && !nearHover && i !== n - 1) continue;
      ctx.beginPath();
      ctx.arc(xOf(i), yOf(active.values[i]), nearHover ? 4.2 : 2.6, 0, Math.PI * 2);
      ctx.fillStyle = nearHover ? P.text : active.color;
      ctx.fill();
      if (nearHover) {
        ctx.strokeStyle = active.color;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }
    }

    // 悬停十字准星与半透明圆角胶囊浮标
    if (typeof cfg.hoverIdx === 'number' && cfg.hoverIdx >= 0 && cfg.hoverIdx < n) {
      const idx = cfg.hoverIdx;
      const hx = xOf(idx), hy = yOf(active.values[idx]);
      ctx.strokeStyle = P.cross;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();

      const lbl = String(cfg.labels ? cfg.labels[idx] : `T${idx}`);
      const leftTxt = `${lbl} · ${String(active.label ?? '')}`;
      const valTxt = `${Number(active.values[idx]).toFixed(1)} ${cfg.unit || 'kW'}`;
      ctx.save();
      ctx.font = '11px "JetBrains Mono", Consolas, monospace';
      const leftW = ctx.measureText(leftTxt).width;
      const valW = ctx.measureText(valTxt).width;
      const naturalW = Math.ceil(8 + leftW + 12 + valW + 8);
      const maxBoxW = Math.max(120, Math.floor(pw - 12));
      const bw = Math.min(maxBoxW, Math.max(120, naturalW));
      const bh = 22;
      const { bx, by } = clampTooltipPos(hx, bw, bh, pad, pw, ph, hy - 12, 10);

      ctx.fillStyle = P.labelBg;
      ctx.strokeStyle = P.labelBorder;
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(bx, by, bw, bh, 5); else ctx.rect(bx, by, bw, bh);
      ctx.fill();
      ctx.stroke();

      // 优先完整右对齐绘制数值，超宽时仅省略左侧名称部分
      ctx.fillStyle = P.labelText || P.text;
      ctx.textAlign = 'right';
      ctx.fillText(valTxt, bx + bw - 8, by + 14.5);
      const availLeftW = bw - 8 - 8 - valW - 10;
      ctx.textAlign = 'left';
      ctx.fillText(truncateCanvasText(ctx, leftTxt, availLeftW), bx + 8, by + 14.5);
      ctx.restore();
    }

    // 绑定连续拖拽绘制事件（幂等）
    if (!canvas._editBound) {
      canvas._editBound = true;
      let dragging = false;
      let lastIdx = null;
      let lastVal = null;

      const coords = (ev) => {
        const c = editCache.get(canvas);
        if (!c) return null;
        const s = (c.series || []).find((x) => x.key === c.activeKey) || c.series?.[0];
        if (!s?.values?.length) return null;
        const r = canvas.getBoundingClientRect();
        const padL = 50, padR = 16, padT = 24, padB = 24;
        const plotW = Math.max(20, r.width - padL - padR);
        const plotH = Math.max(20, r.height - padT - padB);
        let curMax = c.fixedMax || 0;
        if (!curMax) {
          c.series.forEach((ss) => ss.values.forEach((v) => { if (v > curMax) curMax = v; }));
          curMax = Math.max(50, Math.ceil((curMax * 1.18) / 10) * 10);
        }
        const fracX = Math.min(1, Math.max(0, (ev.clientX - r.left - padL) / plotW));
        const fracY = Math.min(1, Math.max(0, 1 - (ev.clientY - r.top - padT) / plotH));
        const idx = Math.round(fracX * (s.values.length - 1));
        const val = Math.round(fracY * curMax * 10) / 10;
        return { c, s, idx, val, curMax };
      };

      const applyBrush = (c, s, idx, val) => {
        const rad = Math.max(0, Number(c.brushRadius || 0));
        const cap = typeof s.maxCap === 'number' ? s.maxCap : Infinity;
        const clamped = Math.max(0, Math.min(cap, val));
        const changed = [];
        if (rad === 0) {
          s.values[idx] = Math.round(clamped * 10) / 10;
          changed.push(idx);
        } else {
          for (let d = -rad; d <= rad; d++) {
            const j = idx + d;
            if (j < 0 || j >= s.values.length) continue;
            const wgt = Math.cos((d / (rad + 1)) * (Math.PI / 2));
            const blended = s.values[j] * (1 - wgt) + clamped * wgt;
            s.values[j] = Math.round(Math.max(0, Math.min(cap, blended)) * 10) / 10;
            changed.push(j);
          }
        }
        return changed;
      };

      canvas.style.cursor = 'crosshair';
      canvas.addEventListener('pointerdown', (ev) => {
        if (ev.button !== 0) return;
        const info = coords(ev);
        if (!info) return;
        // 锁定本次拖拽期间的 Y 轴上限，避免向上拉时坐标轴跳动抖动
        info.c._dragMax = info.curMax;
        info.c.fixedMax = info.curMax;
        info.c.onDragStart?.(info.s.key);
        dragging = true;
        canvas.setPointerCapture?.(ev.pointerId);
        lastIdx = info.idx;
        lastVal = info.val;
        const ch = applyBrush(info.c, info.s, info.idx, info.val);
        info.c.hoverIdx = info.idx;
        drawEditableCurve(canvas, info.c);
        info.c.onChange?.(info.s.key, ch);
      });

      canvas.addEventListener('pointermove', (ev) => {
        const info = coords(ev);
        if (!info) return;
        info.c.hoverIdx = info.idx;
        if (!dragging) {
          drawEditableCurve(canvas, info.c);
          return;
        }
        // 对快速横向拖拽跳过的中间步长自动线性插值，保证曲线连续平滑无断层
        const changedSet = new Set();
        if (lastIdx !== null && lastIdx !== info.idx) {
          const step = info.idx > lastIdx ? 1 : -1;
          const dist = Math.abs(info.idx - lastIdx);
          for (let k = 1; k <= dist; k++) {
            const midIdx = lastIdx + step * k;
            const frac = k / dist;
            const midVal = lastVal + (info.val - lastVal) * frac;
            applyBrush(info.c, info.s, midIdx, midVal).forEach((x) => changedSet.add(x));
          }
        } else {
          applyBrush(info.c, info.s, info.idx, info.val).forEach((x) => changedSet.add(x));
        }
        lastIdx = info.idx;
        lastVal = info.val;
        drawEditableCurve(canvas, info.c);
        info.c.onChange?.(info.s.key, [...changedSet]);
      });

      const stopDrag = () => {
        if (!dragging) return;
        dragging = false;
        lastIdx = null;
        lastVal = null;
        const c = editCache.get(canvas);
        if (c) {
          c.fixedMax = null;
          drawEditableCurve(canvas, c);
          c.onDragEnd?.();
        }
      };
      canvas.addEventListener('pointerup', stopDrag);
      canvas.addEventListener('pointercancel', stopDrag);
      canvas.addEventListener('mouseleave', () => {
        if (dragging) return;
        const c = editCache.get(canvas);
        if (!c) return;
        c.hoverIdx = null;
        drawEditableCurve(canvas, c);
      });
    }
  }

  /* ==================== 双 Y 轴极地气象-能源深度耦合时空走廊图 ==================== */
  const coupleCache = new WeakMap();

  function drawCoupledCorridor(canvas, cfg) {
    if (!canvas) return;
    coupleCache.set(canvas, cfg);
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 20 || rect.height < 20) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    const W = rect.width, H = rect.height, P = pal();

    ctx.fillStyle = P.bg;
    ctx.fillRect(0, 0, W, H);

    const leftSeries = (cfg.leftSeries || []).filter((s) => s.values && s.values.length);
    const rightSeries = (cfg.rightSeries || []).filter((s) => s.values && s.values.length);
    const n = leftSeries[0]?.values.length || rightSeries[0]?.values.length || 0;
    if (!n) {
      ctx.fillStyle = P.axis;
      ctx.font = '12px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(cfg.emptyText || '—', W / 2, H / 2);
      return;
    }

    const pad = { l: 46, r: 44, t: 26, b: 22 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);
    const xOf = (i) => pad.l + (i / Math.max(1, n - 1)) * pw;

    // 1. 极端气象走廊背景色带（强风蓄氢窗 / 寒潮暴雪低风光预警窗）
    (cfg.bands || []).forEach((b) => {
      const sIdx = Math.max(0, Math.min(n - 1, b.start_idx));
      const eIdx = Math.max(sIdx, Math.min(n - 1, b.end_idx));
      const bx1 = xOf(sIdx);
      const bx2 = xOf(eIdx) + Math.max(2, pw / Math.max(1, n));
      const bw = Math.max(4, Math.min(pad.l + pw, bx2) - bx1);
      const col = b.color || (b.kind === 'blizzard' ? P.diesel : P.wind);
      ctx.fillStyle = withAlpha(col, b.kind === 'blizzard' ? 0.14 : 0.09);
      ctx.fillRect(bx1, pad.t, bw, ph);
      ctx.fillStyle = col;
      ctx.fillRect(bx1, pad.t, bw, 2.5);
      if (bw > 44 && b.label) {
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(b.label, bx1 + 4, pad.t + 13);
      }
    });

    // 2. 左轴（能源功率/能量）与右轴（气象要素）范围
    let lMin = cfg.leftMin ?? 0, lMax = cfg.leftMax ?? -Infinity;
    leftSeries.forEach((s) => s.values.forEach((v) => { if (v < lMin) lMin = v; if (v > lMax) lMax = v; }));
    if (lMax <= lMin) lMax = lMin + 10;
    const lSpan = lMax - lMin;

    let rMin = cfg.rightMin ?? Infinity, rMax = cfg.rightMax ?? -Infinity;
    rightSeries.forEach((s) => s.values.forEach((v) => { if (v < rMin) rMin = v; if (v > rMax) rMax = v; }));
    if (!Number.isFinite(rMin)) { rMin = 0; rMax = 20; }
    if (rMax <= rMin) rMax = rMin + 5;
    const rPad = (rMax - rMin) * 0.08;
    if (cfg.rightMin === undefined && rMin > 0 && rMin < rMax * 0.25) rMin = 0;
    else if (cfg.rightMin === undefined) rMin -= rPad;
    if (cfg.rightMax === undefined) rMax += rPad;
    const rSpan = Math.max(1e-3, rMax - rMin);

    const yLeft = (v) => pad.t + ph * (1 - (v - lMin) / lSpan);
    const yRight = (v) => pad.t + ph * (1 - (v - rMin) / rSpan);

    // 3. 网格线与双 Y 轴刻度
    ctx.strokeStyle = P.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    for (let i = 0; i <= 4; i++) {
      const f = i / 4;
      const y = pad.t + ph * (1 - f);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'right';
      const lv = lMin + lSpan * f;
      ctx.fillText(Math.abs(lv) >= 100 ? lv.toFixed(0) : lv.toFixed(1), pad.l - 5, y + 3.5);
      if (rightSeries.length) {
        ctx.textAlign = 'left';
        const rv = rMin + rSpan * f;
        ctx.fillText(Math.abs(rv) >= 100 ? rv.toFixed(0) : rv.toFixed(1), W - pad.r + 5, y + 3.5);
      }
    }
    ctx.setLineDash([]);

    // 4. 分日竖标
    (cfg.vMarks || []).forEach((m) => {
      const x = xOf(m.idx);
      ctx.strokeStyle = withAlpha(P.axis, 0.35);
      ctx.setLineDash([2, 3]);
      ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
      ctx.setLineDash([]);
      if (m.label) {
        ctx.fillStyle = P.axis;
        ctx.textAlign = 'left';
        ctx.fillText(m.label, x + 3, pad.t + ph - 4);
      }
    });

    // 5. 左右轴单位与可点击顶部紧凑图例（支持 hiddenByDefault 与点击切换显隐）
    if (!canvas._coupleHidden || (cfg.chartKey && canvas._coupleKey !== cfg.chartKey)) {
      canvas._coupleKey = cfg.chartKey || '';
      canvas._coupleHidden = new Set();
      [...leftSeries, ...rightSeries].forEach((s) => {
        if (s.hiddenByDefault) canvas._coupleHidden.add(s.label);
      });
    }
    const visLeft = leftSeries.filter((s) => !canvas._coupleHidden.has(s.label));
    const visRight = rightSeries.filter((s) => !canvas._coupleHidden.has(s.label));

    ctx.fillStyle = P.axis;
    ctx.textAlign = 'left';
    if (cfg.leftUnit) ctx.fillText(cfg.leftUnit, 4, 13);
    if (cfg.rightUnit) { ctx.textAlign = 'right'; ctx.fillText(cfg.rightUnit, W - 4, 13); }

    let lx = pad.l + 6;
    canvas._coupleLegendHits = [];
    ctx.font = '11px Inter, sans-serif';
    [...leftSeries, ...rightSeries].forEach((s) => {
      const tw = ctx.measureText(s.label).width;
      if (lx + tw + 22 > W - pad.r - 4) return;
      const isHidden = canvas._coupleHidden.has(s.label);
      ctx.save();
      ctx.globalAlpha = isHidden ? 0.38 : 1.0;
      ctx.strokeStyle = s.color;
      ctx.lineWidth = 2;
      if (s.dashed) ctx.setLineDash([4, 2]);
      ctx.beginPath(); ctx.moveTo(lx, 10); ctx.lineTo(lx + 11, 10); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'left';
      ctx.fillText(s.label, lx + 14, 13);
      if (isHidden) {
        ctx.strokeStyle = P.axis;
        ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(lx + 13, 9.5); ctx.lineTo(lx + 15 + tw, 9.5); ctx.stroke();
      }
      ctx.restore();
      canvas._coupleLegendHits.push({ key: s.label, x1: lx - 2, x2: lx + tw + 16, y1: 1, y2: 21 });
      lx += tw + 22;
    });

    // 6. 绘制左轴能源曲线（实线/面积）
    visLeft.forEach((s) => {
      ctx.beginPath();
      s.values.forEach((v, i) => {
        const x = xOf(i), y = yLeft(v);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      if (s.area) {
        ctx.save();
        ctx.lineTo(xOf(n - 1), yLeft(Math.max(lMin, 0)));
        ctx.lineTo(xOf(0), yLeft(Math.max(lMin, 0)));
        ctx.closePath();
        const grad = ctx.createLinearGradient(0, pad.t, 0, pad.t + ph);
        grad.addColorStop(0, withAlpha(s.color, P.dark ? 0.28 : 0.22));
        grad.addColorStop(1, withAlpha(s.color, 0.02));
        ctx.fillStyle = grad;
        ctx.fill();
        ctx.restore();
        ctx.beginPath();
        s.values.forEach((v, i) => {
          const x = xOf(i), y = yLeft(v);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
      }
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 1.8;
      if (s.dashed) ctx.setLineDash([5, 3]);
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // 7. 绘制右轴物理气象曲线（虚线强调）
    visRight.forEach((s) => {
      ctx.beginPath();
      s.values.forEach((v, i) => {
        const x = xOf(i), y = yRight(v);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 1.9;
      ctx.setLineDash(s.dashed === false ? [] : [5, 3]);
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // 8. X 轴时间刻度
    ctx.fillStyle = P.axis;
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'center';
    const xTicks = Math.min(7, n);
    for (let k = 0; k < xTicks; k++) {
      const idx = Math.round((k * (n - 1)) / Math.max(1, xTicks - 1));
      const lbl = cfg.labels?.[idx] ?? `T${idx}`;
      ctx.fillText(lbl, xOf(idx), H - 6);
    }

    // 9. 当前游标或鼠标悬停竖线与耦合读数提示
    const activeIdx = typeof cfg.hoverIdx === 'number' ? cfg.hoverIdx : (typeof cfg.highlightIdx === 'number' ? cfg.highlightIdx : null);
    if (activeIdx !== null && activeIdx >= 0 && activeIdx < n) {
      const hx = xOf(activeIdx);
      ctx.strokeStyle = P.cross;
      ctx.lineWidth = 1.2;
      ctx.setLineDash([3, 2]);
      ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();
      ctx.setLineDash([]);

      visLeft.forEach((s) => {
        ctx.fillStyle = s.color;
        ctx.beginPath(); ctx.arc(hx, yLeft(s.values[activeIdx]), 3, 0, Math.PI * 2); ctx.fill();
      });
      visRight.forEach((s) => {
        ctx.fillStyle = s.color;
        ctx.beginPath(); ctx.arc(hx, yRight(s.values[activeIdx]), 3, 0, Math.PI * 2); ctx.fill();
      });

      if (typeof cfg.hoverIdx === 'number') {
        const title = String(cfg.labels?.[activeIdx] ?? `T${activeIdx}`);
        const rows = [
          ...visLeft.map((s) => ({ label: String(s.label ?? ''), val: `${Number(s.values[activeIdx]).toFixed(1)}${s.unit ? ' ' + s.unit : ''}`, color: s.color })),
          ...visRight.map((s) => ({ label: String(s.label ?? ''), val: `${Number(s.values[activeIdx]).toFixed(1)}${s.unit ? ' ' + s.unit : ''}`, color: s.color })),
        ];
        ctx.save();
        ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
        const titleW = ctx.measureText(title).width + 16;
        ctx.font = '11px "JetBrains Mono", Consolas, monospace';
        const measured = rows.map((r) => {
          const labelW = ctx.measureText(r.label).width;
          const valW = ctx.measureText(r.val).width;
          // 色点及左距占 19px，名称与数值安全间距 12px，右距 8px
          return { ...r, labelW, valW, rowW: 19 + labelW + 12 + valW + 8 };
        });
        const naturalW = Math.ceil(Math.max(titleW, ...measured.map((r) => r.rowW)));
        const maxBoxW = Math.max(130, Math.floor(pw - 12));
        const boxW = Math.min(maxBoxW, Math.max(140, naturalW));
        const boxH = 22 + measured.length * 15;
        const { bx, by } = clampTooltipPos(hx, boxW, boxH, pad, pw, ph, pad.t + 6, 10);

        ctx.fillStyle = P.labelBg;
        ctx.strokeStyle = P.labelBorder;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect ? ctx.roundRect(bx, by, boxW, boxH, 6) : ctx.rect(bx, by, boxW, boxH);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = P.labelText;
        ctx.font = '600 11px "JetBrains Mono", Consolas, monospace';
        ctx.textAlign = 'left';
        ctx.fillText(truncateCanvasText(ctx, title, boxW - 16), bx + 8, by + 14);

        ctx.font = '11px "JetBrains Mono", Consolas, monospace';
        measured.forEach((r, ri) => {
          const ry = by + 29 + ri * 15;
          ctx.fillStyle = r.color;
          ctx.fillRect(bx + 8, ry - 7, 7, 7);
          // 右对齐数值始终 100% 完整绘制
          ctx.fillStyle = P.labelText;
          ctx.textAlign = 'right';
          ctx.fillText(r.val, bx + boxW - 8, ry);
          // 左侧名称仅超宽时省略
          const availLabelW = boxW - 19 - 8 - r.valW - 10;
          ctx.textAlign = 'left';
          ctx.fillText(truncateCanvasText(ctx, r.label, availLabelW), bx + 19, ry);
        });
        ctx.restore();
      }
    }

    if (!canvas._coupleBound) {
      canvas._coupleBound = true;
      canvas.addEventListener('mousemove', (e) => {
        const c = coupleCache.get(canvas);
        if (!c) return;
        const r = canvas.getBoundingClientRect();
        const x = e.clientX - r.left;
        const y = e.clientY - r.top;
        const hit = (canvas._coupleLegendHits || []).find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        canvas.style.cursor = hit ? 'pointer' : 'crosshair';
        if (y <= 22) return;
        const len = c.leftSeries?.[0]?.values.length || c.rightSeries?.[0]?.values.length || 0;
        if (!len) return;
        const rel = (x - 46) / Math.max(20, r.width - 90);
        c.hoverIdx = Math.max(0, Math.min(len - 1, Math.round(rel * Math.max(1, len - 1))));
        drawCoupledCorridor(canvas, c);
      });
      canvas.addEventListener('click', (e) => {
        const c = coupleCache.get(canvas);
        if (!c || !canvas._coupleLegendHits?.length) return;
        const r = canvas.getBoundingClientRect();
        const x = e.clientX - r.left;
        const y = e.clientY - r.top;
        const hit = canvas._coupleLegendHits.find((h) => x >= h.x1 && x <= h.x2 && y >= h.y1 && y <= h.y2);
        if (!hit) return;
        if (canvas._coupleHidden.has(hit.key)) canvas._coupleHidden.delete(hit.key);
        else canvas._coupleHidden.add(hit.key);
        drawCoupledCorridor(canvas, c);
      });
      canvas.addEventListener('mouseleave', () => {
        const c = coupleCache.get(canvas);
        if (!c) return;
        c.hoverIdx = null;
        drawCoupledCorridor(canvas, c);
      });
    }
  }

  /** 分组柱状评价对比图（适用于多计算模式综合指标直观对比：柴油 L / 运行成本 ¥ / 弃电 kWh 等） */
  function drawGroupedBars(canvas, cfg) {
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

    const groups = cfg.groups || [];
    const series = cfg.series || [];
    if (!groups.length || !series.length) {
      ctx.fillStyle = P.axis;
      ctx.font = '12px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(cfg.emptyText || '—', W / 2, H / 2);
      return;
    }

    const pad = { l: 54, r: 16, t: 28, b: 28 };
    const pw = Math.max(20, W - pad.l - pad.r);
    const ph = Math.max(20, H - pad.t - pad.b);

    let maxV = 0;
    series.forEach((s) => s.values.forEach((v) => { if (Number(v) > maxV) maxV = Number(v); }));
    maxV = maxV > 0 ? maxV * 1.16 : 10;

    // 水平参考网格与左轴刻度
    ctx.strokeStyle = P.grid;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.font = '11px "JetBrains Mono", Consolas, monospace';
    for (let i = 0; i <= 4; i++) {
      const f = i / 4;
      const y = pad.t + ph * (1 - f);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'right';
      const lv = maxV * f;
      ctx.fillText(lv >= 100 ? lv.toFixed(0) : lv.toFixed(1), pad.l - 6, y + 3.5);
    }
    ctx.setLineDash([]);
    if (cfg.unit) {
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'left';
      ctx.fillText(cfg.unit, 6, 14);
    }

    // 顶部图例
    let lx = pad.l + 6;
    ctx.font = '11px Inter, sans-serif';
    series.forEach((s) => {
      const tw = ctx.measureText(s.label).width;
      if (lx + tw + 20 > W - pad.r) return;
      ctx.fillStyle = s.color;
      ctx.fillRect(lx, 7, 10, 8);
      ctx.fillStyle = P.axis;
      ctx.textAlign = 'left';
      ctx.fillText(s.label, lx + 14, 14);
      lx += tw + 24;
    });

    // 分组圆角柱体与顶部数值
    const gw = pw / groups.length;
    const innerPad = Math.min(24, gw * 0.14);
    const usableW = Math.max(12, gw - innerPad * 2);
    const barGap = 6;
    const bw = Math.max(10, Math.min(48, (usableW - barGap * (series.length - 1)) / series.length));
    const totalBarsW = bw * series.length + barGap * (series.length - 1);

    groups.forEach((gLabel, gi) => {
      const gx = pad.l + gi * gw + (gw - totalBarsW) / 2;
      series.forEach((s, si) => {
        const val = Math.max(0, Number(s.values[gi] || 0));
        const bh = (val / maxV) * ph;
        const bx = gx + si * (bw + barGap);
        const by = pad.t + ph - bh;
        const grad = ctx.createLinearGradient(0, by, 0, pad.t + ph);
        grad.addColorStop(0, s.color);
        grad.addColorStop(1, withAlpha(s.color, P.dark ? 0.42 : 0.62));
        ctx.fillStyle = grad;
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(bx, by, bw, Math.max(2, bh), [4, 4, 0, 0]);
        else ctx.rect(bx, by, bw, Math.max(2, bh));
        ctx.fill();

        ctx.fillStyle = P.text;
        ctx.font = '600 10.5px "JetBrains Mono", Consolas, monospace';
        ctx.textAlign = 'center';
        const txt = val >= 1000 ? val.toFixed(0) : (val >= 100 ? val.toFixed(1) : val.toFixed(2));
        ctx.fillText(txt, bx + bw / 2, Math.max(pad.t + 10, by - 4));
      });

      ctx.fillStyle = P.text;
      ctx.font = '11px Inter, sans-serif';
      ctx.textAlign = 'center';
      const shortLbl = gLabel.length > 14 ? `${gLabel.slice(0, 13)}…` : gLabel;
      ctx.fillText(shortLbl, pad.l + gi * gw + gw / 2, H - 8);
    });
  }

  window.ScheduleCharts = {
    rowsMetrics,
    drawLine,
    drawDailyBars,
    drawGroupedBars,
    drawWeeklyGantt,
    drawEditableCurve,
    drawCoupledCorridor,
  };
})();
