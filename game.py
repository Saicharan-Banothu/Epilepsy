import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pygame")
import pygame
import sys
import math
import random
import json
import time
import os
import wave
import struct
import csv
import datetime
import uuid

pygame.init()
try: pygame.mixer.init()
except: pass

pygame.mouse.set_visible(False) # Custom cursor active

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
    def speak(text): print(f"TTS fallback: {text}")

def generate_tone(filepath, freq_start, duration, volume=0.5, wave_type="sine", freq_end=None):
    if os.path.exists(filepath): return
    try:
        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        with wave.open(filepath, 'w') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(sample_rate)
            for i in range(n_samples):
                t = i / sample_rate
                curr_freq = freq_start if freq_end is None else freq_start + (freq_end - freq_start) * (i / n_samples)
                if wave_type == "saw":
                    period = sample_rate / curr_freq
                    val = 2.0 * (i % period) / period - 1.0
                elif wave_type == "square":
                    period = sample_rate / curr_freq
                    val = 1.0 if (i % period) < (period / 2) else -1.0
                else:
                    val = math.sin(2.0 * math.pi * curr_freq * t)
                    
                env = 1.0 - (i / n_samples)
                value = int(volume * env * 32767.0 * val)
                data = struct.pack('<h', value)
                f.writeframesraw(data)
    except: pass

generate_tone("chime.wav", 880.0, 0.5)
generate_tone("buzzer.wav", 150.0, 0.5, wave_type="saw")
generate_tone("jump.wav", 300.0, 0.3, wave_type="sine", freq_end=600.0)
generate_tone("coin.wav", 1000.0, 0.1, wave_type="sine", freq_end=1500.0)
generate_tone("hit.wav", 100.0, 0.3, wave_type="saw", freq_end=50.0)
generate_tone("wrong.wav", 150.0, 0.5, wave_type="square", freq_end=150.0)
generate_tone("bounce.wav", 400.0, 0.4, wave_type="sine", freq_end=1200.0)
generate_tone("star.wav", 1200.0, 0.6, wave_type="sine", freq_end=2000.0)

try:
    CHIME_SOUND = pygame.mixer.Sound("chime.wav")
    BUZZER_SOUND = pygame.mixer.Sound("buzzer.wav")
    JUMP_SOUND = pygame.mixer.Sound("jump.wav")
    COIN_SOUND = pygame.mixer.Sound("coin.wav")
    HIT_SOUND = pygame.mixer.Sound("hit.wav")
    WRONG_SOUND = pygame.mixer.Sound("wrong.wav")
    BOUNCE_SOUND = pygame.mixer.Sound("bounce.wav")
    STAR_SOUND = pygame.mixer.Sound("star.wav")
except:
    CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = STAR_SOUND = None

pygame.font.init()
FONT_LARGE = pygame.font.SysFont("Arial", 40, bold=True)
FONT_MED = pygame.font.SysFont("Arial", 28, bold=True)
FONT_SMALL = pygame.font.SysFont("Arial", 22)
FONT_SYMBOL = pygame.font.SysFont("Segoe UI Symbol", 28)

SCREEN_WIDTH, SCREEN_HEIGHT = 1000, 660
FPS = 60

# Colors
WHITE = (255, 255, 255); BLACK = (0, 0, 0); SKY_BLUE = (135, 206, 235)
NIGHT_SKY = (25, 25, 45); GRASS_GREEN = (50, 200, 50); DIRT_BROWN = (100, 60, 30)
GOLD = (255, 215, 0); RED = (255, 50, 50); DARK_RED = (180, 0, 0)
BLUE = (50, 150, 255); PURPLE = (150, 50, 200); CYAN = (0, 255, 255)
ORANGE = (255, 140, 0); GRAY = (150, 150, 150); DARK_GRAY = (80, 80, 80)
WOOD = (160, 100, 50); STAR_COLOR = (255, 200, 50); EMERALD = (46, 204, 113)

SHOP_ITEMS = {
    "colors": {
        "ruby": {"type": "color", "val": (220, 50, 50), "cost": 50, "curr": "coins"},
        "sapphire": {"type": "color", "val": (50, 100, 250), "cost": 50, "curr": "coins"},
        "gold_slime": {"type": "color", "val": (255, 215, 0), "cost": 5, "curr": "stars"},
    },
    "hats": {
        "cap": {"type": "hat", "val": "cap", "cost": 100, "curr": "coins"},
        "crown": {"type": "hat", "val": "crown", "cost": 10, "curr": "stars"},
    },
    "glasses": {
        "sun": {"type": "glasses", "val": "sun", "cost": 150, "curr": "coins"},
        "nerd": {"type": "glasses", "val": "nerd", "cost": 80, "curr": "coins"}
    }
}

CONT_DATA = {
    1: {"name": "Asia",          "c_top": (10, 10, 40),   "c_bot": (60, 20, 80)},
    2: {"name": "Europe",        "c_top": (20, 40, 80),   "c_bot": (10, 15, 40)},
    3: {"name": "Africa",        "c_top": (80, 30, 10),   "c_bot": (140, 60, 10)},
    4: {"name": "North America", "c_top": (15, 30, 60),   "c_bot": (40, 100, 140)},
    5: {"name": "South America", "c_top": (10, 50, 20),   "c_bot": (0, 80, 40)},
    6: {"name": "Australia",     "c_top": (100, 40, 10),  "c_bot": (180, 100, 30)},
    7: {"name": "Antarctica",    "c_top": (40, 80, 120),  "c_bot": (180, 220, 255)}
}

# format: Country: [Bronze Stage, Silver Stage, Gold Stage]
WORLDS_DATA = {
    1: [ # Asia
        {"name": "Japan", "cities": ["Tokyo", "Kyoto", "Osaka"], "plat": (255, 105, 180), "plat_top": (200, 50, 100)},
        {"name": "India", "cities": ["Mumbai", "Delhi", "Bangalore"], "plat": (210, 105, 30), "plat_top": (255, 165, 0)},
        {"name": "China", "cities": ["Beijing", "Shanghai", "Shenzhen"], "plat": (150, 30, 30), "plat_top": (255, 215, 0)},
        {"name": "S.Korea", "cities": ["Seoul", "Busan", "Incheon"], "plat": (70, 70, 90), "plat_top": (0, 255, 255)},
        {"name": "Thailand", "cities": ["Bangkok", "Chiang Mai", "Phuket"], "plat": (101, 67, 33), "plat_top": (50, 200, 50)}
    ],
    2: [ # Europe
        {"name": "UK", "cities": ["London", "Manchester", "Edinburgh"], "plat": (100, 100, 150), "plat_top": (200, 50, 50)},
        {"name": "France", "cities": ["Paris", "Lyon", "Marseille"], "plat": (70, 130, 180), "plat_top": (200, 200, 200)},
        {"name": "Germany", "cities": ["Berlin", "Munich", "Hamburg"], "plat": (80, 80, 80), "plat_top": (255, 200, 0)},
        {"name": "Italy", "cities": ["Rome", "Milan", "Venice"], "plat": (50, 150, 50), "plat_top": (220, 220, 220)},
        {"name": "Spain", "cities": ["Madrid", "Barcelona", "Valenica"], "plat": (200, 50, 50), "plat_top": (255, 215, 0)}
    ],
    3: [ # Africa
        {"name": "Egypt", "cities": ["Cairo", "Alexandria", "Giza"], "plat": (200, 160, 50), "plat_top": (255, 220, 100)},
        {"name": "S.Africa", "cities": ["Cape Town", "Pretoria", "Durban"], "plat": (50, 120, 80), "plat_top": (255, 150, 50)},
        {"name": "Nigeria", "cities": ["Lagos", "Abuja", "Kano"], "plat": (30, 120, 30), "plat_top": (200, 255, 200)},
        {"name": "Kenya", "cities": ["Nairobi", "Mombasa", "Kisumu"], "plat": (150, 50, 30), "plat_top": (50, 150, 50)},
        {"name": "Morocco", "cities": ["Casablanca", "Rabat", "Marrakesh"], "plat": (180, 0, 0), "plat_top": (0, 120, 50)}
    ],
    4: [ # North America
        {"name": "USA", "cities": ["New York", "Los Angeles", "Chicago"], "plat": (20, 20, 150), "plat_top": (200, 20, 20)},
        {"name": "Canada", "cities": ["Toronto", "Vancouver", "Montreal"], "plat": (220, 30, 30), "plat_top": (250, 250, 250)},
        {"name": "Mexico", "cities": ["Mexico City", "Cancun", "Guadalajara"], "plat": (30, 120, 50), "plat_top": (200, 50, 50)},
        {"name": "Cuba", "cities": ["Havana", "Santiago", "Camagüey"], "plat": (20, 50, 180), "plat_top": (200, 20, 20)},
        {"name": "Panama", "cities": ["Panama City", "Colon", "David"], "plat": (30, 80, 180), "plat_top": (250, 250, 250)}
    ],
    5: [ # South America
        {"name": "Brazil", "cities": ["Rio", "Sao Paulo", "Brasilia"], "plat": (0, 120, 50), "plat_top": (250, 220, 30)},
        {"name": "Argentina", "cities": ["Buenos Aires", "Cordoba", "Rosario"], "plat": (100, 180, 255), "plat_top": (255, 255, 255)},
        {"name": "Chile", "cities": ["Santiago", "Valparaiso", "Concepcion"], "plat": (200, 20, 20), "plat_top": (20, 40, 140)},
        {"name": "Colombia", "cities": ["Bogota", "Medellin", "Cali"], "plat": (250, 200, 0), "plat_top": (0, 50, 150)},
        {"name": "Peru", "cities": ["Lima", "Cusco", "Arequipa"], "plat": (180, 20, 20), "plat_top": (255, 255, 255)}
    ],
    6: [ # Australia/Oceania
        {"name": "Australia", "cities": ["Sydney", "Melbourne", "Brisbane"], "plat": (255, 180, 0), "plat_top": (0, 100, 50)},
        {"name": "New Zealand", "cities": ["Auckland", "Wellington", "Christchurch"], "plat": (20, 20, 20), "plat_top": (250, 250, 250)},
        {"name": "Fiji", "cities": ["Suva", "Nadi", "Lautoka"], "plat": (50, 150, 255), "plat_top": (20, 50, 150)},
        {"name": "PNG", "cities": ["Port Moresby", "Lae", "Mt Hagen"], "plat": (200, 20, 20), "plat_top": (250, 200, 20)},
        {"name": "Samoa", "cities": ["Apia", "Asau", "Mulifanua"], "plat": (200, 20, 20), "plat_top": (20, 20, 150)}
    ],
    7: [ # Antarctica (Boss)
        {"name": "Antarctica", "cities": ["Ice Shelf", "Glacier", "South Pole"], "plat": (150, 200, 255), "plat_top": (230, 250, 255)}
    ]
}

def save_research_data(session_id, age_group, mood, diff, q_math, q_mem, q_fact, acc_math, acc_mem, acc_fact, avg_rt, min_rt, max_rt, abs_events, falls, bounces, max_wrong, first_try_pct, sess_num, continent, level, stage, acc, coins, time_taken, fails, asked, memory_score, reaction_time_ms, calm_breaks, history):
    file_exists = os.path.isfile("research_log.csv")
    try:
        cont_name = CONT_DATA.get(continent, {}).get("name", f"World {continent}")
        lvl_data = WORLDS_DATA.get(continent, [{}])[level]
        country = lvl_data.get("name", "Unknown")
        city = lvl_data.get("cities", ["Bronze", "Silver", "Gold"])[stage]
        with open("research_log.csv", "a", newline="") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Timestamp", "Session ID", "Age Group", "Session Mood", "Difficulty Level",
                    "Continent", "Country", "Stage", "City",
                    "Questions Math", "Questions Memory", "Questions Factual",
                    "Math Acc (%)", "Memory Acc (%)", "Factual Acc (%)",
                    "Avg Response (ms)", "Min Response (ms)", "Max Response (ms)",
                    "Possible Absences", "Platform Falls", "Bounce Pad Uses",
                    "Max Consec Wrong", "First Try (%)", "Session Number",
                    "Time Taken (s)", "Total Asked", "Total Fails", "Total Acc (%)", "Coins Collected",
                    "Memory Score", "Reaction Time (ms)", "Calm Breaks Triggered"
                ])
            writer.writerow([
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), session_id, age_group, mood, diff,
                cont_name, country, stage, city,
                q_math, q_mem, q_fact,
                acc_math, acc_mem, acc_fact,
                int(avg_rt), int(min_rt), int(max_rt),
                abs_events, falls, bounces, max_wrong, first_try_pct, sess_num,
                int(time_taken), asked, fails, acc, coins,
                memory_score, reaction_time_ms, calm_breaks
            ])
    except: pass

LOBBY_DIALOGS = [
    "Hey! Click me to see a trick!",
    "My brain is ready for some puzzles!",
    "Are we going to World 2 yet?",
    "Insight stars make me glow inside.",
    "Did you know math builds neural pathways?",
    "Hurry up, the adventure awaits!",
    "I need a new hat from the shop."
]

def clamp(val, min_val, max_val): return max(min_val, min(val, max_val))
def load_save():
    default_save = {
        "total_coins": 0, "insight_stars": 0, "exp": 0, "level": 1, 
        "unlocked_worlds": {"1": [0]}, # Dict mapping Continent -> list of unlocked levels
        "unlocked_stages": {"1-0": [0]}, # Mapping "Cont-Level" -> list of unlocked stages
        "owned_items": ["default"], "equipped_color": "default", "equipped_hat": "none", "equipped_glasses": "none",
        "history_log": [], "vol_music": 0.5, "vol_sfx": 0.5,
        "missions": {
            "coins": {"type": "coins", "target": 50, "progress": 0, "completed": False},
            "stars": {"type": "stars", "target": 2, "progress": 0, "completed": False},
            "questions": {"type": "questions", "target": 8, "progress": 0, "completed": False},
            "streak": {"type": "streak", "target": 5, "progress": 0, "completed": False}
        },
        "current_session_mood": "neutral",
        "difficulty_level": 1,
        "session_number": 1,
        "last_play_date": "",
        "play_streak": 0,
        "seen_questions": [],
        "cognitive_profile": {'math_accuracy': [], 'memory_accuracy': [], 'attention_accuracy': [], 'logic_accuracy': [], 'knowledge_accuracy': [], 'avg_response_time': [], 'fail_rate': []}
    }
    if os.path.exists("save_data.json"):
        with open("save_data.json", "r") as f:
            try:
                data = json.load(f)
                if isinstance(data.get("unlocked_worlds"), list):
                    data["unlocked_worlds"] = {"1": [0]}
                    data["unlocked_stages"] = {"1-0": [0]}
                if "intellect_stars" in data: data["insight_stars"] = data["intellect_stars"]
                if "memory_shards" in data: data["insight_stars"] = data["memory_shards"]
                if "equipped_item" in data: data["equipped_color"] = data.get("equipped_item", "default")
                for k, v in default_save.items():
                    if k not in data: data[k] = v
                return data
            except: pass
    return default_save

def save_game(data):
    with open("save_data.json", "w") as f: json.dump(data, f)

def get_gradient_surface(w, h, top_color, bottom_color):
    surf = pygame.Surface((1, 2)); surf.set_at((0, 0), top_color); surf.set_at((0, 1), bottom_color)
    return pygame.transform.smoothscale(surf, (w, h))

