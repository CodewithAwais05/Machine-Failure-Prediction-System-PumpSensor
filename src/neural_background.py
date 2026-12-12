"""Lightweight animated 3D-style neural network background for Streamlit."""
from __future__ import annotations

import streamlit.components.v1 as components


def inject() -> None:
    """Mount a decorative canvas in the parent app; no Python or GPU workload."""
    components.html(
        r"""
<script>
(() => {
  const w = window.parent;
  const d = w.document;
  if (d.getElementById("p1-neural-canvas")) return;
  const canvas = d.createElement("canvas");
  canvas.id = "p1-neural-canvas";
  Object.assign(canvas.style, {
    position: "fixed", inset: "0", width: "100vw", height: "100vh",
    zIndex: "0", pointerEvents: "none", opacity: "0.68"
  });
  d.body.appendChild(canvas);
  const ctx = canvas.getContext("2d", { alpha: true });
  if (!ctx) return;
  let width = 0, height = 0, dpr = 1, frame = 0, raf = 0;
  const reduce = w.matchMedia && w.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const nodes = [];
  const count = 54;
  for (let i = 0; i < count; i++) {
    nodes.push({
      x: (Math.random() - .5) * 2.5,
      y: (Math.random() - .5) * 1.65,
      z: Math.random() * 1.8 + .25,
      phase: Math.random() * Math.PI * 2
    });
  }
  function resize() {
    width = w.innerWidth; height = w.innerHeight;
    dpr = Math.min(w.devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function project(n, t) {
    const a = t * .00012;
    const x = n.x * Math.cos(a) - n.z * Math.sin(a);
    const z = n.x * Math.sin(a) + n.z * Math.cos(a);
    const perspective = 430 / (430 + z * 190);
    return {
      x: width * .52 + x * Math.min(width, height) * .43 * perspective,
      y: height * .48 + n.y * Math.min(width, height) * .43 * perspective,
      scale: perspective,
      depth: z
    };
  }
  function themeRgb(name, fallback) {
    const value = w.getComputedStyle(d.documentElement).getPropertyValue(name).trim();
    const match = value.match(/^#([0-9a-f]{6})$/i);
    if (!match) return fallback;
    const hex = match[1];
    return [0, 2, 4].map(i => parseInt(hex.slice(i, i + 2), 16)).join(", ");
  }
  function draw(t) {
    ctx.clearRect(0, 0, width, height);
    const accent = themeRgb("--pf-accent", "76, 205, 224");
    const brand = themeRgb("--pf-brand", "168, 50, 85");
    const projected = nodes.map(n => project(n, t));
    const maxDist = Math.min(width, height) * .19;
    for (let i = 0; i < projected.length; i++) {
      for (let j = i + 1; j < projected.length; j++) {
        const a = projected[i], b = projected[j];
        const dx = a.x - b.x, dy = a.y - b.y;
        const dist = Math.hypot(dx, dy);
        if (dist < maxDist) {
          const alpha = (1 - dist / maxDist) * .19 * Math.min(a.scale, b.scale);
          ctx.beginPath();
          ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = "rgba(" + accent + "," + alpha + ")";
          ctx.lineWidth = .7;
          ctx.stroke();
        }
      }
    }
    for (let i = 0; i < projected.length; i++) {
      const p = projected[i];
      const pulse = .7 + Math.sin(t * .0015 + nodes[i].phase) * .25;
      const r = Math.max(1, 2.1 * p.scale * pulse);
      ctx.beginPath(); ctx.arc(p.x, p.y, r * 3.2, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(" + brand + "," + (.035 * p.scale) + ")"; ctx.fill();
      ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(" + accent + "," + (.45 * p.scale) + ")"; ctx.fill();
    }
    if (!reduce) raf = w.requestAnimationFrame(draw);
  }
  resize();
  w.addEventListener("resize", resize, { passive: true });
  if (reduce) draw(0); else raf = w.requestAnimationFrame(draw);
  const observer = new w.MutationObserver(() => {
    if (!d.body.contains(canvas)) {
      observer.disconnect(); w.cancelAnimationFrame(raf);
      w.removeEventListener("resize", resize);
    }
  });
  observer.observe(d.body, { childList: true, subtree: true });
})();
</script>
""",
        height=0,
        width=0,
    )
