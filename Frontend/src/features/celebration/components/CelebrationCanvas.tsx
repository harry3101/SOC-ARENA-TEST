import { useEffect, useRef } from "react";

type Particle = {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  rotation: number;
  rotationSpeed: number;
  color: string;
  shape: "rect" | "circle";
  life: number;
  ttl: number;
};

const COLORS = ["#2dd4bf", "#60a5fa", "#fbbf24", "#f87171", "#a78bfa", "#4ade80"];
const GRAVITY = 0.24;

function randomBetween(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function createParticle(x: number, y: number, angle: number, speed: number): Particle {
  return {
    x,
    y,
    vx: Math.cos(angle) * speed,
    vy: Math.sin(angle) * speed,
    size: randomBetween(5, 11),
    rotation: randomBetween(0, Math.PI * 2),
    rotationSpeed: randomBetween(-0.22, 0.22),
    color: COLORS[Math.floor(Math.random() * COLORS.length)],
    shape: Math.random() > 0.35 ? "rect" : "circle",
    life: 0,
    ttl: randomBetween(95, 150),
  };
}

export function CelebrationCanvas({ burst }: { burst: number }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const frameRef = useRef<number | null>(null);
  const runningRef = useRef(false);
  const particlesRef = useRef<Particle[]>([]);
  const sizeRef = useRef({ width: 0, height: 0, dpr: 1 });

  useEffect(() => {
    return () => {
      if (frameRef.current !== null) {
        window.cancelAnimationFrame(frameRef.current);
      }
      particlesRef.current = [];
      runningRef.current = false;
    };
  }, []);

  useEffect(() => {
    if (burst === 0) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const canvas = canvasRef.current;
    if (!canvas) return;

    const width = window.innerWidth;
    const height = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    sizeRef.current = { width, height, dpr };

    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);

    const context = canvas.getContext("2d");
    if (!context) return;
    context.setTransform(dpr, 0, 0, dpr, 0, 0);

    const spawnCannon = (
      originX: number,
      originY: number,
      angle: number,
      count: number,
    ) => {
      for (let index = 0; index < count; index += 1) {
        const spread = randomBetween(-0.45, 0.45);
        particlesRef.current.push(
          createParticle(
            originX,
            originY,
            angle + spread,
            randomBetween(8, 17),
          ),
        );
      }
    };

    const spawnRadial = (originX: number, originY: number, count: number) => {
      for (let index = 0; index < count; index += 1) {
        particlesRef.current.push(
          createParticle(
            originX,
            originY,
            randomBetween(0, Math.PI * 2),
            randomBetween(5, 12),
          ),
        );
      }
    };

    spawnCannon(width * 0.12, height * 0.92, -Math.PI / 3, 75);
    spawnCannon(width * 0.88, height * 0.92, (-Math.PI * 2) / 3, 75);
    spawnRadial(width / 2, height * 0.24, 45);

    if (runningRef.current) return;
    runningRef.current = true;

    const tick = () => {
      const currentCanvas = canvasRef.current;
      const currentContext = currentCanvas?.getContext("2d");
      if (!currentCanvas || !currentContext) {
        runningRef.current = false;
        return;
      }

      const { width: frameWidth, height: frameHeight, dpr: frameDpr } =
        sizeRef.current;
      currentContext.setTransform(frameDpr, 0, 0, frameDpr, 0, 0);
      currentContext.clearRect(0, 0, frameWidth, frameHeight);

      const particles = particlesRef.current;
      for (let index = particles.length - 1; index >= 0; index -= 1) {
        const particle = particles[index];
        particle.life += 1;
        particle.vy += GRAVITY;
        particle.vx *= 0.994;
        particle.vy *= 0.994;
        particle.x += particle.vx;
        particle.y += particle.vy;
        particle.rotation += particle.rotationSpeed;

        if (
          particle.life >= particle.ttl ||
          particle.y > frameHeight + 60 ||
          particle.x < -60 ||
          particle.x > frameWidth + 60
        ) {
          particles.splice(index, 1);
          continue;
        }

        const opacity = Math.max(0, 1 - particle.life / particle.ttl);
        currentContext.save();
        currentContext.globalAlpha = opacity;
        currentContext.translate(particle.x, particle.y);
        currentContext.rotate(particle.rotation);
        currentContext.fillStyle = particle.color;

        if (particle.shape === "circle") {
          currentContext.beginPath();
          currentContext.arc(0, 0, particle.size / 2, 0, Math.PI * 2);
          currentContext.fill();
        } else {
          currentContext.fillRect(
            -particle.size / 2,
            -particle.size / 3,
            particle.size,
            particle.size * 0.66,
          );
        }

        currentContext.restore();
      }

      if (particles.length === 0) {
        currentContext.clearRect(0, 0, frameWidth, frameHeight);
        runningRef.current = false;
        frameRef.current = null;
        return;
      }

      frameRef.current = window.requestAnimationFrame(tick);
    };

    frameRef.current = window.requestAnimationFrame(tick);
  }, [burst]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-[60] h-screen w-screen"
    />
  );
}
