import React, { useEffect, useRef } from 'react';

/**
 * Animated waveform & frequency bar visualizer for JARVIS voice state.
 */
const VoiceVisualizer = ({ isActive = false, mode = 'waveform' }) => {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let frameId;
    let phase = 0;

    const draw = () => {
      const { width, height } = canvas;
      ctx.clearRect(0, 0, width, height);

      const accent =
        getComputedStyle(document.documentElement)
          .getPropertyValue('--accent-primary')
          .trim() || '#00e5ff';

      ctx.strokeStyle = accent;
      ctx.fillStyle = accent;
      ctx.lineWidth = 2;

      if (mode === 'spectrum') {
        const bars = 24;
        const barWidth = width / bars - 3;
        for (let i = 0; i < bars; i++) {
          const amp = isActive
            ? (Math.sin(phase + i * 0.45) * 0.45 + 0.55) * (height * 0.78)
            : height * 0.12;
          const x = i * (barWidth + 3);
          const y = height - amp;
          ctx.fillRect(x, y, barWidth, amp);
        }
      } else {
        ctx.beginPath();
        const mid = height / 2;
        for (let x = 0; x <= width; x += 4) {
          const amplitude = isActive ? height * 0.34 : 2;
          const y =
            mid +
            Math.sin((x * 0.04) + phase) *
              amplitude *
              Math.sin((x / width) * Math.PI);
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }

      phase += isActive ? 0.18 : 0.03;
      frameId = requestAnimationFrame(draw);
    };

    draw();
    return () => cancelAnimationFrame(frameId);
  }, [isActive, mode]);

  return (
    <canvas
      ref={canvasRef}
      width={220}
      height={36}
      aria-label="Voice audio visualizer"
      style={{
        borderRadius: '6px',
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
      }}
    />
  );
};

export default VoiceVisualizer;
