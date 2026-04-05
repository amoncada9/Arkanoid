import React, { useEffect, useRef, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Trophy, Settings as SettingsIcon, Play, Pause, RotateCcw, Volume2, VolumeX, MousePointer2, Keyboard, Home } from 'lucide-react';
import { Brick, GameState, Settings, HighScore } from './types';
import { soundService } from './services/soundService';

const CANVAS_WIDTH = 600;
const CANVAS_HEIGHT = 600;
const PADDLE_WIDTH = 100;
const PADDLE_HEIGHT = 15;
const BALL_RADIUS = 8;
const BRICK_ROWS = 5;
const BRICK_COLS = 8;
const BRICK_HEIGHT = 20;
const BRICK_PADDING = 8;
const BRICK_OFFSET_TOP = 80;
const BRICK_OFFSET_LEFT = 35;

const COLORS = [
  '#00F5FF', // Cyan
  '#FF00FF', // Magenta
  '#39FF14', // Neon Green
  '#FF3131', // Neon Red
  '#FFFF00', // Yellow
  '#BC13FE', // Neon Purple
];

export default function App() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [gameState, setGameState] = useState<GameState>({
    score: 0,
    lives: 3,
    level: 1,
    status: 'MENU',
  });
  const [settings, setSettings] = useState<Settings>({
    controlType: 'MOUSE',
    soundEnabled: true,
  });
  const [highScores, setHighScores] = useState<HighScore[]>([]);

  // Game Objects Refs (to avoid re-renders in the loop)
  const paddleRef = useRef({ x: CANVAS_WIDTH / 2 - PADDLE_WIDTH / 2 });
  const ballRef = useRef({ 
    x: CANVAS_WIDTH / 2, 
    y: CANVAS_HEIGHT - 100, 
    dx: 4, 
    dy: -4 
  });
  const bricksRef = useRef<Brick[]>([]);
  const keysRef = useRef<{ [key: string]: boolean }>({});

  // Initialize High Scores
  useEffect(() => {
    const saved = localStorage.getItem('arkanoid_scores');
    if (saved) {
      setHighScores(JSON.parse(saved));
    }
  }, []);

  const saveScore = (score: number) => {
    const newScores = [...highScores, { score, date: new Date().toLocaleDateString() }]
      .sort((a, b) => b.score - a.score)
      .slice(0, 5);
    setHighScores(newScores);
    localStorage.setItem('arkanoid_scores', JSON.stringify(newScores));
  };

  const initBricks = () => {
    const bricks: Brick[] = [];
    const brickWidth = (CANVAS_WIDTH - BRICK_OFFSET_LEFT * 2 - (BRICK_COLS - 1) * BRICK_PADDING) / BRICK_COLS;
    
    for (let r = 0; r < BRICK_ROWS; r++) {
      for (let c = 0; c < BRICK_COLS; c++) {
        bricks.push({
          x: BRICK_OFFSET_LEFT + c * (brickWidth + BRICK_PADDING),
          y: BRICK_OFFSET_TOP + r * (BRICK_HEIGHT + BRICK_PADDING),
          width: brickWidth,
          height: BRICK_HEIGHT,
          color: COLORS[r % COLORS.length],
          active: true,
        });
      }
    }
    bricksRef.current = bricks;
  };

  const startGame = () => {
    setGameState({ score: 0, lives: 3, level: 1, status: 'PLAYING' });
    initBricks();
    resetBall(1);
  };

  const resetBall = (level: number = gameState.level) => {
    const speedMultiplier = 1 + (level - 1) * 0.15;
    const baseSpeed = 4 * speedMultiplier;
    
    ballRef.current = {
      x: CANVAS_WIDTH / 2,
      y: CANVAS_HEIGHT - 100,
      dx: (Math.random() - 0.5) * (baseSpeed * 2), 
      dy: -baseSpeed,
    };
  };

  // Game Loop
  useEffect(() => {
    if (gameState.status !== 'PLAYING') return;

    let animationFrameId: number;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');

    const update = () => {
      if (gameState.status !== 'PLAYING') return;

      const ball = ballRef.current;
      const paddle = paddleRef.current;

      // Move Paddle (Keyboard)
      if (settings.controlType === 'KEYBOARD') {
        if (keysRef.current['ArrowLeft'] || keysRef.current['a']) {
          paddle.x = Math.max(0, paddle.x - 8);
        }
        if (keysRef.current['ArrowRight'] || keysRef.current['d']) {
          paddle.x = Math.min(CANVAS_WIDTH - PADDLE_WIDTH, paddle.x + 8);
        }
      }

      // Move Ball
      ball.x += ball.dx;
      ball.y += ball.dy;

      // Wall Collisions
      if (ball.x + BALL_RADIUS > CANVAS_WIDTH || ball.x - BALL_RADIUS < 0) {
        ball.dx *= -1;
      }
      if (ball.y - BALL_RADIUS < 0) {
        ball.dy *= -1;
      }

      // Paddle Collision
      if (
        ball.y + BALL_RADIUS > CANVAS_HEIGHT - 20 - PADDLE_HEIGHT &&
        ball.y - BALL_RADIUS < CANVAS_HEIGHT - 20 &&
        ball.x > paddle.x &&
        ball.x < paddle.x + PADDLE_WIDTH
      ) {
        // Calculate hit position to change angle
        const hitPos = (ball.x - (paddle.x + PADDLE_WIDTH / 2)) / (PADDLE_WIDTH / 2);
        ball.dy = -Math.abs(ball.dy);
        ball.dx = hitPos * 8;
        
        // Ensure ball doesn't get stuck
        ball.y = CANVAS_HEIGHT - 20 - PADDLE_HEIGHT - BALL_RADIUS;

        if (settings.soundEnabled) soundService.playPaddleHit();
      }

      // Brick Collisions
      bricksRef.current.forEach((brick) => {
        if (!brick.active) return;

        if (
          ball.x + BALL_RADIUS > brick.x &&
          ball.x - BALL_RADIUS < brick.x + brick.width &&
          ball.y + BALL_RADIUS > brick.y &&
          ball.y - BALL_RADIUS < brick.y + brick.height
        ) {
          brick.active = false;
          ball.dy *= -1;
          setGameState((prev) => ({ ...prev, score: prev.score + 10 }));
          if (settings.soundEnabled) soundService.playBrickHit();
        }
      });

      // Bottom Collision (Lose Life)
      if (ball.y + BALL_RADIUS > CANVAS_HEIGHT) {
        setGameState((prev) => {
          const newLives = prev.lives - 1;
          if (newLives <= 0) {
            saveScore(prev.score);
            if (settings.soundEnabled) soundService.playGameOver();
            return { ...prev, lives: 0, status: 'GAMEOVER' };
          }
          if (settings.soundEnabled) soundService.playLoseLife();
          resetBall();
          return { ...prev, lives: newLives };
        });
      }

      // Win Condition (Next Level)
      if (bricksRef.current.length > 0 && bricksRef.current.every((b) => !b.active)) {
        setGameState((prev) => {
          const nextLevel = prev.level + 1;
          initBricks();
          resetBall(nextLevel);
          return { ...prev, level: nextLevel };
        });
      }
    };

    const draw = () => {
      if (!ctx) return;

      // Clear
      ctx.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

      // Background Glow
      const gradient = ctx.createRadialGradient(
        CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, 0,
        CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, CANVAS_WIDTH
      );
      gradient.addColorStop(0, '#0a0a0a');
      gradient.addColorStop(1, '#000000');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

      // Draw Bricks
      bricksRef.current.forEach((brick) => {
        if (!brick.active) return;
        ctx.fillStyle = brick.color;
        ctx.shadowBlur = 10;
        ctx.shadowColor = brick.color;
        ctx.fillRect(brick.x, brick.y, brick.width, brick.height);
        ctx.shadowBlur = 0;
      });

      // Draw Paddle
      ctx.fillStyle = '#39FF14';
      ctx.shadowBlur = 15;
      ctx.shadowColor = '#39FF14';
      ctx.fillRect(paddleRef.current.x, CANVAS_HEIGHT - 20 - PADDLE_HEIGHT, PADDLE_WIDTH, PADDLE_HEIGHT);
      ctx.shadowBlur = 0;

      // Draw Ball
      ctx.beginPath();
      ctx.arc(ballRef.current.x, ballRef.current.y, BALL_RADIUS, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.shadowBlur = 10;
      ctx.shadowColor = '#FFFFFF';
      ctx.fill();
      ctx.closePath();
      ctx.shadowBlur = 0;

      update();
      animationFrameId = requestAnimationFrame(draw);
    };

    draw();

    return () => cancelAnimationFrame(animationFrameId);
  }, [gameState.status, settings.controlType]);

  // Input Handlers
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      keysRef.current[e.key] = true;
      if (e.key === 'p' || e.key === 'P') {
        setGameState(prev => ({
          ...prev,
          status: prev.status === 'PLAYING' ? 'PAUSED' : prev.status === 'PAUSED' ? 'PLAYING' : prev.status
        }));
      }
      if (e.key === 'Escape') {
        setGameState(prev => ({ ...prev, status: 'MENU' }));
      }
      if (e.key === 'm' || e.key === 'M') {
        setSettings(s => ({ ...s, soundEnabled: !s.soundEnabled }));
      }
    };
    const handleKeyUp = (e: KeyboardEvent) => {
      keysRef.current[e.key] = false;
    };

    const handleMouseMove = (e: MouseEvent) => {
      if (settings.controlType !== 'MOUSE' || gameState.status !== 'PLAYING') return;
      const canvas = canvasRef.current;
      if (!canvas) return;
      const rect = canvas.getBoundingClientRect();
      const root = document.documentElement;
      const mouseX = e.clientX - rect.left - root.scrollLeft;
      paddleRef.current.x = Math.max(0, Math.min(CANVAS_WIDTH - PADDLE_WIDTH, mouseX - PADDLE_WIDTH / 2));
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);
    window.addEventListener('mousemove', handleMouseMove);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
      window.removeEventListener('mousemove', handleMouseMove);
    };
  }, [settings.controlType, gameState.status]);

  return (
    <div className="min-h-screen bg-[#050505] text-white font-sans flex flex-col items-center justify-center p-4 overflow-hidden">
      {/* Header */}
      <div className="w-full max-w-[600px] flex justify-between items-center mb-4 px-2">
        <div className="flex flex-col">
          <h1 className="text-2xl font-black tracking-tighter italic text-cyan-400">ARKANOID ULTRA</h1>
          <div className="flex gap-4 text-xs font-mono opacity-60">
            <span>LVL: {gameState.level}</span>
            <span>SCORE: {gameState.score.toString().padStart(6, '0')}</span>
            <span>LIVES: {Array(gameState.lives).fill('❤').join('')}</span>
          </div>
        </div>
        <div className="flex gap-2">
          <button 
            onClick={() => setGameState(prev => ({ ...prev, status: 'SETTINGS' }))}
            className="p-2 hover:bg-white/10 rounded-full transition-colors"
          >
            <SettingsIcon size={20} />
          </button>
        </div>
      </div>

      {/* Game Container */}
      <div className="relative border border-white/10 rounded-2xl overflow-hidden shadow-2xl shadow-cyan-500/10">
        <canvas
          ref={canvasRef}
          width={CANVAS_WIDTH}
          height={CANVAS_HEIGHT}
          className="bg-black cursor-none"
        />

        {/* Overlays */}
        <AnimatePresence>
          {gameState.status === 'MENU' && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/80 backdrop-blur-sm flex flex-col items-center justify-center p-8 text-center"
            >
              <motion.h2 
                initial={{ y: 20 }}
                animate={{ y: 0 }}
                className="text-6xl font-black italic tracking-tighter mb-8 text-transparent bg-clip-text bg-gradient-to-b from-cyan-400 to-blue-600"
              >
                ULTRA
              </motion.h2>

              <div className="w-full max-w-xs mb-12">
                <h3 className="text-xs font-mono uppercase tracking-widest opacity-50 mb-4 flex items-center justify-center gap-2">
                  <Trophy size={14} /> High Scores
                </h3>
                <div className="space-y-2">
                  {highScores.length > 0 ? highScores.map((s, i) => (
                    <div key={i} className="flex justify-between font-mono text-sm border-b border-white/5 pb-1">
                      <span className="opacity-50">{i + 1}.</span>
                      <span>{s.score.toString().padStart(6, '0')}</span>
                      <span className="opacity-30 text-[10px]">{s.date}</span>
                    </div>
                  )) : (
                    <div className="text-xs opacity-30 italic">No scores yet</div>
                  )}
                </div>
              </div>

              <button 
                onClick={startGame}
                className="group relative px-12 py-4 bg-cyan-500 text-black font-bold rounded-full overflow-hidden transition-all hover:scale-105 active:scale-95"
              >
                <div className="absolute inset-0 bg-white/20 translate-y-full group-hover:translate-y-0 transition-transform" />
                <span className="relative flex items-center gap-2">
                  <Play size={20} fill="currentColor" /> START MISSION
                </span>
              </button>
              
              <p className="mt-8 text-[10px] font-mono opacity-40 uppercase tracking-widest">
                Use {settings.controlType === 'MOUSE' ? 'Mouse' : 'A/D Keys'} to move
              </p>
            </motion.div>
          )}

          {gameState.status === 'PAUSED' && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/60 backdrop-blur-md flex flex-col items-center justify-center"
            >
              <h2 className="text-4xl font-black italic mb-8">PAUSED</h2>
              <div className="flex gap-4">
                <button 
                  onClick={() => setGameState(prev => ({ ...prev, status: 'PLAYING' }))}
                  className="p-4 bg-white text-black rounded-full hover:scale-110 transition-transform"
                >
                  <Play size={32} fill="currentColor" />
                </button>
                <button 
                  onClick={() => setGameState(prev => ({ ...prev, status: 'MENU' }))}
                  className="p-4 bg-white/10 rounded-full hover:scale-110 transition-transform"
                >
                  <Home size={32} />
                </button>
              </div>
            </motion.div>
          )}

          {gameState.status === 'GAMEOVER' && (
            <motion.div 
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/90 flex flex-col items-center justify-center p-12 text-center"
            >
              <h2 className="text-5xl font-black italic mb-2 text-red-500">MISSION FAILED</h2>
              <p className="text-xs font-mono opacity-50 mb-8 uppercase tracking-widest">Final Score</p>
              <div className="text-7xl font-black mb-12 tabular-nums">{gameState.score}</div>
              
              <div className="flex gap-4">
                <button 
                  onClick={startGame}
                  className="px-8 py-3 bg-white text-black font-bold rounded-full flex items-center gap-2 hover:bg-cyan-400 transition-colors"
                >
                  <RotateCcw size={20} /> TRY AGAIN
                </button>
                <button 
                  onClick={() => setGameState(prev => ({ ...prev, status: 'MENU' }))}
                  className="px-8 py-3 bg-white/10 font-bold rounded-full hover:bg-white/20 transition-colors"
                >
                  MENU
                </button>
              </div>
            </motion.div>
          )}

          {gameState.status === 'SETTINGS' && (
            <motion.div 
              initial={{ x: '100%' }}
              animate={{ x: 0 }}
              exit={{ x: '100%' }}
              className="absolute inset-0 bg-[#0a0a0a] p-8 flex flex-col"
            >
              <div className="flex justify-between items-center mb-12">
                <h2 className="text-2xl font-black italic">SETTINGS</h2>
                <button onClick={() => setGameState(prev => ({ ...prev, status: 'MENU' }))} className="p-2 opacity-50 hover:opacity-100">
                  <Home size={24} />
                </button>
              </div>

              <div className="space-y-8">
                <div className="space-y-4">
                  <label className="text-[10px] font-mono opacity-40 uppercase tracking-widest">Control Mode</label>
                  <div className="grid grid-cols-2 gap-2">
                    <button 
                      onClick={() => setSettings(s => ({ ...s, controlType: 'MOUSE' }))}
                      className={`p-4 rounded-xl border flex flex-col items-center gap-2 transition-all ${settings.controlType === 'MOUSE' ? 'bg-cyan-500/20 border-cyan-500 text-cyan-400' : 'bg-white/5 border-white/10 opacity-50'}`}
                    >
                      <MousePointer2 size={24} />
                      <span className="text-xs font-bold">MOUSE</span>
                    </button>
                    <button 
                      onClick={() => setSettings(s => ({ ...s, controlType: 'KEYBOARD' }))}
                      className={`p-4 rounded-xl border flex flex-col items-center gap-2 transition-all ${settings.controlType === 'KEYBOARD' ? 'bg-cyan-500/20 border-cyan-500 text-cyan-400' : 'bg-white/5 border-white/10 opacity-50'}`}
                    >
                      <Keyboard size={24} />
                      <span className="text-xs font-bold">KEYBOARD</span>
                    </button>
                  </div>
                </div>

                <div className="space-y-4">
                  <label className="text-[10px] font-mono opacity-40 uppercase tracking-widest">Audio</label>
                  <button 
                    onClick={() => setSettings(s => ({ ...s, soundEnabled: !s.soundEnabled }))}
                    className="w-full p-4 bg-white/5 border border-white/10 rounded-xl flex items-center justify-between"
                  >
                    <div className="flex items-center gap-3">
                      {settings.soundEnabled ? <Volume2 size={20} /> : <VolumeX size={20} />}
                      <span className="text-xs font-bold">GAME SOUNDS</span>
                    </div>
                    <div className={`w-10 h-5 rounded-full p-1 transition-colors ${settings.soundEnabled ? 'bg-cyan-500' : 'bg-white/10'}`}>
                      <div className={`w-3 h-3 bg-white rounded-full transition-transform ${settings.soundEnabled ? 'translate-x-5' : 'translate-x-0'}`} />
                    </div>
                  </button>
                </div>
              </div>

              <div className="mt-auto text-center opacity-20 text-[10px] font-mono">
                ARKANOID ULTRA V1.0.0
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Footer Info */}
      <div className="mt-8 text-[10px] font-mono opacity-30 uppercase tracking-[0.3em] flex gap-8">
        <span>[P] PAUSE</span>
        <span>[ESC] QUIT</span>
        <span>[M] MUTE</span>
      </div>
    </div>
  );
}
