// V6 Thin Canvas Engineering Kit — pure primitives, zero aesthetic lock-in.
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
    at, span, createTxt, checkOverlaps, motionBlur, bakeGrain,
  };
})(window);
