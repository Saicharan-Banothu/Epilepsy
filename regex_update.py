import re

with open("game.py", "r", encoding="utf-8") as f:
    code = f.read()

# Normalize newlines
code = code.replace('\r\n', '\n')

def replace_regex(pattern, repl, text, flags=0):
    new_text, count = re.subn(pattern, repl, text, flags=flags)
    if count == 0:
        print(f"FAILED to match: {pattern[:50]}...")
    return new_text

# 1. ADD REWARD SOUND
pattern_sounds = r'generate_tone\("bounce\.wav", 400\.0, 0\.4, wave_type="sine", freq_end=1200\.0\)'
repl_sounds = '''generate_tone("bounce.wav", 400.0, 0.4, wave_type="sine", freq_end=1200.0)\ngenerate_tone("reward.wav", 400.0, 0.4, wave_type="sine", freq_end=800.0)\ngenerate_tone("fanfare.wav", 500.0, 1.0, wave_type="square", freq_end=1000.0)'''
code = replace_regex(pattern_sounds, repl_sounds, code)

pattern_load1 = r'BOUNCE_SOUND = pygame\.mixer\.Sound\("bounce\.wav"\)'
repl_load1 = '''BOUNCE_SOUND = pygame.mixer.Sound("bounce.wav")\n    REWARD_SOUND = pygame.mixer.Sound("reward.wav")\n    FANFARE_SOUND = pygame.mixer.Sound("fanfare.wav")'''
code = replace_regex(pattern_load1, repl_load1, code)

pattern_load2 = r'CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = None'
repl_load2 = '''CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = REWARD_SOUND = FANFARE_SOUND = None'''
code = replace_regex(pattern_load2, repl_load2, code)

# 2. UPDATE PLAYER CLASS
pattern_p_init = r'(self\.color = \(50, 220, 120\)[^\n]*\n\s*self\.anim_timer = 0\n\s*self\.dead = False)'
repl_p_init = r'''\1
        self.aura = False
        self.trail = False
        self.aura_color = GOLD
        
    def apply_cosmetic(self, cosmetic_id):
        self.aura = False
        self.trail = False
        if cosmetic_id == "default":
            self.color = (50, 220, 120)
        elif cosmetic_id == "ruby":
            self.color = (220, 50, 80)
        elif cosmetic_id == "sapphire":
            self.color = (50, 100, 255)
        elif cosmetic_id == "golden_aura":
            self.color = GOLD
            self.aura = True
        elif cosmetic_id == "rainbow_dash":
            self.color = (200, 200, 250)
            self.trail = True'''
code = replace_regex(pattern_p_init, repl_p_init, code)

pattern_p_draw = r'(# Main body \(blob\)\n\s*)(pygame\.draw\.rect\(surface, self\.color, \(rx - wobble/2, ry \+ bop, w \+ abs\(wobble\), h - bop\), border_radius=20\))'
repl_p_draw = r'''\1if self.aura:
            pygame.draw.rect(surface, self.aura_color, (rx - wobble/2 - 4, ry + bop - 4, w + abs(wobble) + 8, h - bop + 8), border_radius=22)
            pygame.draw.rect(surface, (255, 255, 200), (rx - wobble/2 - 2, ry + bop - 2, w + abs(wobble) + 4, h - bop + 4), border_radius=21)
        \2'''
code = replace_regex(pattern_p_draw, repl_p_draw, code)

# 3. GAME STATE
pattern_g_init = r'(# Game State\n\s*self\.state = "game_manual"\n\s*self\.session_data = \[\])'
repl_g_init = r'''# Game State
        self.session_data = []
        self.load_save_data()
        self.state = "lobby"
        self.store_items = [
            {"id": "default", "name": "Classic Slime", "price": 0, "color": (50, 220, 120)},
            {"id": "ruby", "name": "Ruby Red", "price": 50, "color": (220, 50, 80)},
            {"id": "sapphire", "name": "Sapphire Blue", "price": 100, "color": (50, 100, 255)},
            {"id": "golden_aura", "name": "Golden Aura", "price": 300, "color": GOLD},
            {"id": "rainbow_dash", "name": "Rainbow Trail", "price": 500, "color": (200, 200, 250)}
        ]
        self.transition_timer = 0
        self.feedback_particles = []
        
    def load_save_data(self):
        import traceback
        self.save_file = "save_data.json"
        if os.path.exists(self.save_file):
            try:
                import json
                with open(self.save_file, "r") as f:
                    data = json.load(f)
                    self.total_coins = data.get("total_coins", 0)
                    self.unlocked_levels = data.get("unlocked_levels", [0, 1])
                    self.owned_items = data.get("owned_items", ["default"])
                    self.equipped_item = data.get("equipped_item", "default")
            except Exception as e:
                print("Failed to load save", e)
                self.setup_default_save()
        else:
            self.setup_default_save()
            
    def setup_default_save(self):
        self.total_coins = 0
        self.unlocked_levels = [0, 1]
        self.owned_items = ["default"]
        self.equipped_item = "default"
        self.save_game()
        
    def save_game(self):
        import json
        data = {
            "total_coins": self.total_coins,
            "unlocked_levels": self.unlocked_levels,
            "owned_items": self.owned_items,
            "equipped_item": self.equipped_item
        }
        with open(self.save_file, "w") as f:
            json.dump(data, f)'''
