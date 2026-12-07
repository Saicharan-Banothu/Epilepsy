import pygame
import sys
import math
import random
import json
import time
import os
import wave
import struct

# Initialize Pygame
pygame.init()
try:
    pygame.mixer.init()
except:
    pass

try:
    import win32com.client
    import threading
    import pythoncom
    
    def _speak_thread(text):
        try:
            pythoncom.CoInitialize()
            tts_engine = win32com.client.Dispatch("SAPI.SpVoice")
            tts_engine.Speak(text)
        except Exception as e:
            print("TTS Error:", e)

    def speak(text):
        threading.Thread(target=_speak_thread, args=(text,), daemon=True).start()
except:
    def speak(text):
        print(f"TTS fallback: {text}")

def generate_tone(filepath, freq_start, duration, volume=0.5, wave_type="sine", freq_end=None):
    if os.path.exists(filepath):
        return
    try:
        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        with wave.open(filepath, 'w') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(sample_rate)
            for i in range(n_samples):
                t = i / sample_rate
                curr_freq = freq_start
                if freq_end is not None:
                    curr_freq = freq_start + (freq_end - freq_start) * (i / n_samples)
                
                if wave_type == "saw":
                    period = sample_rate / curr_freq
                    val = 2.0 * (i % period) / period - 1.0
                elif wave_type == "square":
                    period = sample_rate / curr_freq
                    val = 1.0 if (i % period) < (period / 2) else -1.0
                else:
                    val = math.sin(2.0 * math.pi * curr_freq * t)
                    
                env = 1.0 - (i / n_samples) # simple fade out envelope
                value = int(volume * env * 32767.0 * val)
                data = struct.pack('<h', value)
                f.writeframesraw(data)
    except:
        pass

generate_tone("chime.wav", 880.0, 0.5)
generate_tone("buzzer.wav", 150.0, 0.5, wave_type="saw")
generate_tone("jump.wav", 300.0, 0.3, wave_type="sine", freq_end=600.0)
generate_tone("coin.wav", 1000.0, 0.1, wave_type="sine", freq_end=1500.0)
generate_tone("hit.wav", 100.0, 0.3, wave_type="saw", freq_end=50.0)
generate_tone("wrong.wav", 150.0, 0.5, wave_type="square", freq_end=150.0)
generate_tone("bounce.wav", 400.0, 0.4, wave_type="sine", freq_end=1200.0)

try:
    CHIME_SOUND = pygame.mixer.Sound("chime.wav")
    BUZZER_SOUND = pygame.mixer.Sound("buzzer.wav")
    JUMP_SOUND = pygame.mixer.Sound("jump.wav")
    COIN_SOUND = pygame.mixer.Sound("coin.wav")
    HIT_SOUND = pygame.mixer.Sound("hit.wav")
    WRONG_SOUND = pygame.mixer.Sound("wrong.wav")
    BOUNCE_SOUND = pygame.mixer.Sound("bounce.wav")
except:
    CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = None

# Use default font or sys font
pygame.font.init()
FONT_LARGE = pygame.font.SysFont("Arial", 40, bold=True)
FONT_MED = pygame.font.SysFont("Arial", 28, bold=True)
FONT_SMALL = pygame.font.SysFont("Arial", 22)
FONT_SYMBOL = pygame.font.SysFont("Segoe UI Symbol", 28) # For signs

# Config
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
SKY_BLUE = (135, 206, 235)
NIGHT_SKY = (25, 25, 45)
GRASS_GREEN = (50, 200, 50)
DIRT_BROWN = (100, 60, 30)
GOLD = (255, 215, 0)
RED = (255, 50, 50)
DARK_RED = (180, 0, 0)
BLUE = (50, 150, 255)
PURPLE = (150, 50, 200)
CYAN = (0, 255, 255)
ORANGE = (255, 140, 0)
GRAY = (150, 150, 150)
DARK_GRAY = (80, 80, 80)
WOOD = (160, 100, 50)

# ==========================================================
# Helpers (Graphics & Math)
# ==========================================================

def clamp(val, min_val, max_val):
    return max(min_val, min(val, max_val))

def get_gradient_surface(w, h, top_color, bottom_color):
    surf = pygame.Surface((1, 2))
    surf.set_at((0, 0), top_color)
    surf.set_at((0, 1), bottom_color)
    return pygame.transform.smoothscale(surf, (w, h))

bg_gradients = {}

