export interface Brick {
  x: number;
  y: number;
  width: number;
  height: number;
  color: string;
  active: boolean;
}

export interface GameState {
  score: number;
  lives: number;
  level: number;
  status: 'MENU' | 'PLAYING' | 'PAUSED' | 'GAMEOVER' | 'SETTINGS';
}

export interface Settings {
  controlType: 'MOUSE' | 'KEYBOARD';
  soundEnabled: boolean;
}

export interface HighScore {
  score: number;
  date: string;
}
