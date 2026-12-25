import { useEffect, useRef } from "react";

interface NodePoint {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
  isHub: boolean;
  pulseOffset: number;
}

interface DataPacket {
  from: number;
  to: number;
  progress: number;
  speed: number;
  color: string;
}

/**
 * Purely presentational backdrop shared by the participant and ops consoles.
 * Renders a lightweight animated network topology with pulsing data packets
 * beneath the frosted-glass UI panels.
 */
export function ConsoleBackdrop() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const canvasEl: HTMLCanvasElement = canvas;
    const context: CanvasRenderingContext2D = ctx;

    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    let animationFrameId = 0;
    let width = window.innerWidth;
    let height = window.innerHeight;
    let nodes: NodePoint[] = [];
    let packets: DataPacket[] = [];

    const LINK_DISTANCE = 175;
    const MAX_PACKETS = 14;

    const initNodes = () => {
      const area = width * height;
      const count = Math.max(36, Math.min(78, Math.floor(area / 24000)));
      nodes = Array.from({ length: count }, (_, index) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.32,
        vy: (Math.random() - 0.5) * 0.32,
        radius: index % 7 === 0 ? 2.8 : 1.6 + Math.random() * 0.9,
        isHub: index % 7 === 0,
        pulseOffset: Math.random() * Math.PI * 2,
      }));
      packets = [];
    };

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvasEl.width = Math.floor(width * dpr);
      canvasEl.height = Math.floor(height * dpr);
      canvasEl.style.width = `${width}px`;
      canvasEl.style.height = `${height}px`;
      context.setTransform(dpr, 0, 0, dpr, 0, 0);
      initNodes();
    };

    const spawnPacket = (pairs: Array<[number, number]>) => {
      if (pairs.length === 0 || packets.length >= MAX_PACKETS) return;
      const [a, b] = pairs[Math.floor(Math.random() * pairs.length)];
      const forward = Math.random() > 0.5;
      packets.push({
        from: forward ? a : b,
        to: forward ? b : a,
        progress: 0,
        speed: 0.008 + Math.random() * 0.01,
        color: Math.random() > 0.22 ? "45, 212, 191" : "96, 165, 250",
      });
    };

    const render = (time: number) => {
      context.clearRect(0, 0, width, height);

      if (!prefersReducedMotion) {
        for (const node of nodes) {
          node.x += node.vx;
          node.y += node.vy;

          if (node.x < -20) node.x = width + 20;
          if (node.x > width + 20) node.x = -20;
          if (node.y < -20) node.y = height + 20;
          if (node.y > height + 20) node.y = -20;
        }
      }

      const activePairs: Array<[number, number]> = [];
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const dist = Math.hypot(dx, dy);

          if (dist < LINK_DISTANCE) {
            const alpha = (1 - dist / LINK_DISTANCE) * 0.22;
            context.beginPath();
            context.moveTo(a.x, a.y);
            context.lineTo(b.x, b.y);
            context.strokeStyle = `rgba(45, 212, 191, ${alpha.toFixed(3)})`;
            context.lineWidth = a.isHub || b.isHub ? 1 : 0.7;
            context.stroke();

            if (dist > 55) {
              activePairs.push([i, j]);
            }
          }
        }
      }

      if (!prefersReducedMotion && Math.random() < 0.08) {
        spawnPacket(activePairs);
      }

      if (!prefersReducedMotion) {
        for (let i = packets.length - 1; i >= 0; i--) {
          const packet = packets[i];
          const start = nodes[packet.from];
          const end = nodes[packet.to];

          if (!start || !end) {
            packets.splice(i, 1);
            continue;
          }

          const dist = Math.hypot(end.x - start.x, end.y - start.y);
          packet.progress += packet.speed;

          if (packet.progress >= 1 || dist > LINK_DISTANCE * 1.25) {
            packets.splice(i, 1);
            continue;
          }

          const px = start.x + (end.x - start.x) * packet.progress;
          const py = start.y + (end.y - start.y) * packet.progress;
          const tailProgress = Math.max(0, packet.progress - 0.14);
          const tx = start.x + (end.x - start.x) * tailProgress;
          const ty = start.y + (end.y - start.y) * tailProgress;

          const trailGrad = context.createLinearGradient(tx, ty, px, py);
          trailGrad.addColorStop(0, `rgba(${packet.color}, 0)`);
          trailGrad.addColorStop(1, `rgba(${packet.color}, 0.85)`);

          context.beginPath();
          context.moveTo(tx, ty);
          context.lineTo(px, py);
          context.strokeStyle = trailGrad;
          context.lineWidth = 2;
          context.stroke();

          context.beginPath();
          context.arc(px, py, 2.4, 0, Math.PI * 2);
          context.fillStyle = `rgba(${packet.color}, 0.95)`;
          context.shadowColor = `rgba(${packet.color}, 0.9)`;
          context.shadowBlur = 10;
          context.fill();
          context.shadowBlur = 0;
        }
      }

      for (const node of nodes) {
        if (node.isHub) {
          const pulse = 0.5 + 0.5 * Math.sin(time * 0.002 + node.pulseOffset);
          context.beginPath();
          context.arc(node.x, node.y, node.radius + 4 + pulse * 4, 0, Math.PI * 2);
          context.strokeStyle = `rgba(45, 212, 191, ${(0.12 + pulse * 0.16).toFixed(3)})`;
          context.lineWidth = 1;
          context.stroke();
        }

        context.beginPath();
        context.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
        context.fillStyle = node.isHub
          ? "rgba(45, 212, 191, 0.85)"
          : "rgba(148, 163, 184, 0.45)";
        context.fill();
      }

      if (!prefersReducedMotion) {
        animationFrameId = window.requestAnimationFrame(render);
      }
    };

    resize();
    animationFrameId = window.requestAnimationFrame(render);
    window.addEventListener("resize", resize);

    return () => {
      window.cancelAnimationFrame(animationFrameId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <>
      <div
        className="console-backdrop"
        aria-hidden="true"
        style={{
          background:
            "radial-gradient(900px 520px at 14% 8%, rgba(45, 212, 191, 0.14), transparent 65%), radial-gradient(760px 460px at 88% 18%, rgba(59, 130, 246, 0.12), transparent 60%), linear-gradient(180deg, #050a14 0%, #070f1d 55%, #040811 100%)",
        }}
      >
        <canvas ref={canvasRef} className="block h-full w-full opacity-90" />
      </div>
      <div className="console-backdrop-scrim" aria-hidden="true" />
    </>
  );
}