def draw_parallax_bg(surface, scroll_x, level_index):
    if level_index not in bg_gradients:
        if level_index == 0: # Intense bronze gradient
            bg_gradients[0] = get_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (20, 100, 220), (255, 180, 120))
        elif level_index == 1: # Silver theme
            bg_gradients[1] = get_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (50, 80, 120), (150, 180, 200))
        else: # Gold theme
            bg_gradients[2] = get_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, (10, 10, 30), (80, 20, 40))
            
    surface.blit(bg_gradients[level_index], (0, 0))

    if level_index == 0:
        sun_pos = (200 - scroll_x * 0.05, 300)
        # Intense Glow
        for r in range(120, 60, -15):
            glow = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 230, 100, max(0, 150 - r)), (r, r), r)
            surface.blit(glow, (sun_pos[0]-r, sun_pos[1]-r))
        pygame.draw.circle(surface, (255, 250, 200), sun_pos, 50)
    elif level_index == 1:
        moon_pos = (500 - scroll_x * 0.05, 100)
        pygame.draw.circle(surface, (220, 220, 220), moon_pos, 50)
    else:
        moon_pos = (300 - scroll_x * 0.05, 120)
        pygame.draw.circle(surface, (255, 80, 80), moon_pos, 80)

    # Far mountains
    for i in range(-5, 20):
        x_base = i * 400 - (scroll_x * 0.2)
        h = 200 + (abs(math.sin(i)) * 150)
        poly = [(x_base, SCREEN_HEIGHT), (x_base + 200, SCREEN_HEIGHT - h), (x_base + 400, SCREEN_HEIGHT)]
        col = (90, 110, 160) if level_index == 0 else ((100, 120, 140) if level_index == 1 else (40, 40, 60))
        pygame.draw.polygon(surface, col, poly)
        
    # Near hills / Trees / Props
    for i in range(-5, 50):
        x_base = i * 300 - (scroll_x * 0.4)
        h = 100 + (abs(math.cos(i)) * 120)
        col = (60, 180, 90) if level_index == 0 else ((70, 150, 70) if level_index == 1 else (80, 50, 100))
        poly = [(x_base, SCREEN_HEIGHT), (x_base + 150, SCREEN_HEIGHT - h), (x_base + 300, SCREEN_HEIGHT)]
        pygame.draw.polygon(surface, col, poly)
        if level_index == 0:
            pygame.draw.lines(surface, (100, 220, 100), False, poly, 3)
            # Add stylized tree to background
            if i % 2 == 0:
                tree_x = x_base + 150
                pygame.draw.rect(surface, (80, 50, 30), (tree_x - 10, SCREEN_HEIGHT - h - 50, 20, 50))
                pygame.draw.circle(surface, (30, 120, 50), (tree_x, SCREEN_HEIGHT - h - 60), 40)

def draw_text_outlined(surface, text, font, color, outline_col, x, y, center=True):
    txt_outline = font.render(text, True, outline_col)
    txt_fill = font.render(text, True, color)
    rect = txt_fill.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
        
    for dx in [-2, 0, 2]:
        for dy in [-2, 0, 2]:
            if dx != 0 or dy != 0:
                surface.blit(txt_outline, (rect.x + dx, rect.y + dy))
    surface.blit(txt_fill, rect.topleft)

# ==========================================================
# Particles
# ==========================================================

class ParticleManager:
    def __init__(self):
        self.particles = []
        
    def add(self, x, y, col, speed_x, speed_y, life, size=5):
        self.particles.append([x, y, speed_x, speed_y, life, life, col, size])
        
    def add_burst(self, x, y, col, count=10):
        for _ in range(count):
            sx = random.uniform(-3, 3)
            sy = random.uniform(-4, 1)
            self.add(x, y, col, sx, sy, random.randint(20, 40), random.randint(3, 8))
            
    def update_and_draw(self, surface, camera_x, camera_y):
        for p in self.particles[:]:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.1 # gravity for particles
            p[4] -= 1
            if p[4] <= 0:
                self.particles.remove(p)
            else:
                alpha_factor = p[4] / p[5]
                s = int(p[7] * alpha_factor)
                if s > 0:
                    px = int(p[0] - camera_x)
                    py = int(p[1] - camera_y)
                    pygame.draw.circle(surface, p[6], (px, py), s)

# ==========================================================
# Game Objects
# ==========================================================

class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0
        
    def update(self, target_rect):
        # Keep player roughly centered
        target_x = target_rect.centerx - SCREEN_WIDTH // 2
        target_y = target_rect.centery - SCREEN_HEIGHT // 2 + 50
        
        # Smooth follow
        self.x += (target_x - self.x) * 0.1
        self.y += (target_y - self.y) * 0.1
        
        # Clamp camera to prevent going too high or below ground limit
        self.y = clamp(self.y, -1000, 200)
        self.x = max(0, self.x)