code = replace_regex(pattern_g_init, repl_g_init, code)

pattern_reset = r'(self\.player = Player\(\*self\.checkpoint\))'
repl_reset = r'\1\n        if hasattr(self, "equipped_item"):\n            self.player.apply_cosmetic(self.equipped_item)'
code = replace_regex(pattern_reset, repl_reset, code)

pattern_complete = r'(self\.state = "level_complete"\n\s*self\.transition_timer = 180)'
repl_complete = r'''\1
                            next_lvl = self.current_level + 1
                            if next_lvl not in self.unlocked_levels and next_lvl <= 3:
                                self.unlocked_levels.append(next_lvl)
                            self.total_coins += self.coins_collected
                            self.save_game()'''
code = replace_regex(pattern_complete, repl_complete, code)

pattern_correct = r'(self\.checkpoint = \(self\.active_gate\.rect\.x \+ 50, self\.player\.rect\.y - 100\))'
repl_correct = r'''\1
                        if FANFARE_SOUND: FANFARE_SOUND.play()
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GOLD, 50)
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, CYAN, 50)
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, PURPLE, 50)
                        self.total_coins += 15
                        self.save_game()
                        self.feedback_particles.append({"text": "+15 BONUS COINS!", "x": self.active_gate.rect.centerx, "y": self.active_gate.rect.centery, "life": 120})
                        self.feedback_particles.append({"text": "AWESOME!", "x": self.active_gate.rect.centerx, "y": self.active_gate.rect.centery - 40, "life": 120})'''
code = replace_regex(pattern_correct, repl_correct, code)

pattern_mouse = r'(def process_mouse_click\(self, pos\):\n\s*)(if self\.state == "question" and self\.question_ui\["delay"\] <= 0:)'
repl_mouse = r'''\1if self.state == "lobby":
            if pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 120, 200, 80).collidepoint(pos):
                self.state = "level_select"
            elif pygame.Rect(50, SCREEN_HEIGHT - 120, 200, 80).collidepoint(pos):
                self.state = "store"
        elif self.state == "level_select":
            if pygame.Rect(20, 20, 120, 50).collidepoint(pos):
                self.state = "lobby"
            for idx in range(4):
                locked = idx not in self.unlocked_levels
                rx = SCREEN_WIDTH//2 - 200
                ry = 150 + idx * 80
                if pygame.Rect(rx, ry, 400, 60).collidepoint(pos) and not locked:
                    self.build_level(idx)
                    self.state = "playing"
                    if self.timer_active:
                        self.time_left = 300
                    break
        elif self.state == "store":
            if pygame.Rect(20, 20, 120, 50).collidepoint(pos):
                self.state = "lobby"
            start_y = 150
            for i, item in enumerate(self.store_items):
                r = pygame.Rect(300, start_y + i*70, 450, 60)
                if r.collidepoint(pos):
                    if item["id"] in self.owned_items:
                        self.equipped_item = item["id"]
                        self.save_game()
                        if hasattr(self, "player"): self.player.apply_cosmetic(self.equipped_item)
                    elif self.total_coins >= item["price"]:
                        self.total_coins -= item["price"]
                        self.owned_items.append(item["id"])
                        self.equipped_item = item["id"]
                        self.save_game()
                        if REWARD_SOUND: REWARD_SOUND.play()
                        if hasattr(self, "player"): self.player.apply_cosmetic(self.equipped_item)
        elif \2'''
code = replace_regex(pattern_mouse, repl_mouse, code)