bg_gradients = {}
def draw_parallax_bg(surface, scroll_x, continent_index, country_index, clouds=None):
    c_data = CONT_DATA.get(continent_index, CONT_DATA[1])
    c_top, c_bot = c_data["c_top"], c_data["c_bot"]
    bg_key = f"{continent_index}_{country_index}"
    if bg_key not in bg_gradients:
        bg_gradients[bg_key] = get_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, c_top, c_bot)
    surface.blit(bg_gradients[bg_key], (0, 0))

    if continent_index <= 3:
        sun_pos = (200 - scroll_x * 0.05, 300)
        for r in range(120, 60, -15):
            glow = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 230, 100, max(0, 150 - r)), (r, r), r)
            surface.blit(glow, (sun_pos[0]-r, sun_pos[1]-r))
        pygame.draw.circle(surface, (255, 250, 200), sun_pos, 50)
    elif continent_index <= 6:
        pygame.draw.circle(surface, (220, 220, 220), (500 - scroll_x * 0.05, 100), 50)
    else: # Antarctica
        pygame.draw.circle(surface, (180, 220, 255), (300 - scroll_x * 0.05, 120), 80)

    t = pygame.time.get_ticks()
    if continent_index == 1 and country_index == 0: # Japan
        for i in range(20):
            px = ((i * 100) - scroll_x * 0.3 + (t * 0.02) * (i%3+1)) % SCREEN_WIDTH
            py = ((i * 50) + (t * 0.05) * (i%2+1)) % SCREEN_HEIGHT
            pygame.draw.circle(surface, (255, 180, 200), (int(px), int(py)), 4)
    elif continent_index == 3: # Africa
        for i in range(5):
            x_base = (i * 300) - (scroll_x * 0.1) % 300
            pygame.draw.polygon(surface, (200, 150, 80), [(x_base-100, SCREEN_HEIGHT), (x_base+150, SCREEN_HEIGHT-100), (x_base+400, SCREEN_HEIGHT)])
    elif continent_index == 7: # Antarctica
        for i in range(30):
            px = ((i * 80) - scroll_x * 0.1 + (t * 0.01)) % SCREEN_WIDTH
            py = ((i * 60) + (t * 0.06) * (i%3+1)) % SCREEN_HEIGHT
            pygame.draw.circle(surface, WHITE, (int(px), int(py)), 2)

    p1_col = tuple(max(0, x - 50) for x in c_top)
    p2_col = tuple(max(0, x - 30) for x in c_bot)

    for i in range(-5, 20):
        x_base = i * 400 - (scroll_x * 0.2)
        h = 200 + (abs(math.sin(i)) * 150)
        pygame.draw.polygon(surface, p1_col, [(x_base, SCREEN_HEIGHT), (x_base + 200, SCREEN_HEIGHT - h), (x_base + 400, SCREEN_HEIGHT)])
        
    for i in range(-5, 50):
        x_base = i * 300 - (scroll_x * 0.4)
        h = 100 + (abs(math.cos(i)) * 120)
        pygame.draw.polygon(surface, p2_col, [(x_base, SCREEN_HEIGHT), (x_base + 150, SCREEN_HEIGHT - h), (x_base + 300, SCREEN_HEIGHT)])

TEXT_CACHE = {}
def get_cached_text(text, font, color, outline_col):
    key = (id(font), text, color, outline_col)
    if key not in TEXT_CACHE:
        txt_fill = font.render(str(text), True, color)
        if outline_col:
            txt_outline = font.render(str(text), True, outline_col)
            surf = pygame.Surface((txt_fill.get_width() + 4, txt_fill.get_height() + 4), pygame.SRCALPHA)
            for dx in [0, 2, 4]:
                for dy in [0, 2, 4]:
                    if dx != 2 or dy != 2: surf.blit(txt_outline, (dx, dy))
            surf.blit(txt_fill, (2, 2))
            TEXT_CACHE[key] = surf
        else:
            TEXT_CACHE[key] = txt_fill
    return TEXT_CACHE[key]

def draw_text_outlined(surface, text, font, color, outline_col, x, y, center=True):
    surf = get_cached_text(text, font, color, outline_col)
    rect = surf.get_rect()
    if center: rect.center = (x, y)
    else: rect.topleft = (x - 2 if outline_col else x, y - 2 if outline_col else y)
    surface.blit(surf, rect)

# ==========================================================
# Core Classes
# ==========================================================

class RingPulse:
    def __init__(self, x, y, col): self.x,self.y,self.col,self.r,self.life = x,y,col,10,20
    def update(self): self.r += 8; self.life -= 2
    def draw(self, surf, cx, cy):
        if self.life > 0:
            s = pygame.Surface((self.r*2,self.r*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.col, int(self.life*10)), (self.r,self.r), self.r, 3)
            surf.blit(s, (self.x-self.r-cx, self.y-self.r-cy))