class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 40, 40)
        self.vel_x = 0
        self.vel_y = 0
        self.on_ground = False
        self.facing_right = True
        self.squash = 1.0 # 1.0 = normal, >1.0 = short/wide, <1.0 = tall/thin
        
        self.speed = 6
        self.jump_power = -14
        self.gravity = 0.8
        
        self.color = (50, 220, 120) # Bright slime green
        self.anim_timer = 0
        self.dead = False

    def jump(self, particles):
        if self.on_ground:
            if JUMP_SOUND: JUMP_SOUND.play()
            self.vel_y = self.jump_power
            self.on_ground = False
            self.squash = 0.4 # extreme stretch vertically
            particles.add_burst(self.rect.centerx, self.rect.bottom, WHITE, 8)

    def draw(self, surface, cam_x, cam_y):
        self.anim_timer += 1
        
        # Recover squash smoothly
        self.squash += (1.0 - self.squash) * 0.2
        
        w = int(40 * self.squash)
        h = int(40 / self.squash)
        rx = self.rect.centerx - w//2 - cam_x
        ry = self.rect.bottom - h - cam_y
        
        bop = math.sin(self.anim_timer * 0.4) * 4 if abs(self.vel_x) > 0.5 and self.on_ground else 0
        wobble = math.sin(self.anim_timer * 0.2) * 5 if not self.on_ground else 0
        
        # Flailing arms if in air
        if not self.on_ground:
            arm_swing = math.sin(self.anim_timer * 0.5) * 15
            pygame.draw.line(surface, self.color, (rx, ry + 15), (rx - 20, ry + 5 + arm_swing), 6)
            pygame.draw.line(surface, self.color, (rx + w, ry + 15), (rx + w + 20, ry + 5 - arm_swing), 6)
            
        # Main body (blob)
        pygame.draw.rect(surface, self.color, (rx - wobble/2, ry + bop, w + abs(wobble), h - bop), border_radius=20)
        
        # Huge googly eyes
        eye_y = ry + 8 + bop
        eye_x_off = 8 if self.facing_right else -8
        
        # Look direction based on velocity
        look_dx = 4 if self.vel_x > 1 else (-4 if self.vel_x < -1 else 0)
        look_dy = -4 if self.vel_y < -1 else (4 if self.vel_y > 1 else 0)
        
        for ex in [-10, 10]:
            pygame.draw.circle(surface, WHITE, (rx + w//2 + ex + eye_x_off//2, eye_y), 10)
            pygame.draw.circle(surface, BLACK, (rx + w//2 + ex + eye_x_off//2 + look_dx, eye_y + look_dy), 4)

class Platform:
    def __init__(self, x, y, w, h, plat_type="normal", limit_x=0):
        self.rect = pygame.Rect(x, y, w, h)
        self.type = plat_type  # normal, moving, disappearing, slippery, spike
        self.start_x = x
        self.limit_x = limit_x
        self.move_dir = 1
        self.timer = 0
        self.flicker = False
        self.dead = False

    def update(self):
        if self.type == "moving" and self.limit_x > 0:
            self.rect.x += 2 * self.move_dir
            if abs(self.rect.x - self.start_x) > self.limit_x:
                self.move_dir *= -1
                
        elif self.type == "disappearing":
            # Player steps on it, timer starts (handled in collision)
            if self.timer > 0:
                self.timer -= 1
                if self.timer < 60:
                    self.flicker = (self.timer % 10 < 5)
                if self.timer <= 0:
                    self.dead = True

    def trigger_disappear(self):
        if self.type == "disappearing" and self.timer == 0:
            self.timer = 120 # 2 seconds
            
    def draw(self, surface, cam_x, cam_y):
        if self.dead or self.flicker: return
        rx = self.rect.x - cam_x
        ry = self.rect.y - cam_y
        
        if self.type == "spike":
            for i in range(0, self.rect.width, 20):
                pygame.draw.polygon(surface, RED, [(rx+i, ry+self.rect.height), (rx+i+10, ry), (rx+i+20, ry+self.rect.height)])
                pygame.draw.polygon(surface, DARK_RED, [(rx+i, ry+self.rect.height), (rx+i+10, ry), (rx+i+20, ry+self.rect.height)], 2)
        elif self.type == "slippery":
            pygame.draw.rect(surface, PURPLE, (rx, ry, self.rect.width, self.rect.height), border_radius=4)
            pygame.draw.rect(surface, (200, 150, 255), (rx, ry, self.rect.width, 5)) # ice highlight
            txt = FONT_SYMBOL.render("❄", True, WHITE)
            surface.blit(txt, txt.get_rect(center=(rx + self.rect.width//2, ry + self.rect.height//2)))
        elif self.type == "disappearing":
            pygame.draw.rect(surface, CYAN, (rx, ry, self.rect.width, self.rect.height), border_radius=4)
            pygame.draw.rect(surface, WHITE, (rx, ry, self.rect.width, self.rect.height), 2)
            txt = FONT_SYMBOL.render("⚡", True, BLACK)
            surface.blit(txt, txt.get_rect(center=(rx + self.rect.width//2, ry + self.rect.height//2)))
        elif self.type == "bounce_pad":
            pygame.draw.rect(surface, (255, 100, 200), (rx, ry, self.rect.width, self.rect.height), border_radius=6)
            pygame.draw.rect(surface, WHITE, (rx, ry, self.rect.width, 10)) # visually looks like a spring top
        elif self.type == "moving":
            pygame.draw.rect(surface, ORANGE, (rx, ry, self.rect.width, self.rect.height), border_radius=4)
            pygame.draw.rect(surface, DARK_GRAY, (rx, ry, self.rect.width, self.rect.height), 3)
        else: # normal
            pygame.draw.rect(surface, DIRT_BROWN, (rx, ry, self.rect.width, self.rect.height))
            pygame.draw.rect(surface, GRASS_GREEN, (rx, ry, self.rect.width, 15))

class Coin:
    def __init__(self, x, y, c_type="gold"):
        self.rect = pygame.Rect(x, y, 20, 20)
        self.type = c_type # gold, fake, distractor
        self.base_y = y
        self.timer = random.uniform(0, 100)
        self.collected = False
        
    def update(self, player):
        if self.collected: return
        dx = self.rect.centerx - player.rect.centerx
        dy = self.rect.centery - player.rect.centery
        dist = math.hypot(dx, dy)
        if dist < 120 and self.type == "gold":
            speed = 8
            if dist != 0:
                self.rect.x -= speed * (dx / dist)
                self.rect.y -= speed * (dy / dist)
                
    def draw(self, surface, cam_x, cam_y):
        if self.collected: return
        self.timer += 0.1
        ry = self.base_y + math.sin(self.timer) * 10 - cam_y
        rx = self.rect.x - cam_x
        
        scale_x = abs(math.cos(self.timer * 0.5))
        w = int(24 * scale_x)
        if w < 2: w = 2
        
        color = GOLD if self.type == "gold" else (RED if self.type == "fake" else GRAY)
        pygame.draw.ellipse(surface, color, (rx + 12 - w//2, ry, w, 24))
        if w > 4:
            pygame.draw.ellipse(surface, WHITE, (rx + 12 - w//4, ry + 4, w//2, 16), 2)
        if self.type == "fake":
            txt = FONT_SYMBOL.render("🔴", True, DARK_RED)
            surface.blit(txt, txt.get_rect(center=(rx + 12, ry - 15)))

class Sign:
    def __init__(self, x, y, icon, desc, color):
        self.rect = pygame.Rect(x, y, 60, 60)
        self.icon = icon
        self.desc = desc
        self.color = color

    def draw(self, surface, cam_x, cam_y):
        rx = self.rect.x - cam_x
        ry = self.rect.y - cam_y
        
        # Stick
        pygame.draw.rect(surface, WOOD, (rx + 25, ry + 40, 10, 40))
        # Board
        pygame.draw.rect(surface, WOOD, (rx - 10, ry, 80, 50), border_radius=5)
        pygame.draw.rect(surface, self.color, (rx - 10, ry, 80, 50), 3, border_radius=5)
        
        # Symbol
        txt = FONT_SYMBOL.render(self.icon, True, self.color)
        surface.blit(txt, txt.get_rect(center=(rx + 30, ry + 25)))

class Gate:
    def __init__(self, x, y, req_coins, g_id):
        self.rect = pygame.Rect(x, y, 40, 100)
        self.req_coins = req_coins
        self.id = g_id
        self.timer = 0
        self.unlocked = False

    def draw(self, surface, cam_x, cam_y):
        if self.unlocked: return
        self.timer += 1
        rx = self.rect.x - cam_x
        ry = self.rect.y - cam_y
        
        alpha = 150 + int(math.sin(self.timer * 0.1) * 50)
        pulse = pygame.Surface((40, 100), pygame.SRCALPHA)
        pygame.draw.rect(pulse, (50, 255, 50, alpha), (0, 0, 40, 100), border_radius=8)
        surface.blit(pulse, (rx, ry))
        
        pygame.draw.rect(surface, WHITE, (rx, ry, 40, 100), 2, border_radius=8)
        
        draw_text_outlined(surface, f"{self.req_coins}", FONT_SMALL, WHITE, BLACK, rx + 20, ry + 50)


# ==========================================================
# Core Game Logic
# ==========================================================

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Cognitive Adventure: Journey for the Golden Coins")
        self.clock = pygame.time.Clock()
        self.particles = ParticleManager()
        self.camera = Camera()
        
        import copy
        self.copy_module = copy
        
        self.master_pools = {
            1: [ # Bronze
                {"q": "The sky is blue — True or False?", "opts": ["True", "False"], "correct": 0},
                {"q": "Fish can live on land — True or False?", "opts": ["True", "False"], "correct": 1},
                {"q": "2 + 2 = 5 — True or False?", "opts": ["True", "False"], "correct": 1},
                {"q": "You saw a RED sign earlier — what did it warn about?", "opts": ["Spikes", "Safe Zone", "Free Coins"], "correct": 0},
                {"q": "What color was the Safe Zone sign?", "opts": ["Red", "Blue", "Green"], "correct": 1},
                {"q": "Is fire hot or cold?", "opts": ["Hot", "Cold"], "correct": 0},
                {"q": "How many fingers on one normal hand?", "opts": ["Four", "Five", "Six"], "correct": 1}
            ],
            2: [ # Silver
                {"q": "Which sound warned you a platform would move?", "opts": ["Chime", "Buzzer", "No Sound"], "correct": 1},
                {"q": "A chime sound means the platform is...", "opts": ["Moving", "Stationary", "Fake"], "correct": 1},
                {"q": "Buzzer sound means the platform is...", "opts": ["Stationary", "Moving fast", "Falling"], "correct": 1},
                {"q": "What color were the moving platforms?", "opts": ["Orange", "Brown", "Purple"], "correct": 0},
                {"q": "Did the stationary platforms make a buzzer sound?", "opts": ["Yes", "No"], "correct": 1},
                {"q": "If you hear a buzzer, should you be careful?", "opts": ["Yes", "No"], "correct": 0},
                {"q": "What happens if you fall on a spike?", "opts": ["Lose coins", "Get teleported", "Speed boost"], "correct": 1},
                {"q": "If you hear a chime, is the platform safe to stand still on?", "opts": ["Yes", "No"], "correct": 0},
                {"q": "Does a moving platform stay in one place?", "opts": ["Yes", "No"], "correct": 1},
                {"q": "Were the normal platforms orange or brown?", "opts": ["Orange", "Brown"], "correct": 1},
                {"q": "What sound does jumping make?", "opts": ["Boing", "Buzz", "Chime"], "correct": 0}
            ],
            3: [ # Gold
                {"q": "What does the ⚡ lightning bolt symbol mean?", "opts": ["Slippery", "Vanish", "Fake Coin"], "correct": 1},
                {"q": "Which symbol warned you of slippery surfaces?", "opts": ["❄ Ice Crystal", "⚡ Lightning", "🔴 Skull"], "correct": 0},
                {"q": "What color is the slippery platform?", "opts": ["Purple", "Cyan", "Orange"], "correct": 0},
                {"q": "Fake coins have a 🔴 skull on them.", "opts": ["True", "False"], "correct": 0},
                {"q": "What happens when you touch a fake coin?", "opts": ["Earn 5", "Lose 5", "Nothing"], "correct": 1},
                {"q": "Does the ⚡ symbol mean danger?", "opts": ["Yes", "No"], "correct": 0},
                {"q": "What does ❄ mean?", "opts": ["Cold/Slippery", "Safe", "Jump"], "correct": 0},
                {"q": "Cyan platforms disappear. True or False?", "opts": ["True", "False"], "correct": 0},
                {"q": "Purple platforms are perfectly safe to run on.", "opts": ["True", "False"], "correct": 1},
                {"q": "If a platform has ⚡, what should you do?", "opts": ["Stay on it", "Jump off quickly"], "correct": 1},
                {"q": "Fake coins look exactly like real coins.", "opts": ["True", "False"], "correct": 1},
                {"q": "Which icon is NOT on a standard safe platform?", "opts": ["⚡", "❄", "No icon"], "correct": 2},
                {"q": "Should you avoid the 🔴 symbol?", "opts": ["Yes", "No"], "correct": 0},
                {"q": "Spikes hurt you. True or False?", "opts": ["True", "False"], "correct": 0},
                {"q": "What does the Red sign mean?", "opts": ["Danger", "Safe", "Start"], "correct": 0},
                {"q": "Are you paying close attention?", "opts": ["Yes", "No"], "correct": 0}
            ]
        }
        
        # Game State
        self.state = "game_manual"
        self.session_data = []

        self.current_level = 0 # 0=Bronze, 1=Silver, 2=Gold
        self.reset_game_state()
        self.build_level(self.current_level)

    def reset_game_state(self):
        self.checkpoint = (100, 300)
        self.player = Player(*self.checkpoint)
        self.platforms = []
        self.coins = []
        self.signs = []
        self.gates = []
        
        self.coins_collected = 0
        self.coins_required = 0
        
        self.time_left = 0
        self.timer_active = False
        
        self.state = "playing" # playing, question, level_transition, game_over
        self.question_ui = None
        
        # Level logging vars
        self.log_retries = 0
        self.log_questions_asked = 0
        self.log_questions_correct = 0
        self.log_fake_hits = 0
        self.log_reaction_times = []
        
    def player_death(self):
        if HIT_SOUND: HIT_SOUND.play()
        self.particles.add_burst(self.player.rect.centerx, self.player.rect.centery, RED, 20)
        self.log_retries += 1
        self.player.rect.topleft = self.checkpoint
        self.player.vel_x = 0
        self.player.vel_y = 0
        self.player.squash = 1.0

    def log_level(self, completed=True):
        avg_rt = sum(self.log_reaction_times)/len(self.log_reaction_times) if self.log_reaction_times else 0
        assoc_acc = round((self.log_questions_correct / max(1, self.log_questions_asked)) * 100, 2)
        data = {
            "level": ["Bronze", "Silver", "Gold"][self.current_level],
            "status": "Success" if completed else "Failed/Timeout",
            "coins_collected": self.coins_collected,
            "questions_asked": self.log_questions_asked,
            "questions_correct": self.log_questions_correct,
            "association_accuracy_pct": assoc_acc,
            "retries": self.log_retries,
            "fake_coins_hit": self.log_fake_hits,
            "avg_reaction_ms": round(avg_rt, 2)
        }
        self.session_data.append(data)
        print(f"\n--- LOG: Level {self.current_level+1} {'Completed' if completed else 'Failed'} ---")
        print(json.dumps(data, indent=2))
        print("---------------------------------------\n")

    def build_level(self, idx):
        self.reset_game_state()
        self.current_level = idx
        self.active_pools = self.copy_module.deepcopy(self.master_pools)
        
        # Ground base
        self.platforms.append(Platform(0, 500, 500, 200))
        
        if idx == 0: # TEST LEVEL / TUTORIAL
            self.coins_required = 5
            self.platforms.append(Platform(600, 450, 400, 200))
            self.platforms.append(Platform(1200, 450, 400, 200)) # Small gap to practice
            
            self.signs.append(Sign(200, 390, "INFO", "Use arrows", GRAY))
            self.signs.append(Sign(700, 390, "JUMP", "Press Space", GRAY))
            
            for i in range(5):
                self.coins.append(Coin(300 + i*60, 400, "gold"))
            self.gates.append(Gate(1400, 350, 5, "tutorial_1"))
            
        elif idx == 1:  # BRONZE STAGE
            self.coins_required = 25
            
            self.signs.append(Sign(200, 390, "BLUE", "Safe Zone", BLUE))
            self.signs.append(Sign(2000, 390, "RED", "Danger Ahead", RED))
            
            # Massive procedural uphill / downhill geometry 
            current_y = 450
            current_x = 0
            req_coins = 5
            gate_x_targets = [3, 7, 12, 17, 23] # Gate indices in map parts
            
            for i in range(25): # 25 distinct platform segments
                # Slope up or down 50 pixels
                current_y = clamp(current_y + random.choice([-50, 0, 50]), 200, 600)
                pw = random.randint(300, 500)
                gap = random.randint(70, 120) # Tighter jumps
                
                self.platforms.append(Platform(current_x, current_y, pw, 800))
                
                # Checkpoints placement
                if i in gate_x_targets:
                    self.gates.append(Gate(current_x + pw - 250, current_y - 120, req_coins, f"bronze_{req_coins}"))
                    req_coins += 5
                    
                # Add Physical Bounce Pads dynamically
                if i % 4 == 0 and i > 0:
                    self.platforms.append(Platform(current_x + pw - 80, current_y - 20, 80, 20, "bounce_pad"))
                    
                # Add hazard gaps underneath
                if i % 3 == 0 and i > 0:
                    self.platforms.append(Platform(current_x + pw, current_y + 150, gap, 20, "spike"))
                    
                # Flow state magnetic coin placement
                for cx in range(current_x + 50, current_x + pw - 50, 80):
                    self.coins.append(Coin(cx, current_y - 60, "gold"))
                    
                current_x += pw + gap
            
        elif idx == 2: # SILVER STAGE
            self.coins_required = 50
            self.player.speed = 6
            
            self.signs.append(Sign(200, 440, "INFO", "Listen to Sounds", ORANGE))
            
            current_y = 450
            current_x = 0
            req_coins = 5
            gate_x_targets = [4, 9, 14, 19, 24, 29, 34, 39, 44, 49] # 10 Gates
            
            for i in range(50):
                current_y = clamp(current_y + random.choice([-50, 0, 50]), 200, 600)
                pw = random.randint(300, 500)
                gap = random.randint(100, 150)
                
                # Introduce moving platforms to gaps
                if i % 3 == 0 and i > 0:
                    self.platforms.append(Platform(current_x + gap//4, current_y, 150, 20, "moving", 150))
                else:
                    self.platforms.append(Platform(current_x, current_y, pw, 800))
                    
                if i in gate_x_targets:
                    self.gates.append(Gate(current_x + pw - 250, current_y - 120, req_coins, f"silver_{req_coins}"))
                    req_coins += 5
                    
                # Add hazards
                if i % 4 == 0 and i > 0:
                    self.platforms.append(Platform(current_x + gap//2, current_y + 150, gap, 20, "spike"))
                    
                # Flow state coins
                for cx in range(current_x + 50, current_x + pw - 50, 80):
                    self.coins.append(Coin(cx, current_y - 60, "gold"))
                    
                current_x += pw + gap
            
        elif idx == 3: # GOLD STAGE
            self.coins_required = 75
            self.timer_active = True
            self.time_left = 300 # 300 seconds (5 mins) endurance run
            self.player.speed = 6
            
            self.signs.append(Sign(200, 440, "⚡", "Vanish", CYAN))
            self.signs.append(Sign(400, 440, "❄", "Slippery", PURPLE))
            self.signs.append(Sign(800, 290, "🔴", "Fake -5", RED))
            
            current_y = 450
            current_x = 0
            req_coins = 5
            gate_x_targets = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75] # 15 Gates
            
            for i in range(80):
                current_y = clamp(current_y + random.choice([-50, 0, 50]), 200, 600)
                pw = random.randint(300, 500)
                gap = random.randint(100, 150)
                
                # Special Platforms directly testing symbols
                if i % 4 == 0 and i > 0:
                    self.platforms.append(Platform(current_x, current_y, pw, 20, "slippery"))
                elif i % 5 == 0 and i > 0:
                    self.platforms.append(Platform(current_x, current_y, pw, 20, "disappearing"))
                elif i % 3 == 0 and i > 0:
                    self.platforms.append(Platform(current_x + pw - 60, current_y - 20, 60, 20, "bounce_pad"))
                else:
                    self.platforms.append(Platform(current_x, current_y, pw, 800))
                    
                if i in gate_x_targets:
                    self.gates.append(Gate(current_x + pw - 250, current_y - 120, req_coins, f"gold_{req_coins}"))
                    req_coins += 5
                    
                for cx in range(current_x + 50, current_x + pw - 50, 80):
                    # Distractor 🔴 skulls mixed in
                    c_type = "fake" if random.random() > 0.8 else "gold"
                    self.coins.append(Coin(cx, current_y - 60, c_type))
                    
                current_x += pw + gap

    def check_collisions(self):
        # Physics & Platforms
        self.player.vel_y += self.player.gravity
        self.player.vel_y = min(self.player.vel_y, 15)
        
        # Horizontal
        self.player.rect.x += self.player.vel_x
        on_slippery = False
        
        for p in self.platforms:
            if not p.dead and self.player.rect.colliderect(p.rect):
                if p.type == "spike":
                    self.player_death()
                    return # exit collision checks early to prevent out of bounds snaps
                
                if self.player.vel_x > 0:
                    self.player.rect.right = p.rect.left
                elif self.player.vel_x < 0:
                    self.player.rect.left = p.rect.right
                    
        # Vertical
        self.player.rect.y += self.player.vel_y
        self.player.on_ground = False
        for p in self.platforms:
            if not p.dead and self.player.rect.colliderect(p.rect):
                if p.type == "spike":
                    self.player_death()
                    return
                
                if self.player.vel_y > 0:
                    self.player.rect.bottom = p.rect.top
                    self.player.vel_y = 0
                    if p.type == "bounce_pad":
                        if BOUNCE_SOUND: BOUNCE_SOUND.play()
                        self.player.vel_y = self.player.jump_power * 1.6
                        self.particles.add_burst(self.player.rect.centerx, p.rect.top, (255, 100, 200), 15)
                    else:
                        self.player.on_ground = True
                        self.player.squash = 1.3 # squash on land
                        if p.type == "moving":
                            self.player.rect.x += 2 * p.move_dir # Ride the platform
                    if p.type == "slippery": on_slippery = True
                    if p.type == "disappearing": p.trigger_disappear()
                elif self.player.vel_y < 0:
                    self.player.rect.top = p.rect.bottom
                    self.player.vel_y = 0
                    
        # Friction
        if on_slippery:
            self.player.vel_x *= 0.98 # Ice low friction
        else:
            self.player.vel_x *= 0.85 # Ground normal friction
            
        if abs(self.player.vel_x) < 0.1: self.player.vel_x = 0

        # Coins update (magnetism) & collect
        for c in self.coins:
            c.update(self.player)
            if not c.collected and self.player.rect.colliderect(c.rect):
                c.collected = True
                if c.type == "gold":
                    if COIN_SOUND: COIN_SOUND.play()
                    self.coins_collected += 1
                    self.particles.add_burst(c.rect.centerx, c.rect.centery, GOLD, 8)
                elif c.type == "fake":
                    if WRONG_SOUND: WRONG_SOUND.play()
                    self.coins_collected = max(0, self.coins_collected - 5)
                    self.log_fake_hits += 1
                    self.particles.add_burst(c.rect.centerx, c.rect.centery, RED, 10)
                else:
                    self.particles.add_burst(c.rect.centerx, c.rect.centery, GRAY, 5)

        # Gates
        for g in self.gates:
            if not g.unlocked and self.player.rect.colliderect(g.rect):
                if self.coins_collected >= g.req_coins:
                    self.trigger_question(g)
                else:
                    # Bounce back
                    self.player.rect.right = g.rect.left
                    self.player.vel_x = 0

    def trigger_question(self, gate):
        self.state = "question"
        self.active_gate = gate
        self.log_questions_asked += 1
        
        # Build question from rotating pools to prevent repeats
        if self.current_level == 0:
            q = "Do you grasp how to jump using the Spacebar?"
            ans = ["Yes", "No"]
            corr = 0
        else:
            pool = self.active_pools.get(self.current_level, [])
            if len(pool) > 0:
                sel_idx = random.randint(0, len(pool)-1)
                sel = pool.pop(sel_idx)
                q, ans, corr = sel["q"], sel["opts"], sel["correct"]
            else:
                q, ans, corr = "Bonus Memory: Are you focused on the screen?", ["Yes", "No"], 0
            
        self.question_ui = {
            "q": q,
            "opts": ans,
            "correct": corr,
            "start_time": time.time(),
            "shake": 0,
            "delay": 0,
            "tts_played": False
        }

    def process_mouse_click(self, pos):
        if self.state == "question" and self.question_ui["delay"] <= 0:
            # Check options
            btn_w = 400
            btn_h = 60
            start_y = 250
            for i in range(len(self.question_ui["opts"])):
                r = pygame.Rect(SCREEN_WIDTH//2 - btn_w//2, start_y + i*(btn_h+20), btn_w, btn_h)
                if r.collidepoint(pos):
                    # Answer logic
                    rt = (time.time() - self.question_ui["start_time"]) * 1000
                    self.log_reaction_times.append(rt)
                    
                    if i == self.question_ui["correct"]:
                        self.log_questions_correct += 1
                        self.active_gate.unlocked = True
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GRASS_GREEN, 30)
                        self.state = "playing"
                        # Set new checkpoint based on this gate!
                        self.checkpoint = (self.active_gate.rect.x + 50, self.player.rect.y - 100)
                        
                        # Check if all gates passed
                        # Assuming last gate means level complete
                        if self.active_gate == self.gates[-1]:
                            self.log_level(completed=True)
                            self.state = "level_complete"
                            self.transition_timer = 180
                    else:
                        if WRONG_SOUND: WRONG_SOUND.play()
                        self.log_retries += 1
                        self.question_ui["shake"] = 20
                        self.question_ui["delay"] = 90 # 1.5 seconds delay

    def update(self):
        if self.state == "playing":
            # Input
            keys = pygame.key.get_pressed()
            accel = 0.8 if self.current_level == 0 else 1.5 # slower for Bronze
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.player.vel_x -= accel
                self.player.facing_right = False
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.player.vel_x += accel
                self.player.facing_right = True
                
            # Dash particle trail
            if self.player.on_ground and abs(self.player.vel_x) > 3:
                if random.random() > 0.6:
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, WHITE, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=4)
                
            # Audio trigger check for Silver (Level 1)
            if self.current_level == 1:
                for p in self.platforms:
                    if p.type in ("moving", "normal"):
                        if not getattr(p, "audio_played", False):
                            dist = p.rect.left - self.player.rect.right
                            if 0 < dist < 300:
                                p.audio_played = True
                                if p.type == "moving" and BUZZER_SOUND:
                                    BUZZER_SOUND.play()
                                elif p.type == "normal" and CHIME_SOUND:
                                    CHIME_SOUND.play()
                
            self.check_collisions()
            for p in self.platforms: p.update()
            
            # Timer
            if self.timer_active:
                self.time_left -= 1/60
                if self.time_left <= 0:
                    self.time_left = 90
                    self.player_death() # treat timeout as slip/lapse
                    
            # Death Check
            if self.player.dead or self.player.rect.y > 1000:
                self.player_death()
                
            self.camera.update(self.player.rect)
            
        elif self.state == "question":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_r] and not self.question_ui.get("tts_played"):
                self.question_ui["tts_played"] = True
                try:
                    text_to_speak = self.question_ui["q"] + " The options are: " + ". ".join(self.question_ui["opts"])
                    speak(text_to_speak)
                except:
                    pass

            if self.question_ui["shake"] > 0:
                self.question_ui["shake"] -= 1
            if self.question_ui["delay"] > 0:
                self.question_ui["delay"] -= 1
                if self.question_ui["delay"] == 0:
                    self.question_ui["start_time"] = time.time() # Reset reaction time for retry
                    self.player_death() # Teleport them backward as penalty
                    self.state = "playing" # Exit menu back to gameplay
                    
        elif self.state == "level_complete":
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                if self.current_level < 3:
                    self.build_level(self.current_level + 1)
                else:
                    self.build_level(0) # loop or game win

    def draw(self):
        # 1. Background
        draw_parallax_bg(self.screen, self.camera.x, self.current_level)
        
        cam_x, cam_y = int(self.camera.x), int(self.camera.y)
        
        # 2. Objects
        for s in self.signs: s.draw(self.screen, cam_x, cam_y)
        for g in self.gates: g.draw(self.screen, cam_x, cam_y)
        for p in self.platforms: p.draw(self.screen, cam_x, cam_y)
        for c in self.coins: c.draw(self.screen, cam_x, cam_y)
        
        # 3. Player & Particles
        if self.state != "level_complete":
            self.player.draw(self.screen, cam_x, cam_y)
        self.particles.update_and_draw(self.screen, cam_x, cam_y)
        
        # 4. HUD Analytics Bar
        draw_text_outlined(self.screen, f"Gold Coins: {self.coins_collected}", FONT_MED, GOLD, BLACK, 20, 20, False)
        
        # New Central Neuro Analytics
        sr = 0
        if self.log_questions_asked > 0:
            sr = round((self.log_questions_correct / self.log_questions_asked) * 100)
        metrics_text = f"Questions: {self.log_questions_asked}   |   Trials: {self.log_retries}   |   Success Rate: {sr}%"
        draw_text_outlined(self.screen, metrics_text, FONT_SMALL, (200, 255, 200), BLACK, SCREEN_WIDTH//2, 25, center=True)
        
        stage_names = ["TEST LEVEL", "BRONZE STAGE", "SILVER STAGE", "GOLD STAGE"]
        draw_text_outlined(self.screen, stage_names[self.current_level], FONT_MED, WHITE, BLACK, SCREEN_WIDTH - 150, 20, False)
        
        if self.timer_active:
            col = RED if self.time_left < 10 else WHITE
            draw_text_outlined(self.screen, f"Time: {int(self.time_left)}s", FONT_LARGE, col, BLACK, SCREEN_WIDTH//2, 60, True)

        # 5. Menus & Overlays
        if self.state == "intro_story":
            self.screen.fill(NIGHT_SKY)
            for i in range(100): # rudimentary static stars
                pygame.draw.circle(self.screen, WHITE, (int(math.sin(i*13)*SCREEN_WIDTH)%SCREEN_WIDTH, int(math.cos(i*7)*SCREEN_HEIGHT)%SCREEN_HEIGHT), 1)
                
            story_text = [
                "You are NEURO, an explorer of the Cognitive Realm.",
                "",
                "Your mission is to map the forgotten memories.",
                "But beware: the Glitches seek to scatter your focus.",
                "",
                "To restore the realm, you must gather Golden Coins",
                "and pass through the Memory Gates.",
                "Observe the signs. Listen to the sounds.",
                "A sharp mind will prevail.",
                "",
                "[ PRESS SPACE TO READ THE MANUAL ]"
            ]
            
            for idx, line in enumerate(story_text):
                c = CYAN if idx == 0 else (GOLD if idx == len(story_text)-1 else WHITE)
                draw_text_outlined(self.screen, line, FONT_MED, c, BLACK, SCREEN_WIDTH//2, 100 + idx * 40, True)

        elif self.state == "game_manual":
            self.screen.fill(NIGHT_SKY)
            draw_text_outlined(self.screen, "NEURO GAME MANUAL", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 80, True)
            
            lines = [
                "CONTROLS:",
                "-> Left/Right Arrows or A/D to Move.",
                "-> Spacebar or W to Jump.",
                "-> Press 'R' during a Gate Question to Read it aloud.",
                "",
                "RULES:",
                "1. Gather GOLD COINS to unlock memory gates.",
                "2. Beware the spikes and fake RED coins.",
                "3. Pay close attention to colors, signs, and sounds.",
                "4. Failing a question teleports you backwards.",
                "",
                "First, complete the short TEST LEVEL (Level 0) to prove you are ready.",
                "",
                "[ PRESS SPACE TO ENTER THE TEST LEVEL ]"
            ]
            for idx, ln in enumerate(lines):
                c = (200, 200, 255) if idx < 4 else (WHITE if idx < 11 else CYAN)
                draw_text_outlined(self.screen, ln, FONT_SMALL, c, BLACK, SCREEN_WIDTH//2, 140 + idx*30, True)

        elif self.state == "question":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            
            shake_x = math.sin(self.question_ui["shake"]) * 5
            
            panel = pygame.Rect(SCREEN_WIDTH//2 - 250 + shake_x, 100, 500, 450)
            c_bg = RED if self.question_ui["delay"] > 0 else WHITE
            pygame.draw.rect(self.screen, c_bg, panel, border_radius=15)
            pygame.draw.rect(self.screen, BLACK, panel, 4, border_radius=15)
            
            col_txt = WHITE if self.question_ui["delay"] > 0 else BLACK
            draw_text_outlined(self.screen, "Memory Gate Opened!", FONT_MED, col_txt, GRAY, SCREEN_WIDTH//2 + shake_x, 140, True)
            draw_text_outlined(self.screen, self.question_ui["q"], FONT_MED, col_txt, GRAY, SCREEN_WIDTH//2 + shake_x, 190, True)
            draw_text_outlined(self.screen, "[ Press 'R' to Read Aloud ]", FONT_SMALL, CYAN, BLACK, SCREEN_WIDTH//2 + shake_x, 225, True)
            
            btn_w = 400
            btn_h = 60
            start_y = 260
            for i, opt in enumerate(self.question_ui["opts"]):
                r = pygame.Rect(SCREEN_WIDTH//2 - btn_w//2 + shake_x, start_y + i*(btn_h+20), btn_w, btn_h)
                
                hover = r.collidepoint(pygame.mouse.get_pos()) and self.question_ui["delay"] == 0
                btn_col = (200, 230, 255) if hover else GRAY
                
                pygame.draw.rect(self.screen, btn_col, r, border_radius=10)
                pygame.draw.rect(self.screen, BLACK, r, 2, border_radius=10)
                draw_text_outlined(self.screen, opt, FONT_MED, BLACK, GRAY, r.centerx, r.centery, True)
                
            if self.question_ui["delay"] > 0:
                draw_text_outlined(self.screen, "Wrong! Processing memory...", FONT_SMALL, WHITE, BLACK, SCREEN_WIDTH//2 + shake_x, 480, True)

        elif self.state == "level_complete":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            draw_text_outlined(self.screen, "LEVEL COMPLETE!", FONT_LARGE, GRASS_GREEN, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20)
            draw_text_outlined(self.screen, "Loading next sector...", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30)

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            # Events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self.state == "intro_story" and event.key == pygame.K_SPACE:
                        self.state = "game_manual"
                    elif self.state == "game_manual" and event.key == pygame.K_SPACE:
                        self.state = "playing"
                    elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and self.state == "playing":
                        self.player.jump(self.particles)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.process_mouse_click(event.pos)
                    
            self.update()
            self.draw()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()