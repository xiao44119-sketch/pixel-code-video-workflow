// V6.6 Thin Canvas Engineering Kit — pure primitives, zero aesthetic lock-in.
(function (global) {
  function mulberry(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const invLerp = (a, b, v) => clamp((v - a) / (b - a || 1e-6), 0, 1);
  const easeOut = (t) => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeInOut = (t) => {
    const x = clamp(t, 0, 1);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };

  // Elastic voice-sync macros (no fragile hardcoded second offsets!)
  function at(lineMap, id, ratio = 0) {
    const ln = lineMap[id];
    if (!ln) return 0;
    return ln.start + ln.duration * clamp(ratio, 0, 1);
  }
  function span(lineMap, id, r0, r1, t) {
    return invLerp(at(lineMap, id, r0), at(lineMap, id, r1), t);
  }

  // Editorial cut & impact primitives (V6.6 Chief-Editor helpers)
  function inBlackout(tl, t) {
    if (!tl) return false;
    if (Array.isArray(tl.stages)) {
      for (const s of tl.stages) {
        if (s.slam_at > s.silence_start && t >= s.silence_start && t < s.slam_at) {
          return true;
        }
      }
    }
    if (Array.isArray(tl.finale_silence) && tl.finale_silence.length === 2) {
      if (t >= tl.finale_silence[0] && t < tl.finale_silence[1]) {
        return true;
      }
    }
    return false;
  }

  function activeStage(tl, t) {
    const stages = (tl && tl.stages) || [];
    let active = stages[0] || null;
    for (const s of stages) {
      if (t >= s.start) active = s;
    }
    return active;
  }

  function cutFlash(ctx, w, h, age, dur = 0.055, strength = 0.16, rgb = '255,250,244') {
    if (age >= 0 && age < dur) {
      ctx.save();
      ctx.fillStyle = `rgba(${rgb}, ${(1 - age / dur) * strength})`;
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
    }
  }

  function impactShake(age, dur = 0.15, ampX = 7, ampY = 4) {
    if (age >= 0 && age < dur) {
      const k = 1 - age / dur;
      return [Math.sin(age * 110) * k * ampX, Math.cos(age * 95) * k * ampY];
    }
    return [0, 0];
  }

  function stepIndex(lineMap, id, bounds, t) {
    const ln = lineMap[id];
    if (!ln || !Array.isArray(bounds) || bounds.length === 0) return -1;
    const frac = clamp((t - ln.start) / (ln.duration || 1e-6), 0, 1);
    let idx = -1;
    for (let i = 0; i < bounds.length; i++) {
      if (frac >= bounds[i]) idx = i;
    }
    return idx;
  }

  const DEFAULT_FONTS = {
    serif: '"Songti SC", "STSong", "Noto Serif SC", "Source Han Serif SC", serif',
    sans: '"PingFang SC", "Hiragino Sans GB", -apple-system, sans-serif',
    mono: '"SF Mono", Menlo, monospace',
  };

  // Safe text renderer: resets shadow state + logs bounds when window.__qcBounds is an array.
  function createTxt(ctx, fonts = DEFAULT_FONTS) {
    return function txt(str, x, y, size, col, opt = {}) {
      ctx.save();
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
      ctx.shadowOffsetX = 0;
      ctx.shadowOffsetY = 0;
      const fam = opt.mono ? fonts.mono : opt.sans ? fonts.sans : fonts.serif;
      ctx.font = `${opt.w || 600} ${size}px ${fam}`;
      ctx.fillStyle = col;
      const align = opt.align || 'center';
      const base = opt.base || 'middle';
      ctx.textAlign = align;
      ctx.textBaseline = base;
      if (opt.ls) ctx.letterSpacing = opt.ls;
      if (opt.alpha !== undefined) ctx.globalAlpha *= opt.alpha;
      if (Array.isArray(global.__qcBounds) && ctx.globalAlpha > 0.08) {
        const w = ctx.measureText(str).width;
        const x0 = align === 'left' ? x : align === 'right' ? x - w : x - w * 0.5;
        const y0 = base === 'top' ? y : base === 'bottom' ? y - size : y - size * 0.5;
        global.__qcBounds.push({ str, x0, y0, x1: x0 + w, y1: y0 + size });
      }
      if (opt.glow) {
        ctx.shadowColor = opt.glow;
        ctx.shadowBlur = opt.glowBlur || 24;
      }
      ctx.fillText(str, x, y);
      ctx.restore();
    };
  }

  function checkOverlaps(w = 1920, h = 1080, margin = 24) {
    const b = global.__qcBounds || [];
    const issues = [];
    for (let i = 0; i < b.length; i++) {
      const a = b[i];
      if (a.x0 < margin || a.y0 < margin || a.x1 > w - margin || a.y1 > h - margin) {
        issues.push({ type: 'out_of_bounds', box: a });
      }
      for (let j = i + 1; j < b.length; j++) {
        const c = b[j];
        if (a.x0 < c.x1 && a.x1 > c.x0 && a.y0 < c.y1 && a.y1 > c.y0) {
          issues.push({ type: 'overlap', a: a.str, b: c.str });
        }
      }
    }
    return issues;
  }

  // 6x shutter-accumulation motion blur helper
  function motionBlur(ctx, t, shutterSec, samples, drawFn) {
    const n = Math.max(1, samples | 0);
    ctx.save();
    for (let i = 0; i < n; i++) {
      const u = n === 1 ? 0 : i / (n - 1) - 0.5;
      ctx.save();
      ctx.globalAlpha *= 1 / n;
      drawFn(t + u * shutterSec, i);
      ctx.restore();
    }
    ctx.restore();
  }

  // Pre-baked static film grain layer (avoids slow per-frame ffmpeg noise filter)
  function bakeGrain(w, h, alpha = 0.026, seed = 77) {
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    const g = c.getContext('2d');
    const r = mulberry(seed);
    const count = Math.round((w * h) / 480);
    g.fillStyle = `rgba(255, 245, 228, ${alpha})`;
    for (let i = 0; i < count; i++) {
      g.fillRect(r() * w, r() * h, 1.5, 1.5);
    }
    return c;
  }

  global.Kit = {
    mulberry, clamp, lerp, invLerp, easeOut, easeInOut,
    at, span, inBlackout, activeStage, cutFlash, impactShake, stepIndex,
    createTxt, checkOverlaps, motionBlur, bakeGrain,
  };
})(window);
