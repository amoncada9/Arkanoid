import arcade
import random
import os
import math

# --- CONFIGURACIÓN ---
SCREEN_TITLE = "ARKANOID ULTRA - MOBILE READY"

# Estados
STATE_MENU = 0
STATE_GAME = 1
STATE_SETTINGS = 2
STATE_GAMEOVER = 3

class ArkanoidUltra(arcade.Window):
    def __init__(self):
        # Intentamos obtener el tamaño real para no desbordar en móviles pequeños
        try:
            display_width, display_height = arcade.get_display_size()
            # 420px es un ancho ideal para portrait, pero si el móvil es más pequeño, nos adaptamos
            width = min(display_width, 420)
            height = min(display_height, 750)
        except:
            width = 420
            height = 700
        
        super().__init__(width, height, SCREEN_TITLE, resizable=True)
        arcade.set_background_color(arcade.color.BLACK)
        
        self.state = STATE_MENU
        self.score = 0
        self.lives = 3
        self.level = 1
        self.paused = False
        
        # Ajustes
        self.control_mouse = True
        self.sound_enabled = True
        
        # Sprites
        self.paddle_list = arcade.SpriteList()
        self.ball_list = arcade.SpriteList()
        self.brick_list = arcade.SpriteList()
        self.powerup_list = arcade.SpriteList()
        self.laser_list = arcade.SpriteList()
        
        # Sonidos (Recursos internos de Arcade)
        self.snd_hit = arcade.load_sound(":resources:sounds/coin1.wav")
        self.snd_brick = arcade.load_sound(":resources:sounds/hit2.wav")
        self.snd_lose = arcade.load_sound(":resources:sounds/lose2.wav")
        self.snd_gameover = arcade.load_sound(":resources:sounds/gameover2.wav")
        self.snd_laser = arcade.load_sound(":resources:sounds/laser1.wav")

        # Estado del Laser
        self.laser_timer = 0
        self.ball_stuck = True

        # Objetos de Texto para optimización
        self.setup_text_objects()
        self.setup_menu()

    def setup_text_objects(self):
        # Menú
        self.txt_title = arcade.Text("ARKANOID ULTRA", self.width/2, self.height * 0.85, arcade.color.CYAN, 32, anchor_x="center", bold=True, italic=True)
        self.txt_start_btn = arcade.Text("EMPEZAR JUEGO", self.width/2, self.height * 0.65, arcade.color.WHITE, 18, anchor_x="center", bold=True)
        self.txt_settings_btn = arcade.Text("AJUSTES", self.width/2, self.height * 0.52, arcade.color.WHITE, 18, anchor_x="center", bold=True)
        self.txt_ranking_label = arcade.Text("RANKING", self.width/2, self.height * 0.38, arcade.color.YELLOW, 16, anchor_x="center")
        self.txt_high_scores = [] # Se llena dinámicamente
        
        # Juego
        self.txt_stats = arcade.Text("", 20, self.height - 30, arcade.color.CYAN, 12)
        self.txt_lives = arcade.Text("", self.width - 120, self.height - 30, arcade.color.RED, 12)
        self.txt_paused = arcade.Text("PAUSADO", self.width/2, self.height/2, arcade.color.WHITE, 30, anchor_x="center")
        self.txt_pause_btn = arcade.Text("⏸", self.width - 30, self.height - 30, arcade.color.WHITE, 20, anchor_x="center")
        self.txt_laser_active = arcade.Text("LASER ACTIVO", self.width/2, 50, arcade.color.RED_ORANGE, 10, anchor_x="center")
        
        # Ajustes
        self.txt_settings_title = arcade.Text("AJUSTES", self.width/2, self.height * 0.85, arcade.color.CYAN, 28, anchor_x="center", bold=True)
        self.txt_control_mode = arcade.Text("", self.width/2, self.height * 0.65, arcade.color.WHITE, 18, anchor_x="center", bold=True)
        self.txt_sound_mode = arcade.Text("", self.width/2, self.height * 0.52, arcade.color.WHITE, 18, anchor_x="center", bold=True)
        self.txt_settings_back = arcade.Text("VOLVER AL MENÚ", self.width/2, self.height * 0.30, arcade.color.GRAY, 16, anchor_x="center", bold=True)
        self.txt_settings_help = arcade.Text("(TOCA LOS BOTONES PARA CAMBIAR)", self.width/2, self.height * 0.15, arcade.color.DARK_GRAY, 10, anchor_x="center")

        # Game Over
        self.txt_gameover_title = arcade.Text("MISIÓN FALLIDA", self.width/2, self.height * 0.66, arcade.color.RED, 40, anchor_x="center", bold=True)
        self.txt_final_score = arcade.Text("", self.width/2, self.height * 0.53, arcade.color.WHITE, 20, anchor_x="center")
        self.txt_retry = arcade.Text("TOCA PARA REINTENTAR", self.width/2, self.height * 0.33, arcade.color.CYAN, 15, anchor_x="center")

    def setup_menu(self):
        self.state = STATE_MENU
        self.high_scores = self.cargar_ranking()
        self.txt_high_scores = []
        for i, s in enumerate(self.high_scores):
            self.txt_high_scores.append(
                arcade.Text(f"{i+1}. {s} PTS", self.width/2, (self.height * 0.32) - (i*22), arcade.color.WHITE, 12, anchor_x="center")
            )

    def on_resize(self, width, height):
        super().on_resize(width, height)
        self.setup_text_objects()
        if self.state == STATE_MENU:
            self.setup_menu()

    def setup_game(self):
        self.state = STATE_GAME
        self.score = 0
        self.lives = 3
        self.level = 1
        self.paused = False
        self.ball_stuck = True
        
        self.paddle_list.clear()
        self.ball_list.clear()
        self.brick_list.clear()
        self.powerup_list.clear()
        self.laser_list.clear()
        self.laser_timer = 0
        
        self.crear_pala()
        self.paddle.width = 100 # Asegurar tamaño inicial
        self.crear_pelota()
        self.crear_ladrillos()

    def crear_pala(self):
        self.paddle = arcade.SpriteSolidColor(100, 15, arcade.color.NEON_GREEN)
        self.paddle.center_x = self.width // 2
        self.paddle.bottom = 20
        self.paddle_list.append(self.paddle)

    def crear_ladrillos(self):
        self.brick_list.clear()
        colors = [arcade.color.CYAN, arcade.color.MAGENTA, arcade.color.LIME_GREEN, 
                  arcade.color.RED, arcade.color.YELLOW, arcade.color.PURPLE]
        
        # Definición de patrones por nivel
        layout = []
        if self.level == 1:
            # Rejilla estándar
            layout = [[1 for _ in range(8)] for _ in range(5)]
        elif self.level == 2:
            # Pirámide
            for r in range(5):
                row = [0] * 8
                for c in range(r, 8-r):
                    if c >= 0 and c < 8: row[c] = 1
                layout.append(row)
        elif self.level == 3:
            # Cuadrado hueco
            for r in range(5):
                if r == 0 or r == 4: layout.append([1]*8)
                else: layout.append([1, 0, 0, 0, 0, 0, 0, 1])
        elif self.level == 4:
            # Forma de X
            for r in range(5):
                row = [0] * 8
                row[r] = 1
                row[7-r] = 1
                layout.append(row)
        else:
            # Aleatorio para niveles superiores
            for r in range(5):
                layout.append([1 if random.random() > 0.3 else 0 for _ in range(8)])

        # Calcular el ancho total de los ladrillos para centrarlos
        total_bricks_width = 8 * 64 + 7 * 4
        start_x = (self.width - total_bricks_width) / 2 + 32

        for row_idx, row_data in enumerate(layout):
            for col_idx, exists in enumerate(row_data):
                if exists:
                    brick = arcade.SpriteSolidColor(64, 20, arcade.color.WHITE)
                    # Ladrillos reforzados (2 golpes) a partir del nivel 2
                    if self.level >= 2 and random.random() < 0.1: # Reducido al 10% de probabilidad
                        brick.health = 2
                        brick.color = arcade.color.SILVER
                    else:
                        brick.health = 1
                        brick.color = colors[row_idx % len(colors)]
                    
                    brick.center_x = start_x + (col_idx * 68)
                    brick.center_y = self.height - 100 - (row_idx * 28)
                    self.brick_list.append(brick)

    def spawn_powerup(self, x, y):
        if random.random() < 0.15: # 15% de probabilidad real
            p_type = random.choice(["WIDE", "MULTI", "LASER"])
            if p_type == "WIDE": color = arcade.color.GOLD
            elif p_type == "MULTI": color = arcade.color.AZURE
            else: color = arcade.color.RED_ORANGE
            
            powerup = arcade.SpriteSolidColor(20, 20, color)
            powerup.center_x = x
            powerup.center_y = y
            powerup.change_y = -3
            powerup.type = p_type
            self.powerup_list.append(powerup)

    def crear_pelota(self):
        speed_mult = 1 + (self.level - 1) * 0.15
        ball = arcade.SpriteCircle(8, arcade.color.WHITE)
        ball.center_x = self.paddle.center_x
        ball.bottom = self.paddle.top + 1
        
        if self.ball_stuck:
            ball.change_x = 0
            ball.change_y = 0
        else:
            ball.change_x = random.uniform(-4, 4) * speed_mult
            ball.change_y = 5 * speed_mult
            
        self.ball_list.append(ball)

    def on_draw(self):
        self.clear()
        
        if self.state == STATE_MENU:
            self.txt_title.draw()
            
            # Botones del Menú - Ancho contenido para móvil
            btn_width = min(self.width * 0.8, 300)
            
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.65, btn_width, 50, arcade.color.DARK_BLUE_GRAY)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.65, btn_width, 50, arcade.color.CYAN, 2)
            self.txt_start_btn.draw()
            
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.52, btn_width, 50, arcade.color.DARK_BLUE_GRAY)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.52, btn_width, 50, arcade.color.WHITE, 1)
            self.txt_settings_btn.draw()
            
            self.txt_ranking_label.draw()
            for txt in self.txt_high_scores:
                txt.draw()

        elif self.state == STATE_GAME:
            # Usamos el método draw() de las listas, que es compatible con todas las versiones
            self.brick_list.draw()
            self.powerup_list.draw()
            self.laser_list.draw()
            self.paddle_list.draw()
            self.ball_list.draw()
            
            self.txt_stats.text = f"LVL: {self.level} | SCORE: {self.score:06}"
            self.txt_stats.draw()
            
            # Indicador de Laser
            if self.laser_timer > 0:
                self.txt_laser_active.draw()
            
            self.txt_lives.text = f"VIDAS: {'❤' * self.lives}"
            self.txt_lives.draw()
            self.txt_pause_btn.draw()
            
            if self.paused:
                # Dibujamos el fondo de pausa de forma compatible
                if hasattr(arcade, 'draw_rectangle_filled'):
                    arcade.draw_rectangle_filled(self.width/2, self.height/2, self.width, self.height, (0,0,0,150))
                else:
                    # Compatibilidad con Arcade 3.0+
                    arcade.draw_rect_filled(arcade.XYWH(self.width/2, self.height/2, self.width, self.height), (0,0,0,150))
                self.txt_paused.draw()

        elif self.state == STATE_SETTINGS:
            self.txt_settings_title.draw()
            
            # Ancho de botones contenido - Más estrecho para evitar sensación de "muy ancho"
            btn_width = min(self.width * 0.8, 280)
            
            # Botón Control
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.65, btn_width, 60, arcade.color.DARK_BLUE_GRAY)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.65, btn_width, 60, arcade.color.WHITE, 2)
            c_mode = "RATÓN" if self.control_mouse else "TECLADO"
            self.txt_control_mode.text = f"CONTROL: {c_mode}"
            self.txt_control_mode.draw()
            
            # Botón Sonido
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.52, btn_width, 60, arcade.color.DARK_BLUE_GRAY)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.52, btn_width, 60, arcade.color.WHITE, 2)
            s_mode = "SÍ" if self.sound_enabled else "NO"
            self.txt_sound_mode.text = f"SONIDO: {s_mode}"
            self.txt_sound_mode.draw()
            
            # Botón Volver
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.30, btn_width, 60, arcade.color.BITTER_LEMON)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.30, btn_width, 60, arcade.color.WHITE, 2)
            self.txt_settings_back.color = arcade.color.BLACK
            self.txt_settings_back.draw()
            
            self.txt_settings_help.draw()

        elif self.state == STATE_GAMEOVER:
            self.txt_gameover_title.draw()
            self.txt_final_score.text = f"PUNTUACIÓN FINAL: {self.score}"
            self.txt_final_score.draw()
            
            # Botón Reintentar - Ancho contenido
            btn_width = min(self.width * 0.8, 300)
            arcade.draw_rectangle_filled(self.width/2, self.height * 0.33, btn_width, 60, arcade.color.DARK_BLUE_GRAY)
            arcade.draw_rectangle_outline(self.width/2, self.height * 0.33, btn_width, 60, arcade.color.CYAN, 2)
            self.txt_retry.draw()

    def on_update(self, delta_time):
        if self.state != STATE_GAME or self.paused:
            return

        # Movimiento pala teclado
        if not self.control_mouse:
            self.paddle_list.update()
            if self.paddle.left < 0: self.paddle.left = 0
            if self.paddle.right > self.width: self.paddle.right = self.width

        self.ball_list.update()
        self.powerup_list.update()
        self.laser_list.update()

        # Si la bola está pegada, sigue a la pala
        if self.ball_stuck:
            for ball in self.ball_list:
                ball.center_x = self.paddle.center_x
                ball.bottom = self.paddle.top + 1

        if self.laser_timer > 0:
            self.laser_timer -= delta_time
            if self.laser_timer <= 0:
                self.paddle.color = arcade.color.NEON_GREEN
        
        # Colisión Power-ups con Pala
        for p in self.powerup_list:
            if arcade.check_for_collision(p, self.paddle):
                if p.type == "WIDE":
                    self.paddle.width = 160
                elif p.type == "MULTI":
                    for _ in range(2): self.crear_pelota()
                elif p.type == "LASER":
                    self.laser_timer = 10.0 # 10 segundos de laser
                    self.paddle.color = arcade.color.RED_ORANGE
                p.remove_from_sprite_lists()
                if self.sound_enabled: arcade.play_sound(self.snd_hit)
            elif p.top < 0:
                p.remove_from_sprite_lists()

        # Colisión Laser con Ladrillos
        for laser in list(self.laser_list):
            hit_bricks = arcade.check_for_collision_with_list(laser, self.brick_list)
            if hit_bricks:
                for brick in hit_bricks:
                    self.handle_brick_hit(brick)
                laser.remove_from_sprite_lists()
            elif laser.bottom > self.height:
                laser.remove_from_sprite_lists()

        for ball in list(self.ball_list):
            # Rebote paredes
            if ball.left < 0 or ball.right > self.width:
                ball.change_x *= -1
            if ball.top > self.height:
                ball.change_y *= -1
            
            # Rebote pala
            if arcade.check_for_collision(ball, self.paddle):
                diff = (ball.center_x - self.paddle.center_x) / (self.paddle.width / 2)
                ball.change_x = diff * 5
                ball.change_y = abs(ball.change_y)
                ball.bottom = self.paddle.top
                if self.sound_enabled: arcade.play_sound(self.snd_hit)

            # Colisión ladrillos
            hit_list = arcade.check_for_collision_with_list(ball, self.brick_list)
            if hit_list:
                for brick in hit_list:
                    self.handle_brick_hit(brick)
                ball.change_y *= -1
                if self.sound_enabled: arcade.play_sound(self.snd_brick)

            # Perder vida
            if ball.bottom < 0:
                ball.remove_from_sprite_lists()
                # Solo perdemos vida si no quedan más bolas en juego
                if len(self.ball_list) == 0:
                    self.lives -= 1
                    if self.lives <= 0:
                        self.state = STATE_GAMEOVER
                        self.guardar_puntuacion(self.score)
                        if self.sound_enabled: arcade.play_sound(self.snd_gameover)
                    else:
                        self.ball_stuck = True
                        self.crear_pelota()
                        if self.sound_enabled: arcade.play_sound(self.snd_lose)
                else:
                    # Si aún quedan bolas, simplemente eliminamos esta pero no restamos vida
                    if self.sound_enabled: arcade.play_sound(self.snd_lose)

            # Siguiente nivel
            if len(self.brick_list) == 0:
                self.level += 1
                self.paddle.width = 100 # Resetear tamaño pala al subir nivel
                self.paddle.color = arcade.color.NEON_GREEN
                self.laser_timer = 0
                self.ball_stuck = True
                self.crear_ladrillos()
                for b in self.ball_list: b.remove_from_sprite_lists()
                self.crear_pelota()

    def handle_brick_hit(self, brick):
        brick.health -= 1
        if brick.health <= 0:
            self.spawn_powerup(brick.center_x, brick.center_y)
            brick.remove_from_sprite_lists()
            self.score += 10
        else:
            # Cambiar color para indicar daño (de plata a gris oscuro)
            brick.color = arcade.color.DARK_GRAY
            self.score += 5

    def disparar_laser(self):
        if self.laser_timer > 0:
            # Disparo doble desde los extremos de la pala
            for offset in [-self.paddle.width/2 + 10, self.paddle.width/2 - 10]:
                laser = arcade.SpriteSolidColor(4, 15, arcade.color.RED_ORANGE)
                laser.center_x = self.paddle.center_x + offset
                laser.bottom = self.paddle.top
                laser.change_y = 10
                self.laser_list.append(laser)
            if self.sound_enabled: arcade.play_sound(self.snd_laser)

    def lanzar_pelota(self):
        if self.ball_stuck and self.state == STATE_GAME:
            self.ball_stuck = False
            speed_mult = 1.0 + (self.level - 1) * 0.1
            for ball in self.ball_list:
                ball.change_x = random.uniform(-4, 4) * speed_mult
                ball.change_y = 5 * speed_mult

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            arcade.exit()
            
        if self.state == STATE_MENU:
            if key in (arcade.key.ENTER, arcade.key.NUM_ENTER): self.setup_game()
            elif key == arcade.key.S: self.state = STATE_SETTINGS
        elif self.state == STATE_GAME:
            if key == arcade.key.P: self.paused = not self.paused
            if key == arcade.key.SPACE: 
                if self.ball_stuck: self.lanzar_pelota()
                else: self.disparar_laser()
            if key in (arcade.key.ENTER, arcade.key.NUM_ENTER): self.lanzar_pelota()
            
            if not self.control_mouse:
                if key == arcade.key.LEFT or key == arcade.key.A: self.paddle.change_x = -7
                elif key == arcade.key.RIGHT or key == arcade.key.D: self.paddle.change_x = 7
        elif self.state == STATE_SETTINGS:
            if key == arcade.key.KEY_1: self.control_mouse = not self.control_mouse
            elif key == arcade.key.KEY_2: self.sound_enabled = not self.sound_enabled
            elif key == arcade.key.M: self.state = STATE_MENU
        elif self.state == STATE_GAMEOVER:
            if key in (arcade.key.ENTER, arcade.key.NUM_ENTER): self.setup_game()

    def on_key_release(self, key, modifiers):
        if not self.control_mouse and self.state == STATE_GAME:
            if key in (arcade.key.LEFT, arcade.key.RIGHT, arcade.key.A, arcade.key.D):
                self.paddle.change_x = 0

    def on_mouse_motion(self, x, y, dx, dy):
        if self.state == STATE_GAME and not self.paused:
            # En escritorio/ratón, seguimos el puntero directamente
            self.paddle.center_x = x
            if self.paddle.left < 0: self.paddle.left = 0
            if self.paddle.right > self.width: self.paddle.right = self.width

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.state == STATE_GAME and not self.paused:
            # En móvil/arrastre, usamos movimiento relativo para que el dedo no tape la pala
            # y sea más fluido deslizar en cualquier parte de la pantalla
            self.paddle.center_x += dx
            if self.paddle.left < 0: self.paddle.left = 0
            if self.paddle.right > self.width: self.paddle.right = self.width

    def on_mouse_press(self, x, y, button, modifiers):
        if self.state == STATE_MENU:
            # Botones del Menú - Área de toque restringida al botón
            btn_width = min(self.width * 0.8, 300)
            x_min = self.width/2 - btn_width/2
            x_max = self.width/2 + btn_width/2
            
            if x_min < x < x_max:
                if self.height * 0.60 < y < self.height * 0.70: # Empezar (0.65)
                    self.setup_game()
                elif self.height * 0.47 < y < self.height * 0.57: # Ajustes (0.52)
                    self.state = STATE_SETTINGS
        elif self.state == STATE_GAME:
            # Detectar clic en botón de pausa (esquina superior derecha)
            if x > self.width - 60 and y > self.height - 60:
                self.paused = not self.paused
                return

            if self.paused:
                self.paused = False
                return

            # Mover pala al punto de toque (mejor respuesta en móvil)
            self.paddle.center_x = x
            if self.paddle.left < 0: self.paddle.left = 0
            if self.paddle.right > self.width: self.paddle.right = self.width

            if self.ball_stuck:
                self.lanzar_pelota()
            else:
                self.disparar_laser()
        elif self.state == STATE_SETTINGS:
            # Botones de Ajustes - Área de toque restringida al botón
            btn_width = min(self.width * 0.8, 280)
            x_min = self.width/2 - btn_width/2
            x_max = self.width/2 + btn_width/2
            
            if x_min < x < x_max:
                if self.height * 0.60 < y < self.height * 0.70: # Control (0.65)
                    self.control_mouse = not self.control_mouse
                elif self.height * 0.47 < y < self.height * 0.57: # Sonido (0.52)
                    self.sound_enabled = not self.sound_enabled
                elif self.height * 0.25 < y < self.height * 0.35: # Volver (0.30)
                    self.state = STATE_MENU
        elif self.state == STATE_GAMEOVER:
            # Botón Reintentar - Área de toque restringida
            btn_width = min(self.width * 0.8, 300)
            x_min = self.width/2 - btn_width/2
            x_max = self.width/2 + btn_width/2
            if x_min < x < x_max:
                if self.height * 0.28 < y < self.height * 0.38: # Reintentar (0.33)
                    self.setup_game()

    def cargar_ranking(self):
        if os.path.exists("ranking.txt"):
            with open("ranking.txt", "r") as f:
                scores = [int(line.strip()) for line in f if line.strip().isdigit()]
                return sorted(scores, reverse=True)[:5]
        return [0] * 5

    def guardar_puntuacion(self, score):
        scores = self.cargar_ranking()
        scores.append(score)
        scores = sorted(scores, reverse=True)[:5]
        with open("ranking.txt", "w") as f:
            for s in scores: f.write(f"{s}\n")

if __name__ == "__main__":
    try:
        game = ArkanoidUltra()
        arcade.run()
    except KeyboardInterrupt:
        # Maneja el cierre manual o interrupciones del sistema (como mover la ventana en algunos entornos)
        # de forma silenciosa para evitar mostrar el Traceback al usuario.
        pass
    except Exception as e:
        print(f"Error inesperado: {e}")