class FloatText:
    def __init__(self, x, y, text, col): self.x,self.y,self.text,self.col,self.life = x,y,text,col,45
    def update(self):
         self.y -= 1.5; self.life -= 1
    def draw(self, surf, font, cx, cy):
        if self.life > 0:
            alpha = int(255 * (self.life/45))
            t = font.render(self.text, True, self.col)
            t.set_alpha(alpha)
            surf.blit(t, (self.x-cx-t.get_width()//2, self.y-cy))

class ParticleManager:
    def __init__(self):
        self.pool = [[0]*9 for _ in range(250)]
        self.free_slots = list(range(250))
        self.active = []
        
    def add(self, x, y, col, speed_x, speed_y, life, size=5, shape="circle"):
        if self.free_slots:
            idx = self.free_slots.pop()
            self.pool[idx] = [x, y, speed_x, speed_y, life, life, col, size, shape]
            self.active.append(idx)
            
    def add_burst(self, x, y, col, count=10, shape="circle"):
        for _ in range(count):
            self.add(x, y, col, random.uniform(-3, 3), random.uniform(-4, 1), random.randint(20, 40), random.randint(3, 8), shape)
            
    def add_star_burst(self, x, y, count=12):
        for i in range(count):
            angle = (i / count) * 2 * math.pi
            speed = random.uniform(3, 7)
            self.add(x, y, GOLD, math.cos(angle)*speed, math.sin(angle)*speed, random.randint(30,60), random.randint(5,10), 'star')

    def add_confetti(self, x, y, count=30):
        colors = [RED, BLUE, GOLD, GRASS_GREEN, PURPLE, CYAN]
        for _ in range(count):
            self.add(x, y, random.choice(colors), random.uniform(-5, 5), random.uniform(-8, -2), random.randint(40, 80), random.randint(4, 8), "square")
            
    def update_and_draw(self, surface, camera_x, camera_y):
        dead = []
        for idx in self.active:
            p = self.pool[idx]
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.15
            p[4] -= 1
            if p[4] <= 0:
                dead.append(idx)
            else:
                alpha_ratio = p[4] / p[5]
                s = int(p[7] * alpha_ratio)
                if s > 0:
                    px, py = int(p[0] - camera_x), int(p[1] - camera_y)
                    alpha = int(255 * alpha_ratio)
                    surf = pygame.Surface((s*2, s*2), pygame.SRCALPHA)
                    if p[8] == "square": 
                        pygame.draw.rect(surf, (*p[6], alpha), (0, 0, s*2, s*2))
                        surface.blit(surf, (px, py))
                    elif p[8] == "star":
                        pts = []
                        for i in range(10):
                            r = s if i%2==0 else s*0.4
                            a = i * math.pi / 5 - math.pi/2
                            pts.append((s + r*math.cos(a), s + r*math.sin(a)))
                        pygame.draw.polygon(surf, (*p[6], alpha), pts)
                        surface.blit(surf, (px-s, py-s))
                    else: 
                        pygame.draw.circle(surf, (*p[6], alpha), (s, s), s)
                        surface.blit(surf, (px-s, py-s))
        for d in dead:
            self.active.remove(d)
            self.free_slots.append(d)

class Camera:
    def __init__(self): 
        self.x, self.y = 0, 0
        self.shake_val = 0
    def shake(self, amount):
        self.shake_val = amount
    def update(self, target_rect):
        self.x += (target_rect.centerx - SCREEN_WIDTH // 2 - self.x) * 0.1
        self.y += (target_rect.centery - SCREEN_HEIGHT // 2 + 50 - self.y) * 0.1
        self.y = clamp(self.y, -1000, 200)
        self.x = max(0, self.x)
        if self.shake_val > 0:
            self.x += random.uniform(-self.shake_val, self.shake_val)
            self.y += random.uniform(-self.shake_val, self.shake_val)
            self.shake_val *= 0.9
            if self.shake_val < 0.5: self.shake_val = 0

class Player:
    def __init__(self, x, y, save_data):
        self.rect = pygame.Rect(x, y, 40, 40)
        self.vel_x, self.vel_y = 0, 0
        self.on_ground = False
        self.facing_right = True
        self.squash = 1.0
        self.speed, self.jump_power, self.gravity = 6.5, -15.5, 1.05
        self.coyote_timer = 0
        self.anim_timer = 0
        self.dead = False
        self.save_data = save_data
        self.jump_buffer = 0
        self.emotion = 'normal'
        self.emotion_timer = 0
        self.death_anim = 0
        
    def get_color(self):
        ec = self.save_data.get("equipped_color", "default")
        if ec == "default": return (50, 220, 120)
        for _, cat in SHOP_ITEMS.items():
            if ec in cat and cat[ec]["type"] == "color": return cat[ec]["val"]
        return (50, 220, 120)

    def jump(self, particles, sound=True):
        if self.on_ground or self.coyote_timer > 0:
            if sound and JUMP_SOUND: JUMP_SOUND.play()
            self.vel_y = self.jump_power
            self.on_ground = False
            self.coyote_timer = 0
            self.squash = 0.4
            particles.add_burst(self.rect.centerx, self.rect.bottom, WHITE, 8)
            return True
        return False

    def draw(self, surface, cam_x, cam_y, scale_mod=1.0):
        self.anim_timer += 1
        self.squash += (1.0 - self.squash) * 0.2
        col = self.get_color()
        hat = self.save_data.get("equipped_hat", "none")
        glas = self.save_data.get("equipped_glasses", "none")
        
        bw, bh = int(40 * self.squash * scale_mod), int(40 / self.squash * scale_mod)
        rx = int(self.rect.centerx - bw//2 - cam_x)
        ry = int(self.rect.bottom - bh - cam_y)
        
        if self.death_anim > 0:
            scale = self.death_anim / 18.0
            bw, bh = int(bw * scale), int(bh * scale)
            rx = int(self.rect.centerx - bw//2 - cam_x)
            ry = int(self.rect.bottom - bh - cam_y)
            # We will use surface rotation but simple approach is rotating the bop/wobble logic or drawing a rotated surface.
            # A simple way without a sub-surface: we will just use a subsurface for the whole player if death_anim > 0.
        
        if self.death_anim > 0:
            player_surf = pygame.Surface((100, 100), pygame.SRCALPHA)
            surf_cx, surf_cy = 50, 80
            orig_rx, orig_ry = rx, ry
            rx, ry = surf_cx - bw//2, surf_cy - bh
            draw_surf = player_surf
        else:
            draw_surf = surface
        
        bop = math.sin(self.anim_timer * 0.4) * 4 * scale_mod if abs(self.vel_x) > 0.5 and self.on_ground else 0
        wobble = math.sin(self.anim_timer * 0.2) * 5 * scale_mod if not self.on_ground else 0
        
        if not self.on_ground:
            arm = math.sin(self.anim_timer * 0.5) * 15 * scale_mod
            pygame.draw.line(surface, col, (rx, ry + 15*scale_mod), (rx - 20*scale_mod, ry + 5*scale_mod + arm), int(6*scale_mod))
            pygame.draw.line(surface, col, (rx + bw, ry + 15*scale_mod), (rx + bw + 20*scale_mod, ry + 5*scale_mod - arm), int(6*scale_mod))
            
        if abs(self.vel_x) > 4:
            trail_surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(trail_surf, (*col, 60), (0,0,bw,bh), border_radius=int(20*scale_mod))
            surface.blit(trail_surf, (rx - self.vel_x*3, ry))
            surface.blit(trail_surf, (rx - self.vel_x*6, ry))

        # CHAR2: Idle breathing
        idle_bob = 0
        if abs(self.vel_x) < 0.5 and getattr(self, 'on_ground', False):
            idle_bob = math.sin(self.anim_timer * 0.08) * 2

        pygame.draw.rect(surface, col, (rx - wobble/2, ry + bop + idle_bob, bw + abs(wobble), bh - bop), border_radius=int(20*scale_mod))

        # CHAR1: Running Legs
        if getattr(self, 'on_ground', False) and abs(self.vel_x) > 0.5:
            leg_swing = math.sin(self.anim_timer * 0.5) * 15 * scale_mod
            leg_y = ry + bh - 5*scale_mod + math.sin(self.anim_timer*0.5)*8*scale_mod
            pygame.draw.ellipse(draw_surf, col, (rx+5*scale_mod + leg_swing, leg_y, 12*scale_mod, 18*scale_mod))
            pygame.draw.ellipse(draw_surf, col, (rx+bw-17*scale_mod - leg_swing, leg_y, 12*scale_mod, 18*scale_mod))
            
        if self.emotion_timer > 0: self.emotion_timer -= 1
        else: self.emotion = 'normal'
        
        eye_y = ry + 8*scale_mod + bop
        eye_x_off = 8*scale_mod if self.facing_right else -8*scale_mod
        ldx = 4*scale_mod if self.vel_x > 1 else (-4*scale_mod if self.vel_x < -1 else 0)
        ldy = -4*scale_mod if self.vel_y < -1 else (4*scale_mod if self.vel_y > 1 else 0)
        
        for ex in [-10*scale_mod, 10*scale_mod]:
            ex_r = 10*scale_mod
            if self.emotion == 'sad': ex_r = 6*scale_mod
            elif self.emotion == 'happy': ex_r = 13*scale_mod
            pygame.draw.circle(draw_surf, WHITE, (rx + bw//2 + ex + eye_x_off//2, eye_y), int(ex_r))
            pygame.draw.circle(draw_surf, BLACK, (rx + bw//2 + ex + eye_x_off//2 + ldx, eye_y + ldy), int(4*scale_mod))
            if self.emotion == 'sad':
                # furrowed brows
                pygame.draw.line(draw_surf, BLACK, (rx + bw//2 + ex + eye_x_off//2 - 6*scale_mod, eye_y - 10*scale_mod),
                                                 (rx + bw//2 + ex + eye_x_off//2 + 6*scale_mod, eye_y - 6*scale_mod), 3)
            elif self.emotion == 'happy':
                # upward brows
                pygame.draw.line(draw_surf, BLACK, (rx + bw//2 + ex + eye_x_off//2 - 8*scale_mod, eye_y - 15*scale_mod),
                                                 (rx + bw//2 + ex + eye_x_off//2 + 8*scale_mod, eye_y - 18*scale_mod), 2)
                # sparkle
                pygame.draw.circle(draw_surf, GOLD, (rx + bw//2 + ex + eye_x_off//2 + 10*scale_mod, eye_y - 5*scale_mod), 3)
                
        # Speed lines
        if abs(self.vel_x) > self.speed - 0.5:
            for i in range(4):
                lx = rx - 30 if self.vel_x > 0 else rx + bw + 30
                ly = ry + 8 + i*8
                pygame.draw.line(surface, (*col, 120), (lx, ly), (lx - self.vel_x*8, ly), 2)
            
        # Draw Hat/Glasses independent rendering function
        draw_cosmetics(surface, rx, ry, bw, bh, bop, scale_mod, eye_x_off, hat, glas, self.squash, self.facing_right)

def draw_cosmetics(surface, rx, ry, bw, bh, bop, scale_mod, eye_x_off, hat, glas, squash, facing_right=True):
    if hat == "cap":
        hx = rx + bw//2 + eye_x_off//2 - (15*scale_mod*squash)
        hy = ry - (18*scale_mod / squash) + bop
        pygame.draw.ellipse(surface, RED, (hx, hy, 30*scale_mod*squash, 20*scale_mod / squash))
        pygame.draw.rect(surface, RED, (hx if not facing_right else hx+(10*scale_mod*squash), hy+(10*scale_mod / squash), 20*scale_mod*squash, 6*scale_mod / squash))
    elif hat == "crown":
        hx = rx + bw//2 - (15*scale_mod*squash)
        hy = ry - (12*scale_mod / squash) + bop
        hw = 30*scale_mod*squash
        hh = 12*scale_mod / squash
        pygame.draw.polygon(surface, GOLD, [
            (hx, hy+hh), (hx+hw, hy+hh), (hx+hw, hy), 
            (hx+hw*0.75, hy+hh*0.5), (hx+hw*0.5, hy-hh*0.5), 
            (hx+hw*0.25, hy+hh*0.5), (hx, hy)
        ])
        
    if glas in ("sun", "nerd"):
        g_col = BLACK if glas == "sun" else WHITE
        eye_y = ry + (8*scale_mod / squash) + bop
        gr_w = 34 * scale_mod * squash
        gr_h = 10 * scale_mod / squash
        gr_x = rx + bw//2 - gr_w//2 + eye_x_off//2
        gr = pygame.Rect(gr_x, eye_y - 3*scale_mod/squash, gr_w, gr_h)
        pygame.draw.rect(surface, g_col, gr, border_radius=3)
        if glas == "nerd": 
            pygame.draw.rect(surface, BLACK, gr, int(2*scale_mod), border_radius=3)
            pygame.draw.line(surface, BLACK, (gr.centerx-4*scale_mod, gr.centery), (gr.centerx+4*scale_mod, gr.centery), int(2*scale_mod))

class Platform:
    def __init__(self, x, y, w, h, plat_type="normal", limit_x=0):
        self.rect = pygame.Rect(x, y, w, h)
        self.type, self.start_x, self.limit_x = plat_type, x, limit_x
        self.move_dir = 1
        self.timer = 0
        self.flicker, self.dead = False, False

    def update(self):
        
        if self.type == "moving" and self.limit_x > 0:
            self.rect.x += 2 * self.move_dir
            if abs(self.rect.x - self.start_x) > self.limit_x: self.move_dir *= -1
        elif self.type == "disappearing" and self.timer > 0:
            self.timer -= 1
            if self.timer < 60: self.flicker = (self.timer % 10 < 5)
            if self.timer <= 0: self.dead = True

    def draw(self, surface, cam_x, cam_y, world_index=1):
        if self.dead or self.flicker: return
        rx, ry = self.rect.x - cam_x, self.rect.y - cam_y
        
        if self.type != "spike":
            shadow_surf = pygame.Surface((self.rect.width + 20, 20), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (0, 0, 0, 80), (0, 0, self.rect.width + 20, 20))
            surface.blit(shadow_surf, (rx - 10, ry + self.rect.height - 5))

        if self.type == "spike":
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.005))
            glow_surf = pygame.Surface((self.rect.width + 60, self.rect.height + 60), pygame.SRCALPHA)
            pygame.draw.ellipse(glow_surf, (255, 0, 0, int(80 * pulse)), (0, 0, self.rect.width + 60, self.rect.height + 60))
            surface.blit(glow_surf, (rx - 30, ry - 30))
            for i in range(0, self.rect.width, 20):
                pygame.draw.polygon(surface, RED, [(rx+i, ry+self.rect.height), (rx+i+10, ry), (rx+i+20, ry+self.rect.height)])
            return

        elif self.type == "slippery":
            bg_col, top_col = PURPLE, (200, 100, 255)
            sym = "❄"
        elif self.type == "disappearing":
            bg_col, top_col = CYAN, (150, 255, 255)
            sym = "⚡"
        elif self.type == "bounce_pad":
            bg_col, top_col = (255, 100, 200), WHITE
            sym = None
        elif self.type == "moving":
            bg_col, top_col = ORANGE, (255, 200, 100)
            sym = None
        else:
            w_data = WORLDS_DATA.get(world_index[0], WORLDS_DATA[1])[world_index[1]]
            bg_col, top_col = w_data["plat"], w_data["plat_top"]
            sym = None

        pygame.draw.rect(surface, bg_col, (rx, ry, self.rect.width, self.rect.height), border_radius=8)
        pygame.draw.rect(surface, top_col, (rx, ry, self.rect.width, 15), border_radius=8)
        hl_col = (min(255, top_col[0]+50), min(255, top_col[1]+50), min(255, top_col[2]+50))
        pygame.draw.line(surface, hl_col, (rx+8, ry+4), (rx+self.rect.width-8, ry+4), 2)
        
        if sym:
            surface.blit(FONT_SYMBOL.render(sym, True, BLACK if self.type=="disappearing" else WHITE), (rx + self.rect.width//2 - 10, ry + self.rect.height//2 - 15))
            
        if self.type == "moving":
            anim_offset = (pygame.time.get_ticks() // 200) % 3
            arrow = ">>" if self.move_dir > 0 else "<<"
            col = WHITE if anim_offset == 0 else (255, 200, 100)
            txt = FONT_SYMBOL.render(arrow, True, col)
            surface.blit(txt, (rx + self.rect.width//2 - txt.get_width()//2, ry + self.rect.height//2 - txt.get_height()//2))

class Coin:
    def __init__(self, x, y, c_type="gold"):
        self.rect = pygame.Rect(x, y, 20, 20)
        self.type, self.base_y, self.timer, self.collected = c_type, y, random.uniform(0, 100), False
        
    def update(self, player, particles=None):
        if self.collected: return
        dx, dy = self.rect.centerx - player.rect.centerx, self.rect.centery - player.rect.centery
        dist = math.hypot(dx, dy)
        if dist < 120 and self.type == "gold" and dist != 0:
            self.rect.x -= 8 * (dx / dist); self.rect.y -= 8 * (dy / dist)
            if particles:
                particles.add(self.rect.centerx, self.rect.centery, GOLD, random.uniform(-1,1), random.uniform(-1,1), 15, 4)
                
    def draw(self, surface, cam_x, cam_y):
        if self.collected: return
        self.timer += 0.1
        rx, ry = self.rect.x - cam_x, self.base_y + math.sin(self.timer) * 10 - cam_y
        w = max(2, int(24 * abs(math.cos(self.timer * 0.5))))
        pygame.draw.ellipse(surface, GOLD if self.type == "gold" else RED, (rx + 12 - w//2, ry, w, 24))
        if w > 4: pygame.draw.ellipse(surface, WHITE, (rx + 12 - w//4, ry + 4, w//2, 16), 2)
        if self.type == "fake": surface.blit(FONT_SYMBOL.render("🔴", True, DARK_RED), (rx + 2, ry - 15))

class Sign:
    def __init__(self, x, y, icon, desc, color):
        self.rect = pygame.Rect(x, y, 60, 60)
        self.icon, self.desc, self.color = icon, desc, color
    def draw(self, surface, cam_x, cam_y):
        rx, ry = self.rect.x - cam_x, self.rect.y - cam_y
        pygame.draw.rect(surface, WOOD, (rx + 25, ry + 40, 10, 40))
        pygame.draw.rect(surface, WOOD, (rx - 10, ry, 80, 50), border_radius=5)
        pygame.draw.rect(surface, self.color, (rx - 10, ry, 80, 50), 3, border_radius=5)
        surface.blit(FONT_SYMBOL.render(self.icon, True, self.color), (rx + 15, ry + 5))

class Gate:
    def __init__(self, x, y, req_coins):
        self.rect = pygame.Rect(x, y, 40, 100); self.req_coins = req_coins
        self.timer = 0; self.unlocked = False

    def draw(self, surface, cam_x, cam_y):
        if self.unlocked: return
        self.timer += 1
        rx, ry = self.rect.x - cam_x, self.rect.y - cam_y
        rect_l = pygame.Rect(rx-10, ry, 20, self.rect.height)
        rect_r = pygame.Rect(rx+self.rect.width-10, ry, 20, self.rect.height)
        import math
        pygame.draw.arc(surface, CYAN, rect_l, math.pi/2, 3*math.pi/2, 4)
        pygame.draw.arc(surface, CYAN, rect_r, -math.pi/2, math.pi/2, 4)
        for i in range(3):
            ang = self.timer * 0.1 + (i * 2 * math.pi / 3)
            px = rx + self.rect.width/2 + math.cos(ang) * 20
            py = ry + self.rect.height/2 + math.sin(ang) * 40
            pygame.draw.circle(surface, GRASS_GREEN, (int(px), int(py)), 3)
        draw_text_outlined(surface, f"{self.req_coins}", FONT_SMALL, WHITE, BLACK, rx + 20, ry + 50)

class BossGate(Gate):
    def __init__(self, x, y, req_correct):
        super().__init__(x, y, 0)
        self.rect = pygame.Rect(x, y, 150, 300)
        self.required = req_correct

    def draw(self, surface, cam_x, cam_y):
        if self.unlocked: return
        rx, ry = self.rect.x - cam_x, self.rect.y - cam_y
        pygame.draw.polygon(surface, (180, 220, 255), [(rx, ry+300), (rx+75, ry), (rx+150, ry+300)])
        pygame.draw.polygon(surface, WHITE, [(rx+30, ry+100), (rx+75, ry), (rx+120, ry+100)])
        draw_text_outlined(surface, f"HP: {self.required}", FONT_LARGE, RED, WHITE, rx+75, ry+150)


# ==========================================================
# Main Game Loop
# ==========================================================
class Game:
    @property
    def state(self): return getattr(self, '_state', 'disclaimer')
    @state.setter
    def state(self, val): self._state = val
    @property
    def lobby_ui_state(self): return getattr(self, '_lobby_ui_state', 'base')
    @lobby_ui_state.setter
    def lobby_ui_state(self, val): self._lobby_ui_state = val
    
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Cognitive Adventure")
        self.clock = pygame.time.Clock()
        self.save_data = load_save()
        
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        last = self.save_data.get("last_play_date", "")
        if last != today:
            if last:
                try:
                    delta = (datetime.datetime.strptime(today, "%Y-%m-%d") - datetime.datetime.strptime(last, "%Y-%m-%d")).days
                    if delta == 1: self.save_data["play_streak"] = self.save_data.get("play_streak", 0) + 1
                    else: self.save_data["play_streak"] = 1
                except: self.save_data["play_streak"] = 1
            else: self.save_data["play_streak"] = 1
            self.save_data["last_play_date"] = today
            self.save_dirty = True
            self.show_daily_chest = True
        else:
            self.show_daily_chest = False
            
        if "achievements" not in self.save_data: self.save_data["achievements"] = []
        
        if pygame.mixer.get_init():
            try: pygame.mixer.music.set_volume(self.save_data["vol_music"])
            except: pass
            try:
                vol = self.save_data.get("vol_sfx", 0.5) * 0.8
                for s in [CHIME_SOUND, BUZZER_SOUND, JUMP_SOUND, COIN_SOUND, HIT_SOUND, WRONG_SOUND, BOUNCE_SOUND, STAR_SOUND]:
                    if s: s.set_volume(vol)
            except: pass
            
        self.screen_flash = 0
        self.screen_flash_color = (255, 255, 255)
        self.float_texts = []
        
        self.transition_alpha = 0
        self.fade_dir = 0
        self.next_state = None
        self.next_lobby_ui_state = None
        self.transition_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.transition_surf.fill(BLACK)
        
        import random
        self.clouds = [{'x': random.randint(0,3000), 'y': random.randint(50,200), 'w': random.randint(120,300), 'h': random.randint(30,60)} for _ in range(6)]
        
        self.vignette = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for y in range(200):
            a = int(180 * (1 - (y/200)))
            pygame.draw.line(self.vignette, (0,0,0,a), (0,y), (SCREEN_WIDTH,y))
            pygame.draw.line(self.vignette, (0,0,0,a), (0,SCREEN_HEIGHT-y), (SCREEN_WIDTH,SCREEN_HEIGHT-y))
        
        # Pre-compute gradients
        for c_idx, c_data in CONT_DATA.items():
            for country_idx in range(len(WORLDS_DATA.get(c_idx, []))):
                bg_key = f"{c_idx}_{country_idx}"
                if bg_key not in bg_gradients:
                    bg_gradients[bg_key] = get_gradient_surface(SCREEN_WIDTH, SCREEN_HEIGHT, c_data["c_top"], c_data["c_bot"])
                    
        self.save_dirty = False
        self.frame_count = 0
        
        self.particles = ParticleManager()
        self.camera = Camera()
        self._state = "disclaimer"
        self._lobby_ui_state = "base"
        self.lobby_player = Player(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50, self.save_data)
        
        self.current_continent = 1
        self.current_country = 0
        self.current_stage = 0
        
        self.save_data["session_number"] = self.save_data.get("session_number", 0) + 1
        
        # E12: Streak Tracking
        today_str = datetime.date.today().isoformat()
        last_date_str = self.save_data.get("last_play_date", "")
        if last_date_str:
            try:
                last_date = datetime.date.fromisoformat(last_date_str)
                delta = datetime.date.today() - last_date
                if delta.days == 1:
                    self.save_data["play_streak"] += 1
                elif delta.days > 1:
                    self.save_data["play_streak"] = 1
            except:
                self.save_data["play_streak"] = 1
        else:
            self.save_data["play_streak"] = 1
            
        self.save_data["last_play_date"] = today_str
        
        # Check streak mission
        if "streak" in self.save_data["missions"] and not self.save_data["missions"]["streak"]["completed"]:
            self.save_data["missions"]["streak"]["progress"] = self.save_data["play_streak"]
            if self.save_data["missions"]["streak"]["progress"] >= self.save_data["missions"]["streak"]["target"]:
                self.save_data["missions"]["streak"]["completed"] = True
                self.save_data["insight_stars"] += 5
        self.session_id = str(uuid.uuid4())[:8]
        self.child_age_group = "7-9"
        
        self.dialog_timer = 180 # 3 seconds initial
        self.current_dialog = ""
        self.dialog_fade = 0
        
        self.generate_question_pools()
        self.reset_level_state()
        
    def generate_question_pools(self):
        self.world_pool = {}
        for w in range(1, 8):
            pool = []
            # Base factual/knowledge
            pool.append({"q": f"Is world {w} on Earth?", "opts": ["Yes", "No"], "correct": 0, "category": "knowledge"})
            pool.append({"q": "Does a fish breathe water?", "opts": ["Yes", "No"], "correct": 0, "category": "knowledge"})
            pool.append({"q": "What color is a banana?", "opts": ["Yellow", "Purple", "Red"], "correct": 0, "category": "knowledge"})
            pool.append({"q": "Water boils at how many degrees Celsius?", "opts": ["50", "100", "0"], "correct": 1, "category": "knowledge"})
            # Logic
            pool.append({"q": "If A > B and B > C, which is biggest?", "opts": ["A", "B", "C"], "correct": 0, "category": "logic"})
            pool.append({"q": "Which is heavier: 1lb feathers or 1lb rocks?", "opts": ["Feathers", "Rocks", "Same"], "correct": 2, "category": "logic"})
            pool.append({"q": "If yesterday was Tuesday, today is?", "opts": ["Monday", "Wednesday", "Thursday"], "correct": 1, "category": "logic"})
            pool.append({"q": "If you drive 60mph for 2 hours, how far?", "opts": ["60m", "100m", "120m"], "correct": 2, "category": "logic"})
            # Attention/Observation
            pool.append({"q": "What alerted you that a platorm moves?", "opts": ["Chime", "Color", "Silence"], "correct": 1, "category": "attention"})
            pool.append({"q": "A chime indicates what?", "opts": ["Danger", "Safety", "Moving"], "correct": 1, "category": "attention"})
            pool.append({"q": "The LIGHTNING symbol signifies what?", "opts": ["Speed", "Vanish", "Health"], "correct": 1, "category": "attention"})
            pool.append({"q": "Which symbol warns of slipperiness?", "opts": ["SNOWFLAKE", "LIGHTNING", "RED CIRCLE"], "correct": 0, "category": "attention"})
            pool.append({"q": "Touching a fake RED coin does what?", "opts": ["Slows you", "Nothing", "Takes 5 coins"], "correct": 1, "category": "attention"})
            # General
            pool.append({"q": "How many corners does a square have?", "opts": ["2", "4", "8"], "correct": 1, "category": "math"})
            pool.append({"q": "What comes after 1, 2, 3?", "opts": ["4", "5", "6"], "correct": 0, "category": "logic"})
            random.shuffle(pool)
            self.world_pool[w] = pool

    def add_exp(self, amount):
        self.save_data["exp"] += amount
        needed = self.save_data["level"] * 100
        while self.save_data["exp"] >= needed:
            self.save_data["exp"] -= needed
            self.save_data["level"] += 1
            needed = self.save_data["level"] * 100
            self.particles.add_confetti(SCREEN_WIDTH//2, 100, 30)
            self.screen_flash = 8
            self.screen_flash_color = (100, 255, 100)
            if STAR_SOUND: STAR_SOUND.play()
        self.save()


    def change_state(self, new_state, new_lobby_state=None):
        self.next_state = new_state
        self.next_lobby_ui_state = new_lobby_state
        self.transition_alpha = 1
        self.fade_dir = 1

    def reset_level_state(self):
        self.checkpoint = (100, 300)
        self.player = Player(*self.checkpoint, self.save_data)
        self.platforms = []; self.coins = []; self.signs = []; self.gates = []; self.float_texts = []
        self.coins_collected = 0
        self.time_left = 600
        self.stage_start_time = time.time()
        self.question_ui = None
        self.log_retries, self.log_q_asked, self.log_q_corr = 0, 0, 0
        
        # New Metrics
        self.session_response_times = []
        self.possible_absence_events = 0
        self.platform_falls_count = 0
        self.bounce_pad_uses = 0
        self.consecutive_wrong_max = 0
        self.current_consecutive_wrong = 0
        self.first_try_count = 0
        self.category_counts = {'math': [0,0], 'memory': [0,0], 'attention': [0,0], 'logic': [0,0], 'knowledge': [0,0]} # asked, correct
        self.last_move_time = pygame.time.get_ticks()
        
        # Phase 2 Metrics
        self.memory_score = 0
        self.reaction_time_ms = -1
        self.calm_breaks = 0
        self.gate_encounters = 0
        
    def save(self): self.save_dirty = True
    def force_save(self):
        save_game(self.save_data)
        self.save_dirty = False

    def trigger_question(self, gate):
        self.active_gate = gate
        self.gate_encounters += 1
        
        # E10: Reaction Task (15% chance, or roughly once per stage)
        if random.random() < 0.15 and self.reaction_time_ms == -1:
            self.change_state("reaction_task")
            self.reaction_ui = {
                "phase": "wait",
                "start_time": pygame.time.get_ticks(),
                "delay": random.randint(1000, 3000),
                "flash_time": 0
            }
            return

        # E2: Memory Task Module (every 3rd gate)
        if self.gate_encounters % 3 == 0:
            self.change_state("memory_task")
            seq_len = min(5, 3 + (self.save_data.get("difficulty_level", 1) // 3))
            symbols = ["★", "●", "■", "▲", "♦"]
            colors = [RED, BLUE, GRASS_GREEN, GOLD, PURPLE]
            self.memory_ui = {
                "seq": [(random.choice(symbols), random.choice(colors)) for _ in range(seq_len)],
                "start_time": pygame.time.get_ticks(),
                "phase": "show", # show -> recall
                "recall_idx": 0,
                "correct_positions": 0,
                "options": []
            }
            return
            
        self.change_state("question")
        self.log_q_asked += 1
        
        diff = self.save_data.get("difficulty_level", 1)
        pool = self.world_pool.get(self.current_continent, [])
        unseen = [q for q in pool if q["q"] not in self.save_data["seen_questions"]]
        if not unseen: unseen = pool; self.save_data["seen_questions"] = []
        
        if unseen and random.random() > 0.4:
            sel = unseen[0]
            self.save_data["seen_questions"].append(sel["q"])
            q, ans, corr, cat = sel["q"], sel["opts"], sel["correct"], sel["category"]
        else:
            cat = "math"
            ops = ["+", "-"]
            if diff > 3: ops.append("*")
            if diff > 7: ops.append("/")
            
            op = random.choice(ops)
            difficulty_mult = diff
            
            if op == "+":
                a, b = random.randint(10*difficulty_mult, 20*difficulty_mult), random.randint(5*difficulty_mult, 15*difficulty_mult)
                ans_str = str(a + b)
            elif op == "-":
                a, b = random.randint(20*difficulty_mult, 40*difficulty_mult), random.randint(5*difficulty_mult, 19*difficulty_mult)
                ans_str = str(a - b)
            elif op == "*":
                a, b = random.randint(2+difficulty_mult, 5+difficulty_mult), random.randint(2, 5)
                ans_str = str(a * b)
            else: # Division
                b = random.randint(2, 4+difficulty_mult)
                ans_str = str(random.randint(2, 5+difficulty_mult))
                a = int(ans_str) * b
                ans_str = str(int(ans_str))

            q = f"Focus Math: {a} {op} {b} = ?"
            ans = [ans_str, str(int(ans_str) - random.randint(1, 10)), str(int(ans_str) + random.randint(1, 10))]
            random.shuffle(ans)
            corr = ans.index(ans_str)
            
        self.question_ui = {"q": q, "opts": ans, "correct": corr, "category": cat, "start_time": pygame.time.get_ticks(), "shake": 0, "delay": 0, "attempts": 0}
        self.category_counts[cat][0] += 1

    def process_click(self, pos):
        if self.state == "disclaimer":
            if pygame.Rect(SCREEN_WIDTH - 60, SCREEN_HEIGHT - 60, 50, 50).collidepoint(pos):
                self.change_state("therapist_login")
            else:
                if getattr(self, "show_daily_chest", False): self.change_state("daily_chest")
                else: self.change_state("lobby")
        elif self.state == "daily_chest":
            self.save_data["total_coins"] += 50
            if COIN_SOUND: COIN_SOUND.play()
            self.show_daily_chest = False
            self.save_dirty = True
            self.particles.add_burst(SCREEN_WIDTH//2, 350, GOLD, 50)
            self.change_state("lobby")
        elif self.state == "lobby":
            if hasattr(self, 'lobby_player') and getattr(self.lobby_player, 'anim_timer', 0) % 3 == 0:
                self.particles.add(random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT + 10, random.choice([CYAN, GOLD, WHITE, PURPLE]), random.uniform(-0.5, 0.5), random.uniform(-1.5, -0.5), random.randint(60, 120), random.randint(2, 5))
            if self.lobby_ui_state == "base":
                if pygame.Rect(20, 20, 150, 50).collidepoint(pos): self.change_state(self.state, "profile")
                if pygame.Rect(20, SCREEN_HEIGHT - 70, 160, 50).collidepoint(pos): self.change_state(self.state, "inventory")
                if pygame.Rect(SCREEN_WIDTH//2 - 75, 20, 150, 50).collidepoint(pos): self.change_state(self.state, "missions")
                if pygame.Rect(SCREEN_WIDTH - 200, SCREEN_HEIGHT - 80, 180, 60).collidepoint(pos): self.change_state("mood_check")
                if pygame.Rect(SCREEN_WIDTH - 70, 80, 50, 50).collidepoint(pos): self.change_state(self.state, "settings")
                if pygame.Rect(20, SCREEN_HEIGHT - 130, 160, 50).collidepoint(pos):
                    self.change_state("therapist_login")
                    self.therapist_pin_input = ""
                
                # Poke avatar
                if pygame.Rect(SCREEN_WIDTH//2 - 60, SCREEN_HEIGHT//2 - 60, 120, 120).collidepoint(pos):
                    if JUMP_SOUND: JUMP_SOUND.play()
                    self.lobby_player.squash = 0.5; self.lobby_player.vel_y = -5
                    self.particles.add_burst(SCREEN_WIDTH//2, SCREEN_HEIGHT//2+50, self.lobby_player.get_color(), 15)
                    self.dialog_timer = 5 # trigger speech fast
                    
            else:
                if pygame.Rect(20, 20, 100, 40).collidepoint(pos): 
                    self.change_state(self.state, "base"); self.save(); return
                
                if self.lobby_ui_state == "inventory":
                    cur_x = {"coins": 40, "stars": 420}
                    y_offsets = {"coins": 150, "stars": 150}
                    for cat_id in ["colors", "hats", "glasses"]:
                        for k, v in SHOP_ITEMS[cat_id].items():
                            c_type = v["curr"]
                            cx, sy = cur_x[c_type], y_offsets[c_type]
                            
                            if pygame.Rect(cx+200, sy+40, 120, 30).collidepoint(pos):
                                if k in self.save_data["owned_items"]:
                                    if v["type"] == "color": self.save_data["equipped_color"] = k
                                    elif v["type"] == "hat": self.save_data["equipped_hat"] = "none" if self.save_data["equipped_hat"] == k else k
                                    else: self.save_data["equipped_glasses"] = "none" if self.save_data["equipped_glasses"] == k else k
                                    if COIN_SOUND: COIN_SOUND.play()
                                else:
                                    cost = v["cost"]
                                    if v["curr"] == "coins" and self.save_data["total_coins"] >= cost:
                                        self.save_data["total_coins"] -= cost; self.save_data["owned_items"].append(k)
                                        if COIN_SOUND: COIN_SOUND.play()
                                    elif v["curr"] == "stars" and self.save_data["insight_stars"] >= cost:
                                        self.save_data["insight_stars"] -= cost; self.save_data["owned_items"].append(k)
                                        if STAR_SOUND: STAR_SOUND.play()
                                    else:
                                        if WRONG_SOUND: WRONG_SOUND.play()
                            y_offsets[c_type] += 95
                            
                elif self.lobby_ui_state == "settings":
                    if pygame.Rect(300, 200, 200, 20).collidepoint(pos):
                        self.save_data["vol_music"] = (pos[0] - 300)/200
                        try: pygame.mixer.music.set_volume(self.save_data["vol_music"])
                        except: pass
                    if pygame.Rect(300, 300, 200, 20).collidepoint(pos):
                        self.save_data["vol_sfx"] = (pos[0] - 300)/200
                        try:
                            vol = self.save_data["vol_sfx"] * 0.8
                            for s in [CHIME_SOUND, BUZZER_SOUND, JUMP_SOUND, COIN_SOUND, HIT_SOUND, WRONG_SOUND, BOUNCE_SOUND, STAR_SOUND]:
                                if s: s.set_volume(vol)
                        except: pass

                elif self.lobby_ui_state == "levels":
                    if getattr(self, "selected_continent", None) is None:
                        for i, (cont_id, cont_info) in enumerate(CONT_DATA.items()):
                            col, row = i % 4, i // 4
                            if pygame.Rect(60 + col * 200, 150 + row * 150, 180, 120).collidepoint(pos):
                                if str(cont_id) in self.save_data["unlocked_worlds"]:
                                    self.selected_continent = cont_id
                                    if COIN_SOUND: COIN_SOUND.play()
                                else:
                                    if WRONG_SOUND: WRONG_SOUND.play()
                    elif getattr(self, "selected_country", None) is None:
                        if pygame.Rect(20, 80, 80, 40).collidepoint(pos):
                            self.selected_continent = None
                            if COIN_SOUND: COIN_SOUND.play()
                        else:
                            countries = WORLDS_DATA[self.selected_continent]
                            for i, country in enumerate(countries):
                                col, row = i % 3, i // 3
                                if pygame.Rect(100 + col * 250, 180 + row * 150, 220, 100).collidepoint(pos):
                                    if i in self.save_data["unlocked_worlds"][str(self.selected_continent)]:
                                        self.selected_country = i
                                        if COIN_SOUND: COIN_SOUND.play()
                                    else:
                                        if WRONG_SOUND: WRONG_SOUND.play()
                    else:
                        if pygame.Rect(20, 80, 80, 40).collidepoint(pos):
                            self.selected_country = None
                            if COIN_SOUND: COIN_SOUND.play()
                        else:
                            w = self.selected_continent
                            c = self.selected_country
                            k = f"{w}-{c}"
                            for s in [0, 1, 2]:
                                if s in self.save_data["unlocked_stages"].get(k, []):
                                    if pygame.Rect(150 + s*220, 250, 200, 250).collidepoint(pos):
                                        self.current_continent, self.current_country, self.current_stage = w, c, s
                                        self.change_state("generating")

        elif self.state == "playing":
            if pygame.Rect(SCREEN_WIDTH - 60, 10, 50, 50).collidepoint(pos):
                self.change_state("paused")

        elif self.state == "paused":
            if pygame.Rect(SCREEN_WIDTH//2 - 100, 200, 200, 50).collidepoint(pos): self.change_state("playing")
            if pygame.Rect(SCREEN_WIDTH//2 - 100, 300, 200, 50).collidepoint(pos): 
                self.change_state("lobby", "base")

        elif self.state == "therapist_login":
            if pygame.Rect(20, 20, 100, 40).collidepoint(pos):
                self.change_state("lobby", "base")
                return
            
            for i in range(1, 10):
                row = (i-1) // 3
                col = (i-1) % 3
                bx = SCREEN_WIDTH//2 - 120 + col*80
                by = 250 + row*80
                if pygame.Rect(bx, by, 70, 70).collidepoint(pos):
                    self.therapist_pin_input += str(i)
                    if CHIME_SOUND: CHIME_SOUND.play()
                    if len(self.therapist_pin_input) >= 4:
                        if self.therapist_pin_input == "1234":
                            self.change_state("therapist_dashboard")
                            if STAR_SOUND: STAR_SOUND.play()
                        else:
                            self.therapist_pin_input = ""
                            if WRONG_SOUND: WRONG_SOUND.play()

        elif self.state == "therapist_dashboard":
            if pygame.Rect(20, 20, 100, 40).collidepoint(pos):
                self.change_state("lobby", "base")
                return
            if pygame.Rect(SCREEN_WIDTH - 200, 20, 180, 50).collidepoint(pos):
                try:
                    with open("therapist_report.txt", "w") as f:
                        f.write("Therapist Longitudinal Report\n")
                        f.write("=========================================================\n")
                        f.write("This report tracks the child's cognitive performance over multiple gameplay sessions.\n\n")
                        for h in self.save_data.get("history_log", []):
                            sess_num = h.get('sess', 'Past Session')
                            date_str = h.get('date', 'Unknown Date')
                            acc = h.get('acc', 0)
                            rt = h.get('avg_rt', 'N/A')
                            abs_count = h.get('absences', 0)
                            falls = h.get('falls', 0)
                            
                            f.write(f"Session {sess_num} ({date_str}):\n")
                            f.write(f"  - Overall Accuracy: {acc}%\n")
                            f.write(f"  - Average Response Time: {rt} seconds\n")
                            f.write(f"  - Possible Absence Events (Lapses > 8s): {abs_count}\n")
                            f.write(f"  - Platform Falls: {falls}\n")
                            f.write("-" * 40 + "\n")
                    self.report_saved_toast = 180
                    if CHIME_SOUND: CHIME_SOUND.play()
                except: pass

        elif self.state == "mood_check":
            for i, mood in enumerate(["happy", "neutral", "tired"]):
                if pygame.Rect(SCREEN_WIDTH//2 - 250 + i*180, SCREEN_HEIGHT//2 - 50, 140, 140).collidepoint(pos):
                    self.save_data["current_session_mood"] = mood
                    self.save()
                    if mood == "tired":
                        self.change_state("breathing_exercise")
                        self.breathing_timer = pygame.time.get_ticks()
                    else:
                        self.change_state("lobby", "levels")

        elif self.state == "stage_summary":
            if pygame.Rect(SCREEN_WIDTH//2 - 210, SCREEN_HEIGHT - 100, 200, 60).collidepoint(pos):
                self.change_state("lobby", "levels")
            if pygame.Rect(SCREEN_WIDTH//2 + 10, SCREEN_HEIGHT - 100, 200, 60).collidepoint(pos):
                # Write parent_report.txt
                try:
                    with open("parent_report.txt", "w") as f:
                        f.write(f"Cognitive Adventure - Parent Report\n")
                        f.write(f"=================================\n")
                        f.write(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
                        f.write(f"Accuracy: {self.stage_summary_data['acc']}%\n")
                        f.write(f"Avg Response Time: {self.stage_summary_data['avg_rt']}s\n")
                        f.write(f"Total Coins: {self.save_data['total_coins']}\n")
                        f.write(f"Insight Stars: {self.save_data['insight_stars']}\n")
                        f.write(f"Level Reached: {self.save_data['level']}\n")
                    self.particles.add_confetti(SCREEN_WIDTH//2, 100, 30)
                    self.report_saved_toast = 180
                    if CHIME_SOUND: CHIME_SOUND.play()
                except: pass
                
        elif self.state == "memory_task" and self.memory_ui["phase"] == "recall":
            opts = self.memory_ui["options"]
            opt_start_x = SCREEN_WIDTH//2 - (len(opts) * 120) // 2 + 60
            for i, (sym, col) in enumerate(opts):
                mx, my = opt_start_x + i*120, SCREEN_HEIGHT - 150
                if pygame.Rect(mx-50, my-50, 100, 100).collidepoint(pos):
                    target = self.memory_ui["seq"][self.memory_ui["recall_idx"]]
                    if (sym, col) == target:
                        if CHIME_SOUND: CHIME_SOUND.play()
                        self.particles.add_burst(mx, my, col, 10)
                        self.memory_ui["correct_positions"] += 1
                        self.memory_ui["recall_idx"] += 1
                        
                        if self.memory_ui["recall_idx"] >= len(self.memory_ui["seq"]):
                            self.memory_ui["phase"] = "done"
                            self.memory_ui["start_time"] = pygame.time.get_ticks()
                            c = self.memory_ui["correct_positions"]
                            t = len(self.memory_ui["seq"])
                            self.memory_score = int((c / t) * 100)
                            if c == t:
                                self.save_data["insight_stars"] += 2
                                if STAR_SOUND: STAR_SOUND.play()
                            elif c > 0:
                                self.save_data["insight_stars"] += 1
                                if COIN_SOUND: COIN_SOUND.play()
                            self.save()
                            self.active_gate.unlocked = True
                            self.checkpoint = (self.active_gate.rect.x + 50, self.player.rect.y - 100)
                            if self.active_gate == self.gates[-1]: self.complete_stage()
                    else:
                        if WRONG_SOUND: WRONG_SOUND.play()
                        self.camera.shake(15)
                        self.screen_flash = 12
                        self.screen_flash_color = (255, 50, 50)
                        self.log_retries += 1
                        self.player_death()
                        self.change_state("playing")
                        
        elif self.state == "question" and self.question_ui["delay"] <= 0:
            for i in range(len(self.question_ui["opts"])):
                if pygame.Rect(SCREEN_WIDTH//2 - 200, 250 + i*80, 400, 60).collidepoint(pos):
                    response_ms = pygame.time.get_ticks() - self.question_ui["start_time"]
                    self.session_response_times.append(response_ms)
                    if response_ms > 8000:
                        self.possible_absence_events += 1 # Attention lapse
                    
                    if i == self.question_ui["correct"]:
                        self.player.emotion = 'happy'
                        self.player.emotion_timer = 60
                        self.log_q_corr += 1
                        self.category_counts[self.question_ui["category"]][1] += 1
                        self.current_consecutive_wrong = 0
                        # First try logic
                        if self.question_ui["attempts"] == 0:
                            self.first_try_count += 1
                            if STAR_SOUND: STAR_SOUND.play()
                            self.save_data["insight_stars"] += 1
                            self.add_exp(10)
                            self.particles.add_confetti(SCREEN_WIDTH//2, 100, 50)
                            self.star_toast_timer = 120
                            self.screen_flash = 8
                            self.screen_flash_color = (255, 215, 0)
                        else:
                            if CHIME_SOUND: CHIME_SOUND.play()
                            
                        self.save()
                        
                        if isinstance(self.active_gate, BossGate):
                            self.active_gate.required -= 1
                            if self.active_gate.required <= 0:
                                self.active_gate.unlocked = True
                                self.change_state("playing")
                                self.complete_stage()
                            else:
                                self.change_state("playing")
                                self.particles.add_burst(self.player.rect.centerx, self.player.rect.centery, CYAN, 30)
                                self.float_texts.append(FloatText(self.active_gate.rect.centerx, self.active_gate.rect.y, f"Boss HP: {self.active_gate.required}", GOLD))
                        else:
                            self.active_gate.unlocked = True
                            self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GRASS_GREEN, 30)
                            self.change_state("playing")
                            self.checkpoint = (self.active_gate.rect.x + 50, self.player.rect.y - 100)
                            if self.active_gate == self.gates[-1]: self.complete_stage()
                    else:
                        self.current_consecutive_wrong += 1
                        if self.current_consecutive_wrong > self.consecutive_wrong_max:
                            self.consecutive_wrong_max = self.current_consecutive_wrong
                            
                        if self.current_consecutive_wrong >= 4:
                            self.change_state("calm_break")
                            self.calm_start_time = pygame.time.get_ticks()
                            self.calm_breaks += 1
                            self.current_consecutive_wrong = 0
                            return
                            
                        self.player.emotion = 'sad'
                        self.player.emotion_timer = 60
                        self.camera.shake(15)
                        self.screen_flash = 12
                        self.screen_flash_color = (255, 50, 50)
                        if WRONG_SOUND: WRONG_SOUND.play()
                        self.log_retries += 1
                        self.question_ui["attempts"] += 1
                        self.question_ui["shake"] = 20
                        self.question_ui["delay"] = 90

    def complete_stage(self):
        self.save_data["total_coins"] += self.coins_collected
        cont = self.current_continent; ctry = self.current_country; stg = self.current_stage
        
        # Unlock logic
        if stg < 2:
            next_stg = stg + 1
            stg_key = f"{cont}-{ctry}"
            if next_stg not in self.save_data["unlocked_stages"].setdefault(stg_key, []):
                self.save_data["unlocked_stages"][stg_key].append(next_stg)
        else:
            num_countries_in_cont = len(WORLDS_DATA[cont])
            if ctry < num_countries_in_cont - 1:
                next_ctry = ctry + 1
                if next_ctry not in self.save_data["unlocked_worlds"].setdefault(str(cont), []):
                    self.save_data["unlocked_worlds"][str(cont)].append(next_ctry)
                    self.save_data["unlocked_stages"][f"{cont}-{next_ctry}"] = [0]
            else:
                next_cont = cont + 1
                if next_cont <= 7 and str(next_cont) not in self.save_data["unlocked_worlds"]:
                    self.save_data["unlocked_worlds"][str(next_cont)] = [0]
                    self.save_data["unlocked_stages"][f"{next_cont}-0"] = [0]
                
        # EXP Award
        self.add_exp(50 + self.current_stage * 20 + self.current_country * 10)
        
        acc = round((self.log_q_corr / max(1, self.log_q_asked)) * 100, 2)
        time_taken = time.time() - getattr(self, "stage_start_time", time.time())
        
        # E4 Adaptive Difficulty Engine
        fail_rate = self.log_retries / max(1, self.log_q_asked)
        avg_rt = sum(self.session_response_times) / max(1, len(self.session_response_times))
        accuracy = self.log_q_corr / max(1, self.log_q_asked)
        
        rt_s = max(0.5, avg_rt / 1000.0)
        perf = (accuracy * 0.5) + ((1.0 / rt_s) * 0.3) + ((1.0 - fail_rate) * 0.2)
        
        diff = self.save_data.get("difficulty_level", 1)
        if perf > 0.75 and diff < 10:
            self.save_data["difficulty_level"] = diff + 1
            self.level_adjust_toast = 180
            self.level_toast_msg = "Level increased to match your performance!"
        elif perf < 0.40 and diff > 1:
            self.save_data["difficulty_level"] = diff - 1
            self.level_adjust_toast = 180
            self.level_toast_msg = "Level reduced to match your performance!"
            
        # E6: Expanded CSV Schema
        q_m, q_mem, q_fact = self.category_counts['math'][0], self.category_counts['memory'][0], self.category_counts['knowledge'][0]
        acc_m = round((self.category_counts['math'][1] / max(1, q_m)) * 100, 2)
        acc_mem = round((self.category_counts['memory'][1] / max(1, q_mem)) * 100, 2)
        acc_fact = round((self.category_counts['knowledge'][1] / max(1, q_fact)) * 100, 2)
        
        min_rt = min(self.session_response_times) if self.session_response_times else 0
        max_rt = max(self.session_response_times) if self.session_response_times else 0
        first_try_pct = round((self.first_try_count / max(1, self.log_q_asked)) * 100, 2)
        
        save_research_data(
            self.session_id, getattr(self, "child_age_group", "7-9"), self.save_data.get("current_session_mood", "neutral"), self.save_data.get("difficulty_level", 1),
            q_m, q_mem, q_fact, acc_m, acc_mem, acc_fact, avg_rt, min_rt, max_rt,
            self.possible_absence_events, self.platform_falls_count, self.bounce_pad_uses,
            self.consecutive_wrong_max, first_try_pct, self.save_data.get("session_number", 1),
            cont, ctry, stg, acc, self.coins_collected, time_taken, self.log_retries, self.log_q_asked,
            self.memory_score, self.reaction_time_ms, self.calm_breaks, self.save_data["history_log"]
        )
        
        self.save_data["history_log"].append({
            "w": cont, "c": ctry, "s": stg, "acc": acc, "coins": self.coins_collected,
            "sess": self.save_data.get("session_number", 1),
            "date": datetime.datetime.now().strftime("%Y-%m-%d"),
            "avg_rt": round(avg_rt / 1000.0, 1),
            "absences": self.possible_absence_events,
            "falls": self.platform_falls_count
        })
        
        # Update missions
        for m_key, m_data in self.save_data["missions"].items():
            if m_data["completed"]: continue
            if m_key == "coins": m_data["progress"] += self.coins_collected
            if m_key == "stars": m_data["progress"] += self.save_data["insight_stars"] # Will be evaluated better in mission UI
            if m_key == "questions": m_data["progress"] += self.log_q_corr
            
            if m_data["progress"] >= m_data["target"]:
                m_data["completed"] = True
                if m_key == "coins": self.save_data["total_coins"] += 100
                elif m_key == "stars": self.save_data["insight_stars"] += 5
                else: self.save_data["total_coins"] += 50; self.save_data["insight_stars"] += 2
        
        self.save()
        self.change_state("stage_summary")
        for _ in range(60):
            self.particles.add(
                random.randint(0, SCREEN_WIDTH), -20,
                random.choice([RED, BLUE, GOLD, GRASS_GREEN, PURPLE, CYAN]),
                random.uniform(-1.5, 1.5), random.uniform(2, 5),
                random.randint(80, 150), random.randint(5,10), 'square')
        self.stage_summary_data = {
            "coins": self.coins_collected,
            "acc": acc,
            "avg_rt": round(avg_rt / 1000.0, 1),
            "math_acc": acc_m,
            "mem_acc": acc_mem,
            "fact_acc": acc_fact
        }

    def gen_chunk(self, x, y, c_type, gap_sz=100):
        c, p, g, s = [], [], [], []
        nx, ny = x, y
        diff = self.save_data.get("difficulty_level", 1)
        gap_sz += min(150, diff * 12)
        move_range = min(250, 100 + (diff * 20))
        
        if c_type == "flat":
            p.append(Platform(x, y, 400, 800))
            for cx in range(x+100, x+300, 100): c.append(Coin(cx, y-60))
            nx = x + 400 + gap_sz
        elif c_type == "steps_up":
            p.append(Platform(x, y, 150, 800)); p.append(Platform(x+200, y-80, 150, 800)); p.append(Platform(x+400, y-160, 200, 800))
            c.extend([Coin(x+250, y-140), Coin(x+450, y-220)])
            nx, ny = x + 600 + gap_sz, y - 160
        elif c_type == "hazard_pit":
            p.extend([Platform(x, y, 200, 800), Platform(x+200, y+100, 300, 20, "spike"), Platform(x+250, y-40, 60, 20), Platform(x+350, y-40, 60, 20), Platform(x+500, y, 200, 800)])
            c.append(Coin(x+280, y-100))
            nx = x + 700 + gap_sz
        elif c_type == "moving_gap":
            p.extend([Platform(x, y, 150, 800), Platform(x+250, y, 100, 20, "moving", move_range), Platform(x+550, y, 200, 800)])
            c.append(Coin(x+300, y-80))
            nx = x + 750 + gap_sz
        elif c_type == "bounce":
            p.extend([Platform(x, y, 100, 800), Platform(x+50, y-10, 50, 20, "bounce_pad"), Platform(x+250, y-150, 300, 800)])
            if random.random()>0.5: c.append(Coin(x+200, y-250))
            nx, ny = x + 550 + gap_sz, y - 150
        elif c_type == "mystery":
            p.append(Platform(x, y, 100, 800))
            p.append(Platform(x + 100, y - 80, 50, 50, "mystery_box"))
            p.append(Platform(x + 200, y, 200, 800))
            nx, ny = x + 400 + gap_sz, y
        return nx, ny, p, c, g, s

    def build_logical_stage(self, world, country, stage):
        self.reset_level_state()
        self.gravity_zones = []
        self.platforms.append(Platform(0, 400, 300, 800))
        self.signs.append(Sign(200, 340, "GO", "Start", GRASS_GREEN))
        cx, cy = 300, 400
        chunks = 10 + (world * 3) + (country * 2) + (stage * 3)
        types = ["flat", "steps_up"]
        if stage > 0 or world > 1: types.append("hazard_pit")
        if world >= 2: types.append("moving_gap")
        if world >= 3 or stage == 2: types.append("bounce")
        gate_intervals = [chunks//3, (chunks*2)//3, chunks-1]
        
        for i in range(chunks):
            gap = 80 + (world * 5) + (stage * 10)
            nx, ny, p, c, g, s = self.gen_chunk(cx, cy, random.choice(types), gap)
            self.platforms.extend(p); self.coins.extend(c); self.gates.extend(g); self.signs.extend(s)
            if world == 7 and i % 2 == 0:
                self.gravity_zones.append(pygame.Rect(nx - gap, 0, gap, SCREEN_HEIGHT))
            
            if i in gate_intervals:
                gx = nx - gap - 100
                if world == 7 and stage == 2 and i == gate_intervals[-1]:
                    self.gates.append(BossGate(gx, ny - 200, 10))
                    self.platforms.append(Platform(gx-50, ny, 300, 800))
                    nx += 200
                else:
                    self.gates.append(Gate(gx, ny - 100, 5))
                    self.platforms.append(Platform(gx-50, ny, 200, 800))
                    nx += 100
            cx, cy = nx, ny
            if cy < 100: cy = 300
            elif cy > 600: cy = 500

    def player_death(self):
        self.screen_flash = 12
        self.screen_flash_color = (255, 50, 50)
        if HIT_SOUND: HIT_SOUND.play()
        self.particles.add_burst(self.player.rect.centerx, self.player.rect.centery, RED, 20)
        self.log_retries += 1
        self.platform_falls_count += 1
        
        self.current_consecutive_wrong += 1
        if self.current_consecutive_wrong >= 4:
            self.change_state("calm_break")
            self.calm_start_time = pygame.time.get_ticks()
            self.calm_breaks += 1
            self.current_consecutive_wrong = 0
            
        self.player.death_anim = 18

    def check_collisions(self):
        if getattr(self.player, 'death_anim', 0) > 0:
            self.player.death_anim -= 1
            if self.player.death_anim <= 0:
                self.player.rect.topleft = self.checkpoint
                self.player.vel_x, self.player.vel_y = 0, 0
            return
            
        self.player.gravity = 1.05
        self.player.jump_power = -15.5
        for z in getattr(self, 'gravity_zones', []):
            if self.player.rect.colliderect(z):
                self.player.gravity = 0.4
                self.player.jump_power = -20

        self.player.vel_y += self.player.gravity
        self.player.vel_y = min(self.player.vel_y, 15)
        self.player.rect.x += self.player.vel_x
        on_slip = False
        
        for p in self.platforms:
            if not p.dead and self.player.rect.colliderect(p.rect):
                if p.type == "spike": return self.player_death()
                if self.player.vel_x > 0: self.player.rect.right = p.rect.left
                elif self.player.vel_x < 0: self.player.rect.left = p.rect.right
                    
        self.player.rect.y += self.player.vel_y
        self.player.on_ground = False
        for p in self.platforms:
            if not p.dead and self.player.rect.colliderect(p.rect):
                if p.type == "spike": return self.player_death()
                if self.player.vel_y > 0:
                    if self.player.vel_y > 8 and p.type != "bounce_pad":
                        impact_force = self.player.vel_y / 15.0
                        for _ in range(int(8 * impact_force)):
                            self.particles.add(self.player.rect.centerx, self.player.rect.bottom, (220,220,220), random.uniform(-4,4)*impact_force, random.uniform(-2,-0.5), 20, 4)
                    self.player.rect.bottom = p.rect.top
                    self.player.vel_y = 0
                    if p.type == "bounce_pad":
                        if BOUNCE_SOUND: BOUNCE_SOUND.play()
                        self.bounce_pad_uses += 1
                        self.player.vel_y = self.player.jump_power * 1.6
                        self.particles.add_burst(self.player.rect.centerx, p.rect.top, (255, 100, 200), 15)
                        if not hasattr(self, "ring_pulses"): self.ring_pulses = []
                        self.ring_pulses.append(RingPulse(p.rect.centerx, p.rect.centery, (255,100,200)))
                    else:
                        self.player.on_ground = True; self.player.squash = 1.3
                        self.player.coyote_timer = 5
                        if p.type == "moving": self.player.rect.x += 2 * p.move_dir
                    if p.type == "slippery": on_slip = True
                    if p.type == "disappearing": p.trigger_disappear()
                elif self.player.vel_y < 0:
                    self.player.rect.top = p.rect.bottom; self.player.vel_y = 0
                    if p.type == "mystery_box":
                        p.type = "empty_box"
                        self.coins_collected += 5
                        self.save_data["total_coins"] += 5
                        if COIN_SOUND: COIN_SOUND.play()
                        self.particles.add_burst(p.rect.centerx, p.rect.top, GOLD, 15)
                        self.float_texts.append(FloatText(p.rect.centerx, p.rect.top, "+5 Coins", GOLD))
                    
        self.player.vel_x *= (0.98 if on_slip else 0.85)
        if abs(self.player.vel_x) < 0.1: self.player.vel_x = 0

        for c in self.coins:
            c.update(self.player, getattr(self, "particles", None))
            if not c.collected and self.player.rect.colliderect(c.rect):
                c.collected = True
                if c.type == "gold":
                    if COIN_SOUND: COIN_SOUND.play()
                    self.coins_collected += 1
                    self.particles.add_burst(c.rect.centerx, c.rect.centery, GOLD, 8)
                    self.float_texts.append(FloatText(c.rect.centerx, c.rect.y, '+1', GOLD))

        for g in self.gates:
            if not g.unlocked and self.player.rect.colliderect(g.rect): self.trigger_question(g)

    def update(self):
        self.frame_count = getattr(self, 'frame_count', 0) + 1
        if self.frame_count % 1800 == 0 and getattr(self, 'save_dirty', False):
            self.force_save()
            
        if getattr(self, 'fade_dir', 0) != 0:
            self.transition_alpha += 15 * self.fade_dir
            if self.transition_alpha >= 255:
                self.transition_alpha = 255
                self.fade_dir = -1
                if self.next_state:
                    self.state = self.next_state
                    if self.next_lobby_ui_state: self.lobby_ui_state = self.next_lobby_ui_state
                    self.next_state = None
                    self.next_lobby_ui_state = None
            elif self.transition_alpha <= 0:
                self.transition_alpha = 0
                self.fade_dir = 0
                
        if getattr(self, 'fade_dir', 0) == 1:
            return # Block logic updates during fade out
            
        if hasattr(self, 'star_toast_timer') and self.star_toast_timer > 0: self.star_toast_timer -= 1
            
        if self.state == "disclaimer": pass
        elif self.state == "lobby":
            if hasattr(self, 'lobby_player') and getattr(self.lobby_player, 'anim_timer', 0) % 3 == 0:
                self.particles.add(random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT + 10, random.choice([CYAN, GOLD, WHITE, PURPLE]), random.uniform(-0.5, 0.5), random.uniform(-1.5, -0.5), random.randint(60, 120), random.randint(2, 5))
            # Dialog logic
            self.dialog_timer -= 1
            if self.dialog_timer <= 0:
                self.current_dialog = random.choice(LOBBY_DIALOGS)
                speak(self.current_dialog)
                self.dialog_fade = 240 # Show text for 4 seconds
                self.dialog_timer = 600 # Wait 10 seconds before next
                
            if self.dialog_fade > 0: self.dialog_fade -= 1
                
            self.lobby_player.vel_y += 0.8; self.lobby_player.rect.y += self.lobby_player.vel_y
            if self.lobby_player.rect.bottom >= SCREEN_HEIGHT//2 + 50:
                self.lobby_player.rect.bottom = SCREEN_HEIGHT//2 + 50
                self.lobby_player.vel_y = 0; self.lobby_player.on_ground = True
            else: self.lobby_player.on_ground = False
            self.particles.update_and_draw(self.screen, 0, 0)
            
        elif self.state == "playing":
            keys = pygame.key.get_pressed()
            if hasattr(self.player, 'jump_buffer') and self.player.jump_buffer > 0:
                if self.player.jump(self.particles): self.player.jump_buffer = 0
                else: self.player.jump_buffer -= 1
            if keys[pygame.K_ESCAPE]: self.change_state("paused")
            accel = 1.2 if self.player.on_ground else 0.65
            if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.player.vel_x -= accel; self.player.facing_right = False
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.player.vel_x += accel; self.player.facing_right = True
            
            # Cap max speed
            self.player.vel_x = max(-self.player.speed, min(self.player.speed, self.player.vel_x))
            if not keys[pygame.K_SPACE] and not keys[pygame.K_UP] and not keys[pygame.K_w]:
                if self.player.vel_y < -5: self.player.vel_y *= 0.82
            if self.player.on_ground and abs(self.player.vel_x) > 3 and random.random() > 0.6:
                self.particles.add(self.player.rect.centerx, self.player.rect.bottom, WHITE, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=4)
                
            if self.player.on_ground and abs(self.player.vel_x) < 0.2 and abs(self.player.vel_y) < 0.2:
                if pygame.time.get_ticks() - self.last_move_time > 15000:
                    self.possible_absence_events += 1
                    self.last_move_time = pygame.time.get_ticks()
            else:
                self.last_move_time = pygame.time.get_ticks()
                
            self.check_collisions()
            for p in self.platforms: p.update()
            if getattr(self.player, 'death_anim', 0) <= 0 and (self.player.dead or self.player.rect.y > 1000):
                self.player_death()
            self.camera.update(self.player.rect)
            for ft in self.float_texts: ft.update()
            self.float_texts = [ft for ft in self.float_texts if ft.life > 0]
            
            # Achievements
            if "ach_10_coins" not in self.save_data["achievements"] and self.save_data["total_coins"] >= 10:
                self.save_data["achievements"].append("ach_10_coins")
                self.float_texts.append(FloatText(self.player.rect.centerx, self.player.rect.top - 50, "Achievement: 10 Coins!", GOLD))
            if "ach_10_questions" not in self.save_data["achievements"] and self.log_q_corr >= 10:
                self.save_data["achievements"].append("ach_10_questions")
                self.float_texts.append(FloatText(self.player.rect.centerx, self.player.rect.top - 80, "Achievement: Smarty Pants!", STAR_COLOR))
            
        elif self.state == "question":
            if self.question_ui["shake"] > 0: self.question_ui["shake"] -= 1
            if self.question_ui["delay"] > 0:
                self.question_ui["delay"] -= 1
                if self.question_ui["delay"] == 0:
                    self.question_ui["start_time"] = pygame.time.get_ticks(); self.player_death(); self.change_state("playing")
            else:
                time_since = pygame.time.get_ticks() - self.question_ui["start_time"]
                if time_since > 12000 and not self.question_ui.get("absence_flag"):
                    self.possible_absence_events += 1
                    self.question_ui["absence_flag"] = True
                    
        elif self.state == "reaction_task":
            if self.reaction_ui["phase"] == "wait":
                if pygame.time.get_ticks() - self.reaction_ui["start_time"] > self.reaction_ui["delay"]:
                    self.reaction_ui["phase"] = "flash"
                    self.reaction_ui["flash_time"] = pygame.time.get_ticks()
            elif self.reaction_ui["phase"] == "flash":
                if pygame.time.get_ticks() - self.reaction_ui["flash_time"] > 3000:
                    # Missed / Possible absence
                    self.possible_absence_events += 1
                    self.change_state("playing")
        
        elif self.state == "memory_task":
            if self.memory_ui["phase"] == "show":
                if pygame.time.get_ticks() - self.memory_ui["start_time"] > 2000:
                    self.memory_ui["phase"] = "recall"
                    self.memory_ui["start_time"] = pygame.time.get_ticks()
                    opts = list(set(self.memory_ui["seq"]))
                    while len(opts) < 5:
                        cand = (random.choice(["★", "●", "■", "▲", "♦"]), random.choice([RED, BLUE, GRASS_GREEN, GOLD, PURPLE]))
                        if cand not in opts: opts.append(cand)
                    random.shuffle(opts)
                    self.memory_ui["options"] = opts
            elif self.memory_ui["phase"] == "done":
                if pygame.time.get_ticks() - self.memory_ui["start_time"] > 1000:
                    self.change_state("playing")
                    
        elif self.state == "calm_break":
            if pygame.time.get_ticks() - self.calm_start_time > 5000:
                self.change_state("playing")
                    
        elif self.state == "generating":
            if not hasattr(self, "gen_timer"): self.gen_timer = 120
            self.gen_timer -= 1
            if self.gen_timer <= 0:
                self.build_logical_stage(self.current_continent, self.current_country, self.current_stage)
                self.change_state("playing")
                del self.gen_timer
                
        elif self.state == "breathing_exercise":
            if pygame.time.get_ticks() - self.breathing_timer > 5000:
                self.change_state("lobby", "levels")

    def draw_lobby(self):
        draw_parallax_bg(self.screen, 0, 1, 0, getattr(self, "clouds", None))
        draw_text_outlined(self.screen, f"Coins: {self.save_data['total_coins']}", FONT_MED, GOLD, BLACK, SCREEN_WIDTH - 150, 30)
        draw_text_outlined(self.screen, f"Stars: {self.save_data['insight_stars']}", FONT_MED, STAR_COLOR, BLACK, SCREEN_WIDTH - 150, 70)
        
        # E12: Streak counter
        streak = self.save_data.get("play_streak", 1)
        streak_text = f"■ {streak} Day Streak!" if streak > 1 else "Play today to build streak!"
        draw_text_outlined(self.screen, streak_text, FONT_MED, ORANGE if streak > 1 else WHITE, BLACK, SCREEN_WIDTH//2, 120)
        if streak > 1 and random.random() > 0.7:
            self.particles.add(SCREEN_WIDTH//2 + random.randint(-60, 60), 130, ORANGE, random.uniform(-0.5, 0.5), -1.5, random.randint(15, 30), size=4, shape="circle")
            
        pygame.draw.rect(self.screen, GRAY, (SCREEN_WIDTH-70, 80, 50, 50), border_radius=10)
        draw_text_outlined(self.screen, "⚙", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH-45, 105)
        
        if self.lobby_ui_state == "base":
            pygame.draw.rect(self.screen, BLUE, (20, 20, 150, 50), border_radius=10); draw_text_outlined(self.screen, "Profile", FONT_MED, WHITE, BLACK, 95, 45)
            pygame.draw.rect(self.screen, PURPLE, (SCREEN_WIDTH//2 - 75, 20, 150, 50), border_radius=10); draw_text_outlined(self.screen, "Missions", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 45)
            pygame.draw.rect(self.screen, ORANGE, (20, SCREEN_HEIGHT - 70, 160, 50), border_radius=10); draw_text_outlined(self.screen, "Inventory", FONT_MED, WHITE, BLACK, 100, SCREEN_HEIGHT-45)
            pygame.draw.rect(self.screen, RED, (20, SCREEN_HEIGHT - 130, 160, 50), border_radius=10); draw_text_outlined(self.screen, "Therapist", FONT_MED, WHITE, BLACK, 100, SCREEN_HEIGHT-105)
            pygame.draw.rect(self.screen, GRASS_GREEN, (SCREEN_WIDTH - 200, SCREEN_HEIGHT - 80, 180, 60), border_radius=15); draw_text_outlined(self.screen, "PLAY", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH - 110, SCREEN_HEIGHT - 50)
            
            # Draw shadow correctly using SRCALPHA
            shadow = pygame.Surface((80, 20), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow, (0, 0, 0, 100), (0, 0, 80, 20))
            self.screen.blit(shadow, (SCREEN_WIDTH//2 - 40, SCREEN_HEIGHT//2 + 30))
            self.lobby_player.draw(self.screen, 0, 0, scale_mod=2.0)
            
            if self.dialog_fade > 0:
                bub_rect = pygame.Rect(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 - 100, 200, 40)
                pygame.draw.rect(self.screen, WHITE, bub_rect, border_radius=10)
                pygame.draw.polygon(self.screen, WHITE, [(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 60), (SCREEN_WIDTH//2-10, SCREEN_HEIGHT//2 - 70), (SCREEN_WIDTH//2+10, SCREEN_HEIGHT//2 - 70)])
                draw_text_outlined(self.screen, self.current_dialog, FONT_SMALL, BLACK, WHITE, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 80)
            
        else:
            pygame.draw.rect(self.screen, RED, (20, 20, 100, 40), border_radius=10); draw_text_outlined(self.screen, "Back", FONT_MED, WHITE, BLACK, 70, 40)
            if self.lobby_ui_state == "profile":
                draw_text_outlined(self.screen, "Player Profile Dashboard", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                
                # Left Panel: Avatar & Level
                pygame.draw.rect(self.screen, (30, 30, 50), (60, 120, 300, 420), border_radius=20)
                pygame.draw.rect(self.screen, BLUE, (60, 120, 300, 420), 4, border_radius=20)
                
                # Big Avatar
                self.lobby_player.draw(self.screen, 290, 30, scale_mod=3.0) 
                
                # Badge Level
                badge_c = GOLD if self.save_data['level'] >= 5 else (GRAY if self.save_data['level'] >= 2 else (205, 127, 50))
                pygame.draw.circle(self.screen, badge_c, (210, 450), 40)
                pygame.draw.circle(self.screen, WHITE, (210, 450), 40, 3)
                draw_text_outlined(self.screen, str(self.save_data['level']), FONT_LARGE, WHITE, BLACK, 210, 450)
                draw_text_outlined(self.screen, "Current Tier", FONT_MED, WHITE, BLACK, 210, 510)
                
                # Right Panel: Stats (Visual Graphs instead of text)
                pygame.draw.rect(self.screen, (20, 20, 40), (390, 120, 500, 420), border_radius=20)
                pygame.draw.rect(self.screen, GOLD, (390, 120, 500, 420), 3, border_radius=20)
                
                # EXP Bar
                needed_exp = self.save_data["level"] * 100
                draw_text_outlined(self.screen, "Experience Points", FONT_MED, WHITE, BLACK, 640, 150)
                pygame.draw.rect(self.screen, GRAY, (420, 180, 440, 30), border_radius=15)
                fill_w = int((self.save_data["exp"] / needed_exp) * 440)
                if fill_w > 0: pygame.draw.rect(self.screen, GRASS_GREEN, (420, 180, fill_w, 30), border_radius=15)
                draw_text_outlined(self.screen, f"{self.save_data['exp']} / {needed_exp} EXP", FONT_SMALL, WHITE, BLACK, 640, 195)
                
                # Mini Visual Graphs
                draw_text_outlined(self.screen, "Performance Stats", FONT_MED, CYAN, BLACK, 640, 250)
                
                # Accuracy Circle Graph
                hist = self.save_data["history_log"]
                avg_acc = sum(h["acc"] for h in hist[-10:]) / len(hist[-10:]) if hist else 0
                acc_c = (255, 100, 100) if avg_acc < 50 else ((255, 255, 100) if avg_acc < 80 else (100, 255, 100))
                pygame.draw.circle(self.screen, DARK_GRAY, (500, 350), 60, 15)
                if avg_acc > 0:
                    rect = pygame.Rect(500-60, 350-60, 120, 120)
                    pygame.draw.arc(self.screen, acc_c, rect, math.pi/2, math.pi/2 + (avg_acc/100)*2*math.pi, 15)
                draw_text_outlined(self.screen, f"{int(avg_acc)}%", FONT_LARGE, WHITE, BLACK, 500, 350)
                draw_text_outlined(self.screen, "Avg Accuracy", FONT_SMALL, WHITE, BLACK, 500, 430)

                # Coins Collected Bar Chart
                draw_text_outlined(self.screen, "Recent Coins", FONT_SMALL, WHITE, BLACK, 750, 300)
                pygame.draw.line(self.screen, WHITE, (650, 410), (850, 410), 2)
                for i, h in enumerate(hist[-5:]):
                    bar_h = min(100, h["coins"])
                    pygame.draw.rect(self.screen, GOLD, (660 + i*40, 410 - bar_h, 20, bar_h))
                    draw_text_outlined(self.screen, str(h["coins"]), FONT_SMALL, WHITE, BLACK, 660 + i*40 + 10, 410 - bar_h - 15)
            
            elif self.lobby_ui_state == "inventory":
                draw_text_outlined(self.screen, "Cosmetic Marketplace", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                
                draw_text_outlined(self.screen, "Coin Treasury", FONT_LARGE, GOLD, BLACK, 210, 100)
                draw_text_outlined(self.screen, "Star Treasury", FONT_LARGE, STAR_COLOR, BLACK, 590, 100)
                
                cur_x = {"coins": 40, "stars": 420}
                y_offsets = {"coins": 150, "stars": 150}
                
                for cat_id in ["colors", "hats", "glasses"]:
                    for k, v in SHOP_ITEMS[cat_id].items():
                        c_type = v["curr"]
                        cx, sy = cur_x[c_type], y_offsets[c_type]
                        c_str = f"Cost: {v['cost']} {v['curr']}"
                        is_own = k in self.save_data["owned_items"]
                        is_eq = k in [self.save_data.get("equipped_color"), self.save_data.get("equipped_hat"), self.save_data.get("equipped_glasses")]
                        
                        card_r = pygame.Rect(cx, sy, 340, 80)
                        
                        # Glassmorphism
                        surf = pygame.Surface((340, 80), pygame.SRCALPHA)
                        base_col = (50, 100, 200, 180) if is_eq else ((60, 150, 60, 180) if is_own else (40, 40, 60, 180))
                        pygame.draw.rect(surf, base_col, (0,0,340,80), border_radius=12)
                        self.screen.blit(surf, card_r.topleft)
                        
                        border_col = WHITE if is_eq else (GRASS_GREEN if is_own else (GOLD if c_type == "coins" else STAR_COLOR))
                        pygame.draw.rect(self.screen, border_col, card_r, 3, border_radius=12)

                        icon_r = pygame.Rect(cx + 10, sy + 10, 60, 60)
                        pygame.draw.rect(self.screen, (15, 20, 35), icon_r, border_radius=8)
                        pygame.draw.rect(self.screen, border_col, icon_r, 2, border_radius=8)
                        
                        if v["type"] == "color": pygame.draw.circle(self.screen, v["val"], icon_r.center, 18)
                        elif v["type"] == "hat": draw_cosmetics(self.screen, icon_r.x+15, icon_r.y+35, 30, 30, 0, 1.5, 0, v["val"], "none", 1.0)
                        elif v["type"] == "glasses": draw_cosmetics(self.screen, icon_r.x+15, icon_r.y+20, 30, 30, 0, 0.8, 0, "none", v["val"], 1.0)

                        draw_text_outlined(self.screen, k.capitalize().replace("_", " "), FONT_MED, WHITE, BLACK, cx + 140, sy + 25, True)
                        
                        btn_r = pygame.Rect(cx+200, sy+40, 120, 30)
                        pygame.draw.rect(self.screen, GRASS_GREEN if is_own else BLUE, btn_r, border_radius=6)
                        draw_text_outlined(self.screen, "EQUIPPED" if is_eq else ("EQUIP" if is_own else c_str), FONT_SMALL, WHITE, BLACK, btn_r.centerx, btn_r.centery)
                        
                        y_offsets[c_type] += 95
            
            elif self.lobby_ui_state == "missions":
                draw_text_outlined(self.screen, "Active Missions", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                
                m_list = [
                    (self.save_data["missions"]["coins"], "Coins Mission", GOLD, 150),
                    (self.save_data["missions"]["stars"], "Stars Mission", STAR_COLOR, 300),
                    (self.save_data["missions"]["questions"], "Questions Mission", EMERALD, 450)
                ]
                
                for m_data, m_title, m_color, y_pos in m_list:
                    panel = pygame.Rect(100, y_pos, 800, 120)
                    pygame.draw.rect(self.screen, (30, 30, 50, 220), panel, border_radius=15)
                    pygame.draw.rect(self.screen, m_color, panel, 3, border_radius=15)
                    
                    draw_text_outlined(self.screen, m_title, FONT_MED, m_color, BLACK, 120, y_pos+10, center=False)
                    desc = f"Target: {m_data['target']} {m_data['type']}"
                    draw_text_outlined(self.screen, desc, FONT_SMALL, WHITE, BLACK, 120, y_pos+50, center=False)
                    
                    # Progress Bar
                    p_rect = pygame.Rect(120, y_pos+80, 500, 20)
                    pygame.draw.rect(self.screen, DARK_GRAY, p_rect, border_radius=10)
                    fill_w = int((min(m_data['progress'], m_data['target']) / m_data['target']) * 500)
                    if fill_w > 0: pygame.draw.rect(self.screen, m_color, (120, y_pos+80, fill_w, 20), border_radius=10)
                    
                    if m_data["completed"]:
                        draw_text_outlined(self.screen, "COMPLETED!", FONT_LARGE, GRASS_GREEN, BLACK, 750, y_pos+60)
                    else:
                        draw_text_outlined(self.screen, f"{m_data['progress']} / {m_data['target']}", FONT_SMALL, WHITE, BLACK, 630, y_pos+80, center=False)
            
            elif self.lobby_ui_state == "levels":
                if getattr(self, "selected_continent", None) is None:
                    draw_text_outlined(self.screen, "Select Continent", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                    for i, (cont_id, cont_info) in enumerate(CONT_DATA.items()):
                        col, row = i % 4, i // 4
                        rect = pygame.Rect(60 + col * 200, 150 + row * 150, 180, 120)
                        unlocked = str(cont_id) in self.save_data["unlocked_worlds"]
                        c_name = cont_info["name"]
                        c_col_bot = cont_info["c_bot"]
                        
                        pygame.draw.rect(self.screen, c_col_bot if unlocked else DARK_GRAY, rect, border_radius=15)
                        pygame.draw.rect(self.screen, WHITE if unlocked else GRAY, rect, 3, border_radius=15)
                        if unlocked:
                            draw_text_outlined(self.screen, c_name, FONT_SMALL, WHITE, BLACK, rect.centerx, rect.centery)
                        else:
                            self.screen.blit(FONT_LARGE.render("🔒", True, BLACK), (rect.centerx - 15, rect.centery - 20))
                            draw_text_outlined(self.screen, c_name, FONT_SMALL, GRAY, BLACK, rect.centerx, rect.bottom - 20)
                elif getattr(self, "selected_country", None) is None:
                    pygame.draw.rect(self.screen, RED, (20, 80, 80, 40), border_radius=10)
                    draw_text_outlined(self.screen, "< Back", FONT_SMALL, WHITE, BLACK, 60, 100)
                    
                    cont_name = CONT_DATA[self.selected_continent]["name"]
                    draw_text_outlined(self.screen, f"{cont_name} - Countries", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                    
                    countries = WORLDS_DATA[self.selected_continent]
                    for i, country in enumerate(countries):
                        col, row = i % 3, i // 3
                        rect = pygame.Rect(100 + col * 250, 180 + row * 150, 220, 100)
                        unlocked = i in self.save_data["unlocked_worlds"][str(self.selected_continent)]
                        
                        pygame.draw.rect(self.screen, country["plat"] if unlocked else DARK_GRAY, rect, border_radius=15)
                        pygame.draw.rect(self.screen, WHITE if unlocked else GRAY, rect, 3, border_radius=15)
                        if unlocked:
                            draw_text_outlined(self.screen, country["name"], FONT_MED, WHITE, BLACK, rect.centerx, rect.centery)
                        else:
                            self.screen.blit(FONT_LARGE.render("🔒", True, BLACK), (rect.centerx - 15, rect.centery - 20))
                else:
                    pygame.draw.rect(self.screen, RED, (20, 80, 80, 40), border_radius=10)
                    draw_text_outlined(self.screen, "< Back", FONT_SMALL, WHITE, BLACK, 60, 100)
                    
                    country_data = WORLDS_DATA[self.selected_continent][self.selected_country]
                    draw_text_outlined(self.screen, f"{country_data['name']} Stages", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                    
                    cities = country_data.get("cities", ["Bronze", "Silver", "Gold"])
                    for s in [0, 1, 2]:
                        rect = pygame.Rect(150 + s * 220, 250, 200, 250)
                        k = f"{self.selected_continent}-{self.selected_country}"
                        unlocked = s in self.save_data["unlocked_stages"].get(k, [])
                        col = [WOOD, (180,180,180), GOLD][s] if unlocked else DARK_GRAY
                        
                        pygame.draw.rect(self.screen, col, rect, border_radius=15)
                        pygame.draw.rect(self.screen, WHITE if unlocked else GRAY, rect, 3, border_radius=15)
                        if unlocked:
                            draw_text_outlined(self.screen, ["Bronze", "Silver", "Gold"][s], FONT_LARGE, WHITE, BLACK, rect.centerx, rect.y + 60)
                            draw_text_outlined(self.screen, cities[s], FONT_MED, (255, 255, 200), BLACK, rect.centerx, rect.bottom - 60)
                        else:
                            self.screen.blit(FONT_LARGE.render("🔒", True, BLACK), (rect.centerx - 15, rect.centery - 20))

            elif self.lobby_ui_state == "settings":
                draw_text_outlined(self.screen, "Settings", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 50)
                draw_text_outlined(self.screen, "Music Vol:", FONT_MED, WHITE, BLACK, 150, 210, False)
                pygame.draw.rect(self.screen, GRAY, (300, 200, 200, 20))
                pygame.draw.rect(self.screen, BLUE, (300, 200, int(200*self.save_data["vol_music"]), 20))
                draw_text_outlined(self.screen, "SFX Vol:", FONT_MED, WHITE, BLACK, 150, 310, False)
                pygame.draw.rect(self.screen, GRAY, (300, 300, 200, 20))
                pygame.draw.rect(self.screen, BLUE, (300, 300, int(200*self.save_data["vol_sfx"]), 20))

    def draw(self):
        m_x, m_y = pygame.mouse.get_pos()
        
        if self.state == "disclaimer":
            self.screen.fill(BLACK)
            draw_text_outlined(self.screen, "MEDICAL DISCLAIMER", FONT_LARGE, RED, BLACK, SCREEN_WIDTH//2, 100)
            draw_text_outlined(self.screen, "This game is a therapeutic tool but does NOT replace professional medical advice.", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 200, True)
            draw_text_outlined(self.screen, "Consult your physician for any health concerns.", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 260, True)
            pygame.draw.rect(self.screen, BLUE, (SCREEN_WIDTH//2 - 100, 400, 200, 60), border_radius=10)
            draw_text_outlined(self.screen, "I Understand", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 430)
            pygame.draw.rect(self.screen, DARK_GRAY, (SCREEN_WIDTH - 60, SCREEN_HEIGHT - 60, 50, 50), border_radius=10)
            draw_text_outlined(self.screen, "T", FONT_MED, WHITE, BLACK, SCREEN_WIDTH - 35, SCREEN_HEIGHT - 35)
            
        elif self.state == "daily_chest":
            self.draw_lobby()
            dark = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dark.fill((0,0,0, 180))
            self.screen.blit(dark, (0,0))
            draw_text_outlined(self.screen, "Daily Bonus!", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 200)
            chest_r = pygame.Rect(SCREEN_WIDTH//2 - 50, 280, 100, 100)
            pygame.draw.rect(self.screen, (150, 80, 20), chest_r, border_radius=10)
            pygame.draw.rect(self.screen, GOLD, (SCREEN_WIDTH//2 - 60, 320, 120, 20))
            pygame.draw.rect(self.screen, (200, 200, 200), (SCREEN_WIDTH//2 - 15, 315, 30, 30))
            draw_text_outlined(self.screen, "+50 Coins", FONT_MED, GOLD, BLACK, SCREEN_WIDTH//2, 420)
            draw_text_outlined(self.screen, "Click anywhere to collect", FONT_SMALL, WHITE, BLACK, SCREEN_WIDTH//2, 470)
            
        elif self.state == "lobby":
            if hasattr(self, 'lobby_player') and getattr(self.lobby_player, 'anim_timer', 0) % 3 == 0:
                self.particles.add(random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT + 10, random.choice([CYAN, GOLD, WHITE, PURPLE]), random.uniform(-0.5, 0.5), random.uniform(-1.5, -0.5), random.randint(60, 120), random.randint(2, 5))
            self.draw_lobby()
        elif self.state == "generating":
            self.screen.fill(NIGHT_SKY)
            draw_text_outlined(self.screen, "Generating your adventure...", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 40)
            words = ["Calibrating Physics...", "Planting Trees...", "Polishing Coins...", "Feeding the Penguins..."]
            msg = words[int(pygame.time.get_ticks() / 500) % len(words)]
            draw_text_outlined(self.screen, msg, FONT_MED, SKY_BLUE, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 40)
            pygame.draw.arc(self.screen, GOLD, (SCREEN_WIDTH//2 - 25, SCREEN_HEIGHT//2 + 80, 50, 50), 0, (pygame.time.get_ticks()%1000)/1000 * math.pi * 2, 5)
        else:
            draw_parallax_bg(self.screen, self.camera.x, self.current_continent, self.current_country, getattr(self, "clouds", None))
            cx, cy = int(self.camera.x), int(self.camera.y)
            for s in self.signs: s.draw(self.screen, cx, cy)
            for g in self.gates: g.draw(self.screen, cx, cy)
            for p in self.platforms:
                if -200 < (p.rect.x - cx) < SCREEN_WIDTH + 200:
                    p.draw(self.screen, cx, cy, (self.current_continent, self.current_country))
            for z in getattr(self, 'gravity_zones', []):
                if -200 < (z.x - cx) < SCREEN_WIDTH + 200:
                    zs = pygame.Surface((z.w, z.h), pygame.SRCALPHA)
                    zs.fill((100, 200, 255, 40))
                    self.screen.blit(zs, (z.x - cx, z.y - cy))
            for c in self.coins: c.draw(self.screen, cx, cy)
            self.player.draw(self.screen, cx, cy)
            
            # Add magnet ring
            magnet_active = False
            for c in self.coins:
                if not c.collected and c.type == "gold":
                    dist = math.hypot(c.rect.centerx - self.player.rect.centerx, c.rect.centery - self.player.rect.centery)
                    if 0 < dist < 120:
                        magnet_active = True
                        break
            if magnet_active:
                ring_surf = pygame.Surface((240, 240), pygame.SRCALPHA)
                t = pygame.time.get_ticks() * 0.1
                for i in range(12):
                    a = math.radians(i * 30 + t)
                    pygame.draw.circle(ring_surf, (255, 215, 0, 150), (120 + math.cos(a)*115, 120 + math.sin(a)*115), 4)
                self.screen.blit(ring_surf, (self.player.rect.centerx - cx - 120, self.player.rect.centery - cy - 120))
                
            self.particles.update_and_draw(self.screen, cx, cy)
            for ft in getattr(self, 'float_texts', []): ft.draw(self.screen, FONT_MED, cx, cy)
            
            if hasattr(self, 'vignette'): self.screen.blit(self.vignette, (0,0))
            
            if hasattr(self, 'vignette'): self.screen.blit(self.vignette, (0,0))
            # HUD Top
            if getattr(self, 'coin_pop', 0) > 0: self.coin_pop -= 1
            pop_scale = 1.0 + (getattr(self, 'coin_pop', 0) / 30.0)
            pygame.draw.circle(self.screen, GOLD, (35, 35), int(15 * pop_scale))
            pygame.draw.circle(self.screen, WHITE, (35, 35), int(15 * pop_scale), 2)
            coin_font = pygame.font.SysFont("Arial", int(28 * pop_scale), bold=True)
            draw_text_outlined(self.screen, str(self.coins_collected), coin_font, WHITE, BLACK, 60, 35 - int(14 * pop_scale), False)
            sr = round((self.log_q_corr / self.log_q_asked) * 100) if self.log_q_asked > 0 else 0
            hud_txt = f"Questions: {self.log_q_asked}  |  Fails: {self.log_retries}  |  Success Rate: {sr}%"
            draw_text_outlined(self.screen, hud_txt, FONT_SMALL, (200,255,200), BLACK, SCREEN_WIDTH//2, 25)
            
            # In-game Pause Button
            pause_r = pygame.Rect(SCREEN_WIDTH - 60, 10, 50, 50)
            pygame.draw.rect(self.screen, DARK_GRAY, pause_r, border_radius=10)
            pygame.draw.rect(self.screen, WHITE, (SCREEN_WIDTH - 45, 25, 8, 20)); pygame.draw.rect(self.screen, WHITE, (SCREEN_WIDTH - 30, 25, 8, 20))
            
            if hasattr(self, 'star_toast_timer') and self.star_toast_timer > 0:
                y_off = 100 - self.star_toast_timer
                draw_text_outlined(self.screen, "+1 INSIGHT STAR!", FONT_LARGE, STAR_COLOR, BLACK, SCREEN_WIDTH//2, 100 - y_off)

            if self.state == "paused":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0,0,0,180)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "PAUSED", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 100)
                pygame.draw.rect(self.screen, BLUE, (SCREEN_WIDTH//2 - 100, 200, 200, 50), border_radius=10); draw_text_outlined(self.screen, "Resume", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 225)
                pygame.draw.rect(self.screen, RED, (SCREEN_WIDTH//2 - 100, 300, 200, 50), border_radius=10); draw_text_outlined(self.screen, "Exit to Lobby", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 325)
                
            elif self.state == "question":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0,0,0,180)); self.screen.blit(overlay, (0,0))
                sx = math.sin(self.question_ui["shake"]) * 5
                panel = pygame.Rect(SCREEN_WIDTH//2 - 250 + sx, 100, 500, 450)
                pygame.draw.rect(self.screen, RED if self.question_ui["delay"] > 0 else WHITE, panel, border_radius=15)
                pygame.draw.rect(self.screen, BLACK, panel, 4, border_radius=15)
                c_txt = WHITE if self.question_ui["delay"] > 0 else BLACK
                draw_text_outlined(self.screen, self.question_ui["q"], FONT_MED, c_txt, GRAY, SCREEN_WIDTH//2 + sx, 180, True)
                for i, opt in enumerate(self.question_ui["opts"]):
                    r = pygame.Rect(SCREEN_WIDTH//2 - 200 + sx, 250 + i*80, 400, 60)
                    hov = r.collidepoint(pygame.mouse.get_pos()) and self.question_ui["delay"] == 0
                    pygame.draw.rect(self.screen, (200, 230, 255) if hov else GRAY, r, border_radius=10)
                    draw_text_outlined(self.screen, opt, FONT_MED, BLACK, GRAY, r.centerx, r.centery, True)
                    
                if self.question_ui.get("absence_flag"):
                    draw_text_outlined(self.screen, "Still there? Take your time!", FONT_SMALL, BLUE, WHITE, SCREEN_WIDTH//2 + sx, 520, True)
                    
                if self.question_ui["delay"] > 0: draw_text_outlined(self.screen, "Processing memory...", FONT_SMALL, WHITE, BLACK, SCREEN_WIDTH//2 + sx, 480, True)
                
            elif self.state == "therapist_login":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((30, 40, 50)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "Therapist Access", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 100)
                draw_text_outlined(self.screen, "Enter PIN:", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 160)
                
                display_pin = "*" * len(getattr(self, 'therapist_pin_input', ''))
                draw_text_outlined(self.screen, display_pin if display_pin else "----", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 200)
                
                for i in range(1, 10):
                    row = (i-1) // 3
                    col = (i-1) % 3
                    bx = SCREEN_WIDTH//2 - 120 + col*80
                    by = 250 + row*80
                    hov = pygame.Rect(bx, by, 70, 70).collidepoint(m_x, m_y)
                    pygame.draw.rect(self.screen, BLUE if hov else GRAY, (bx, by, 70, 70), border_radius=10)
                    draw_text_outlined(self.screen, str(i), FONT_LARGE, WHITE, BLACK, bx+35, by+35)
                
                pygame.draw.rect(self.screen, RED, (20, 20, 100, 40), border_radius=10)
                draw_text_outlined(self.screen, "Back", FONT_SMALL, WHITE, BLACK, 70, 40)

            elif self.state == "therapist_dashboard":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((20, 25, 35)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "Longitudinal Dashboard", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 50)
                
                pygame.draw.rect(self.screen, RED, (20, 20, 100, 40), border_radius=10)
                draw_text_outlined(self.screen, "Back", FONT_SMALL, WHITE, BLACK, 70, 40)
                
                pygame.draw.rect(self.screen, GRASS_GREEN, (SCREEN_WIDTH - 200, 20, 180, 50), border_radius=10)
                draw_text_outlined(self.screen, "Export Data", FONT_MED, WHITE, BLACK, SCREEN_WIDTH - 110, 45)
                if hasattr(self, 'report_saved_toast') and self.report_saved_toast > 0:
                    draw_text_outlined(self.screen, "Saved to therapist_report.txt!", FONT_SMALL, GRASS_GREEN, BLACK, SCREEN_WIDTH - 110, 85)
                    self.report_saved_toast -= 1
                
                hist = self.save_data.get("history_log", [])
                total_sess = len(hist)
                avg_acc = sum([h.get("acc",0) for h in hist]) / total_sess if total_sess > 0 else 0
                tot_abs = sum([h.get("absences",0) for h in hist])
                
                draw_text_outlined(self.screen, f"Total Sessions: {total_sess} | Avg Acc: {avg_acc:.1f}% | Total Absences: {tot_abs}", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 100)
                
                draw_text_outlined(self.screen, "Accuracy Trend (Last 10)", FONT_MED, SKY_BLUE, BLACK, 200, 150)
                last_10 = hist[-10:]
                if len(last_10) > 1:
                    points = []
                    for i, h in enumerate(last_10):
                        px = 50 + i * (300 / (len(last_10)-1))
                        py = 350 - (h.get("acc", 0) * 1.5)
                        points.append((px, py))
                        color = RED if h.get("acc", 0) < 40 or h.get("absences", 0) > 0 else GOLD
                        pygame.draw.circle(self.screen, color, (int(px), int(py)), 5)
                    pygame.draw.lines(self.screen, WHITE, False, points, 2)
                else:
                    draw_text_outlined(self.screen, "Not enough data.", FONT_SMALL, GRAY, BLACK, 200, 250)
                    
                draw_text_outlined(self.screen, "Avg Response Time (s)", FONT_MED, ORANGE, BLACK, 600, 150)
                for i, h in enumerate(last_10):
                    rt = h.get("avg_rt", 0)
                    bx = 450 + i * 35
                    bh = min(200, rt * 10)
                    by = 350 - bh
                    pygame.draw.rect(self.screen, ORANGE, (bx, by, 25, bh))
                    draw_text_outlined(self.screen, f"{rt:.1f}", FONT_SMALL, WHITE, BLACK, bx+12, by-10)

            elif self.state == "mood_check":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0,0,0,200)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "How are you feeling?", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 150)
                moods = [("Happy", GRASS_GREEN), ("Neutral", GOLD), ("Tired", BLUE)]
                for i, (m_label, c) in enumerate(moods):
                    mx, my = SCREEN_WIDTH//2 - 250 + i*180, SCREEN_HEIGHT//2 - 50
                    hov = pygame.Rect(mx, my, 140, 140).collidepoint(m_x, m_y)
                    pygame.draw.circle(self.screen, WHITE if hov else c, (mx+70, my+70), 70)
                    draw_text_outlined(self.screen, m_label, FONT_MED, BLACK, c, mx+70, my+70)
            
            elif self.state == "breathing_exercise":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((20, 20, 40)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "Let's take a deep breath...", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, 100)
                phase = (pygame.time.get_ticks() - self.breathing_timer) / 2500 * math.pi
                radius = 50 + math.sin(phase) * 50
                if radius < 0: radius = 0
                pygame.draw.circle(self.screen, CYAN, (SCREEN_WIDTH//2, SCREEN_HEIGHT//2), int(radius))
                txt = "Breathe in..." if math.cos(phase) > 0 else "Breathe out..."
                draw_text_outlined(self.screen, txt, FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT - 100)

            elif self.state == "reaction_task":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill(BLACK)
                self.screen.blit(overlay, (0, 0))
                if self.reaction_ui["phase"] == "flash":
                    pulse = math.sin((pygame.time.get_ticks() - self.reaction_ui["flash_time"]) / 100) * 20
                    pygame.draw.circle(self.screen, (255, 255, 200), (SCREEN_WIDTH//2, SCREEN_HEIGHT//2), int(100 + pulse))
                    draw_text_outlined(self.screen, "PRESS SPACE!", FONT_LARGE, BLACK, WHITE, SCREEN_WIDTH//2, SCREEN_HEIGHT//2)
                    
            elif self.state == "memory_task":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((20, 20, 20))
                self.screen.blit(overlay, (0, 0))
                draw_text_outlined(self.screen, "Memory Task", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 80)
                
                if self.memory_ui["phase"] == "show":
                    draw_text_outlined(self.screen, "Remember the sequence!", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 140)
                    seq = self.memory_ui["seq"]
                    start_x = SCREEN_WIDTH//2 - (len(seq) * 100) // 2 + 50
                    time_since_start = pygame.time.get_ticks() - self.memory_ui.get("start_time", 0)
                    reveal_idx = min(len(seq), (time_since_start // 300))
                    for i in range(reveal_idx + 1):
                        if i >= len(seq): continue
                        scale = min(1.0, max(0.0, (time_since_start - i*300) / 200))
                        if scale > 0:
                            r = int(40 * scale)
                            col = seq[i][1]
                            sym = seq[i][0]
                            pygame.draw.circle(self.screen, col, (start_x + i*100, SCREEN_HEIGHT//2), r)
                            if scale > 0.5:
                                draw_text_outlined(self.screen, sym, FONT_SYMBOL, BLACK, col, start_x + i*100, SCREEN_HEIGHT//2)
                        
                elif self.memory_ui["phase"] == "recall":
                    draw_text_outlined(self.screen, "Click the shapes in the exact order!", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 140)
                    
                    # Draw empty slots
                    seq_len = len(self.memory_ui["seq"])
                    start_x = SCREEN_WIDTH//2 - (seq_len * 100) // 2 + 50
                    for i in range(seq_len):
                        color = GRAY if i >= self.memory_ui["recall_idx"] else GRASS_GREEN
                        pygame.draw.circle(self.screen, color, (start_x + i*100, 250), 30)
                        
                    # Draw options
                    opts = self.memory_ui["options"]
                    opt_start_x = SCREEN_WIDTH//2 - (len(opts) * 120) // 2 + 60
                    for i, (sym, col) in enumerate(opts):
                        mx, my = opt_start_x + i*120, SCREEN_HEIGHT - 150
                        hov = pygame.Rect(mx-50, my-50, 100, 100).collidepoint(m_x, m_y)
                        pygame.draw.circle(self.screen, WHITE if hov else col, (mx, my), 50)
                        draw_text_outlined(self.screen, sym, FONT_SYMBOL, BLACK, col, mx, my)
                        
                elif self.memory_ui["phase"] == "done":
                    msg = "Perfect Memory!" if self.memory_ui["correct_positions"] == len(self.memory_ui["seq"]) else "Good Try!"
                    draw_text_outlined(self.screen, msg, FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2)
                    
            elif self.state == "calm_break":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((10, 15, 30))
                self.screen.blit(overlay, (0, 0))
                
                phase = (pygame.time.get_ticks() - self.calm_start_time) / 2500 * math.pi
                radius = 100 + math.sin(phase) * 80
                s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                pygame.draw.circle(s, (100, 200, 255, 100), (SCREEN_WIDTH//2, SCREEN_HEIGHT//2), int(radius))
                self.screen.blit(s, (0, 0))
                
                draw_text_outlined(self.screen, "Take a deep breath.", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50)
                draw_text_outlined(self.screen, "You're doing great. Try again when ready.", FONT_MED, SKY_BLUE, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50)

            elif self.state == "stage_summary":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                overlay.fill((30, 30, 50)); self.screen.blit(overlay, (0,0))
                draw_text_outlined(self.screen, "Stage Complete!", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 80)
                
                d = self.stage_summary_data
                for i in range(3):
                    col = GOLD if i < d.get('stars', 1) else DARK_GRAY
                    pygame.draw.circle(self.screen, col, (SCREEN_WIDTH//2 - 60 + i*60, 140), 25)
                    pygame.draw.circle(self.screen, WHITE, (SCREEN_WIDTH//2 - 60 + i*60, 140), 25, 3)
                    if col == GOLD and (pygame.time.get_ticks()//200) % 3 == i:
                        self.particles.add(SCREEN_WIDTH//2 - 60 + i*60 + random.randint(-10,10), 140 + random.randint(-10,10), WHITE, random.uniform(-0.5,0.5), random.uniform(-0.5,0.5), 10, 2)
                        
                draw_text_outlined(self.screen, f"Avg Focus Time: {d['avg_rt']}s", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 190)
                draw_text_outlined(self.screen, f"Overall Accuracy: {d['acc']}%", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 210)
                
                # Dynamic Performance Tips (E7)
                tip = ""
                if float(d['avg_rt']) > 7.0: tip = "Try to focus faster next time!"
                elif float(d['acc']) < 50: tip = "Review the questions you missed!"
                elif self.current_consecutive_wrong > 5: tip = "The platforms are tough! Keep practicing!"
                elif float(d['acc']) == 100: tip = "Amazing focus! You're getting stronger!"
                else: tip = "Great job! Keep it up!"
                draw_text_outlined(self.screen, tip, FONT_MED, GOLD, BLACK, SCREEN_WIDTH//2, 260)
                
                # History Bar Chart (last 3 sessions)
                draw_text_outlined(self.screen, "Accuracy Trend (Last 3):", FONT_SMALL, WHITE, BLACK, SCREEN_WIDTH//2, 330)
                hist = self.save_data.get("history_log", [])[-3:]
                for i, h in enumerate(hist):
                    h_acc = h.get("acc", 0)
                    bx = SCREEN_WIDTH//2 - 100 + i*70
                    by = 480 - int(h_acc)
                    pygame.draw.rect(self.screen, SKY_BLUE, (bx, by, 40, int(h_acc)))
                    draw_text_outlined(self.screen, f"{h_acc}%", FONT_SMALL, WHITE, BLACK, bx+20, by-15)
                
                if hasattr(self, 'report_saved_toast') and self.report_saved_toast > 0:
                    draw_text_outlined(self.screen, "Report Saved to parent_report.txt!", FONT_MED, GRASS_GREEN, BLACK, SCREEN_WIDTH//2, SCREEN_HEIGHT - 180)
                    self.report_saved_toast -= 1
                    
                self.particles.update_and_draw(self.screen, 0, 0)
                
                btn_r = pygame.Rect(SCREEN_WIDTH//2 - 210, SCREEN_HEIGHT - 100, 200, 60)
                pygame.draw.rect(self.screen, GRASS_GREEN, btn_r, border_radius=10)
                draw_text_outlined(self.screen, "Continue", FONT_MED, WHITE, BLACK, btn_r.centerx, btn_r.centery)
                
                btn_r2 = pygame.Rect(SCREEN_WIDTH//2 + 10, SCREEN_HEIGHT - 100, 200, 60)
                pygame.draw.rect(self.screen, BLUE, btn_r2, border_radius=10)
                draw_text_outlined(self.screen, "Share with Parent", FONT_MED, WHITE, BLACK, btn_r2.centerx, btn_r2.centery)

        if getattr(self, 'screen_flash', 0) > 0:
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            alpha = int(180 * (self.screen_flash / 12))
            flash_surf.fill((*self.screen_flash_color, alpha))
            self.screen.blit(flash_surf, (0,0))
            self.screen_flash -= 2

        # Draw Global Custom Cursor Over Everything
        cursor_poly = [(m_x, m_y), (m_x+15, m_y+5), (m_x+5, m_y+15)]
        pygame.draw.polygon(self.screen, WHITE, cursor_poly)
        pygame.draw.polygon(self.screen, BLACK, cursor_poly, 2)
        if getattr(self, 'transition_alpha', 0) > 0:
            self.transition_surf.set_alpha(self.transition_alpha)
            self.screen.blit(self.transition_surf, (0,0))
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                        if self.state == "lobby" and self.lobby_ui_state == "base": self.lobby_player.jump(self.particles, False)
                        elif self.state == "playing":
                            self.player.jump_buffer = 5
                        elif self.state == "reaction_task" and self.reaction_ui["phase"] == "flash":
                            rt = pygame.time.get_ticks() - self.reaction_ui["flash_time"]
                            self.reaction_time_ms = rt
                            if rt < 500:
                                self.save_data["insight_stars"] += 1
                                if STAR_SOUND: STAR_SOUND.play()
                            self.change_state("playing")
                        elif self.state == "calm_break":
                            self.change_state("playing")
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: self.process_click(event.pos)
            self.update(); self.draw(); self.clock.tick(FPS)
        self.force_save(); pygame.quit(); sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()