pattern_trail = r'(if random\.random\(\) > 0\.6:\n\s*)(self\.particles\.add\(self\.player...)'
repl_trail = r'''\1trail_col = (random.randint(50,250), random.randint(50,250), random.randint(50,250)) if self.player.trail else WHITE
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, trail_col, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=6 if self.player.trail else 4)'''
code = replace_regex(pattern_trail, repl_trail, code, flags=re.DOTALL) # Need to just fix trail simply
# Actually re.DOTALL is risky here, let's substitute exactly
code = code.replace("""            # Dash particle trail
            if self.player.on_ground and abs(self.player.vel_x) > 3:
                if random.random() > 0.6:
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, WHITE, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=4)""", 
                    """            # Dash particle trail
            if self.player.on_ground and abs(self.player.vel_x) > 3:
                if random.random() > 0.6:
                    trail_col = (random.randint(50,250), random.randint(50,250), random.randint(50,250)) if self.player.trail else WHITE
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, trail_col, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=6 if self.player.trail else 4)""")

pattern_lvl_trans = r'(elif self\.state == "level_complete":\n\s*self\.transition_timer -= 1\n\s*if self\.transition_timer <= 0:)[^#]*?(?=def draw\()'
repl_lvl_trans = r'''\1\n                self.state = "level_select"\n\n    '''
code = replace_regex(pattern_lvl_trans, repl_lvl_trans, code, flags=re.DOTALL)

pattern_draw = r'(\s*if self\.state != "level_complete":\n\s*self\.player\.draw\(self\.screen, cam_x, cam_y\)\n\s*self\.particles\.update_and_draw\(self\.screen, cam_x, cam_y\))'
repl_draw = r'''        if self.state not in ["level_complete", "lobby", "store", "level_select"]:
            self.player.draw(self.screen, cam_x, cam_y)
        self.particles.update_and_draw(self.screen, cam_x, cam_y)
        
        for fb in self.feedback_particles[:]:
            fb["y"] -= 0.5
            fb["life"] -= 1
            alpha = min(255, fb["life"] * 3)
            txt_surf = FONT_LARGE.render(fb["text"], True, GOLD)
            txt_surf.set_alpha(alpha)
            self.screen.blit(txt_surf, txt_surf.get_rect(center=(int(fb["x"] - cam_x), int(fb["y"] - cam_y))))
            if fb["life"] <= 0:
                self.feedback_particles.remove(fb)'''
code = replace_regex(pattern_draw, repl_draw, code)

