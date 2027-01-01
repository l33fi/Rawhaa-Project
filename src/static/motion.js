// Lively background parallax & clearer hero constellation canvas for Rawhaa

(function () {
  // 1. Responsive mouse parallax on geometric SVG wrappers
  const shapes = document.querySelectorAll("[data-parallax]");
  let targetX = 0;
  let targetY = 0;
  let currentX = 0;
  let currentY = 0;

  if (shapes.length > 0) {
    window.addEventListener(
      "mousemove",
      (event) => {
        targetX = event.clientX / window.innerWidth - 0.5;
        targetY = event.clientY / window.innerHeight - 0.5;
      },
      { passive: true }
    );

    const animateParallax = () => {
      currentX += (targetX - currentX) * 0.08;
      currentY += (targetY - currentY) * 0.08;

      shapes.forEach((el) => {
        const strength = parseFloat(el.dataset.parallax) || 22;
        const moveX = (currentX * strength).toFixed(2);
        const moveY = (currentY * strength).toFixed(2);
        el.style.translate = `${moveX}px ${moveY}px`;
      });

      requestAnimationFrame(animateParallax);
    };

    requestAnimationFrame(animateParallax);
  }

  // 2. Clearer constellation canvas inside the hero section
  const canvas = document.getElementById("hero-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  const container = canvas.parentElement;
  let width = 0;
  let height = 0;
  let dots = [];
  const mouse = { x: null, y: null };

  const buildDots = () => {
    const count = Math.min(54, Math.max(24, Math.floor((width * height) / 17000)));
    dots = Array.from({ length: count }, (_, index) => {
      let color = "rgba(15, 41, 66, 0.34)";
      if (index % 7 === 0) {
        color = "rgba(200, 100, 60, 0.45)";
      } else if (index % 3 === 0) {
        color = "rgba(26, 158, 150, 0.56)";
      }

      return {
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.55,
        vy: (Math.random() - 0.5) * 0.55,
        r: 2 + Math.random() * 2.2,
        color,
        isHollow: index % 5 === 0,
      };
    });
  };

  const resize = () => {
    const rect = container.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = rect.width;
    height = rect.height;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    buildDots();
  };

  container.addEventListener(
    "mousemove",
    (event) => {
      const rect = container.getBoundingClientRect();
      mouse.x = event.clientX - rect.left;
      mouse.y = event.clientY - rect.top;
    },
    { passive: true }
  );

  container.addEventListener("mouseleave", () => {
    mouse.x = null;
    mouse.y = null;
  });

  const drawFrame = () => {
    if (!document.hidden) {
      ctx.clearRect(0, 0, width, height);

      for (let i = 0; i < dots.length; i++) {
        const d = dots[i];
        d.x += d.vx;
        d.y += d.vy;

        if (d.x < 0 || d.x > width) d.vx *= -1;
        if (d.y < 0 || d.y > height) d.vy *= -1;

        if (mouse.x !== null && mouse.y !== null) {
          const dx = mouse.x - d.x;
          const dy = mouse.y - d.y;
          const dist = Math.hypot(dx, dy);
          if (dist < 165 && dist > 1) {
            d.x += (dx / dist) * 0.42;
            d.y += (dy / dist) * 0.42;
          }
        }

        // Draw solid dot or crisp hollow ring
        ctx.beginPath();
        ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
        if (d.isHollow) {
          ctx.strokeStyle = d.color;
          ctx.lineWidth = 1.4;
          ctx.stroke();
        } else {
          ctx.fillStyle = d.color;
          ctx.fill();
        }

        // Draw connecting hairlines between nearby nodes
        for (let j = i + 1; j < dots.length; j++) {
          const other = dots[j];
          const dist = Math.hypot(d.x - other.x, d.y - other.y);
          if (dist < 145) {
            const alpha = (1 - dist / 145) * 0.24;
            ctx.beginPath();
            ctx.moveTo(d.x, d.y);
            ctx.lineTo(other.x, other.y);
            ctx.strokeStyle = `rgba(15, 41, 66, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1.05;
            ctx.stroke();
          }
        }
      }
    }

    requestAnimationFrame(drawFrame);
  };

  window.addEventListener("resize", resize);
  resize();
  requestAnimationFrame(drawFrame);
})();