pattern_ui = r'(# 5\. Menus & Overlays\n\s*)(if self\.state == "intro_story":)'
repl_ui = r'''\1if self.state == "lobby":
            draw_parallax_bg(self.screen, 500, 1)
            self.player.rect.x = SCREEN_WIDTH // 2 - 20
            self.player.rect.y = SCREEN_HEIGHT // 2
            self.player.on_ground = True
            self.player.draw(self.screen, 0, 0)
            
            pygame.draw.rect(self.screen, (30, 40, 80), (20, 20, 250, 70), border_radius=10)
            pygame.draw.rect(self.screen, WHITE, (20, 20, 250, 70), 3, border_radius=10)
            st_map = {0: "Test", 1: "Bronze", 2: "Silver", 3: "Gold"}
            draw_text_outlined(self.screen, "NEURO", FONT_MED, WHITE, BLACK, 145, 35, True)
            try:
                highest = max(self.unlocked_levels)
            except:
                highest = 0
            draw_text_outlined(self.screen, f"Highest: {st_map.get(highest, 'None')} Stage", FONT_SMALL, GOLD, BLACK, 145, 65, True)
            
            pygame.draw.rect(self.screen, (80, 40, 30), (SCREEN_WIDTH - 220, 20, 200, 60), border_radius=10)
            pygame.draw.rect(self.screen, GOLD, (SCREEN_WIDTH - 220, 20, 200, 60), 3, border_radius=10)
            draw_text_outlined(self.screen, f"Total Coins: {self.total_coins}", FONT_MED, GOLD, BLACK, SCREEN_WIDTH - 120, 50, True)
            
            store_rect = pygame.Rect(50, SCREEN_HEIGHT - 120, 200, 80)
            pygame.draw.rect(self.screen, (100, 50, 150) if store_rect.collidepoint(pygame.mouse.get_pos()) else (80, 30, 120), store_rect, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, store_rect, 4, border_radius=15)
            draw_text_outlined(self.screen, "STORE", FONT_LARGE, WHITE, BLACK, 150, SCREEN_HEIGHT - 80, True)
            
            play_rect = pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 120, 200, 80)
            pygame.draw.rect(self.screen, (50, 180, 50) if play_rect.collidepoint(pygame.mouse.get_pos()) else (40, 140, 40), play_rect, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, play_rect, 4, border_radius=15)
            draw_text_outlined(self.screen, "PLAY >", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH - 150, SCREEN_HEIGHT - 80, True)
            
            draw_text_outlined(self.screen, "COGNITIVE RESTORATION", FONT_LARGE, CYAN, BLACK, SCREEN_WIDTH//2, 80, True)

        elif self.state == "store":
            self.screen.fill(NIGHT_SKY)
            draw_text_outlined(self.screen, "COSMETIC STORE", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 60, True)
            draw_text_outlined(self.screen, f"Your Coins: {self.total_coins}", FONT_MED, GOLD, BLACK, SCREEN_WIDTH//2, 100, True)
            
            pygame.draw.rect(self.screen, (100, 50, 50), pygame.Rect(20, 20, 120, 50), border_radius=10)
            draw_text_outlined(self.screen, "BACK", FONT_MED, WHITE, BLACK, 80, 45, True)
            
            pygame.draw.rect(self.screen, (40, 40, 60), (40, 200, 200, 250), border_radius=20)
            self.player.rect.x = 120
            self.player.rect.y = 350
            self.player.draw(self.screen, 0, 0)
            draw_text_outlined(self.screen, "PREVIEW", FONT_MED, WHITE, BLACK, 140, 230, True)
            
            start_y = 150
            for i, item in enumerate(self.store_items):
                r = pygame.Rect(300, start_y + i*70, 450, 60)
                pygame.draw.rect(self.screen, (60, 60, 90) if r.collidepoint(pygame.mouse.get_pos()) else (40, 40, 60), r, border_radius=10)
                if item["id"] == self.equipped_item:
                    pygame.draw.rect(self.screen, GRASS_GREEN, r, 3, border_radius=10)
                draw_text_outlined(self.screen, item["name"], FONT_MED, item["color"], BLACK, 320, r.centery, False)
                if item["id"] == self.equipped_item:
                    draw_text_outlined(self.screen, "[ EQUIPPED ]", FONT_MED, GRASS_GREEN, BLACK, 600, r.centery, False)
                elif item["id"] in self.owned_items:
                    draw_text_outlined(self.screen, "OWNED", FONT_MED, CYAN, BLACK, 600, r.centery, False)
                else:
                    draw_text_outlined(self.screen, f"{item['price']} Coins", FONT_MED, GOLD if self.total_coins >= item["price"] else RED, BLACK, 600, r.centery, False)

        elif self.state == "level_select":
            draw_parallax_bg(self.screen, 100, 0)
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(150)
            self.screen.blit(overlay, (0,0))
            draw_text_outlined(self.screen, "SELECT REGION", FONT_LARGE, CYAN, BLACK, SCREEN_WIDTH//2, 60, True)
            pygame.draw.rect(self.screen, (100, 50, 50), pygame.Rect(20, 20, 120, 50), border_radius=10)
            draw_text_outlined(self.screen, "BACK", FONT_MED, WHITE, BLACK, 80, 45, True)
            
            st_map = {0: "Level 0: Tutorial Region", 1: "Level 1: Bronze Stage", 2: "Level 1: Silver Stage", 3: "Level 1: Gold Stage"}
            for idx in range(4):
                rx = SCREEN_WIDTH//2 - 200
                ry = 150 + idx * 80
                rect = pygame.Rect(rx, ry, 400, 60)
                locked = idx not in self.unlocked_levels
                col = (50, 50, 50) if locked else ((60, 120, 60) if rect.collidepoint(pygame.mouse.get_pos()) else (40, 80, 40))
                pygame.draw.rect(self.screen, col, rect, border_radius=10)
                pygame.draw.rect(self.screen, WHITE, rect, 2, border_radius=10)
                draw_text_outlined(self.screen, st_map[idx], FONT_MED, GRAY if locked else WHITE, BLACK, rx + 20, ry + 30, False)
                if locked:
                    draw_text_outlined(self.screen, "LOCKED", FONT_MED, RED, BLACK, rx + 300, ry + 30, False)

        \2'''
code = replace_regex(pattern_ui, repl_ui, code)

with open("game.py", "w", encoding="utf-8") as f:
    f.write(code)
print("Updated game.py via regex successfully!")
