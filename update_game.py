import os
import json
import re

with open("game.py", "r", encoding="utf-8") as f:
    code = f.read()

code = code.replace('\r\n', '\n')

# 1. ADD REWARD SOUND
sound_gens = """generate_tone("bounce.wav", 400.0, 0.4, wave_type="sine", freq_end=1200.0)
generate_tone("reward.wav", 400.0, 0.4, wave_type="sine", freq_end=800.0) # Reward sound
generate_tone("fanfare.wav", 500.0, 1.0, wave_type="square", freq_end=1000.0) # Fanfare"""
code = code.replace('generate_tone("bounce.wav", 400.0, 0.4, wave_type="sine", freq_end=1200.0)', sound_gens)

sound_loads = """    BOUNCE_SOUND = pygame.mixer.Sound("bounce.wav")
    REWARD_SOUND = pygame.mixer.Sound("reward.wav")
    FANFARE_SOUND = pygame.mixer.Sound("fanfare.wav")"""
code = code.replace('    BOUNCE_SOUND = pygame.mixer.Sound("bounce.wav")', sound_loads)

sound_fail = """    CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = REWARD_SOUND = FANFARE_SOUND = None"""
code = code.replace('    CHIME_SOUND = BUZZER_SOUND = JUMP_SOUND = COIN_SOUND = HIT_SOUND = WRONG_SOUND = BOUNCE_SOUND = None', sound_fail)


# 2. UPDATE PLAYER CLASS
player_init_old = """        self.color = (50, 220, 120) # Bright slime green
        self.anim_timer = 0
        self.dead = False"""
player_init_new = """        self.color = (50, 220, 120) # Bright slime green
        self.anim_timer = 0
        self.dead = False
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
            self.trail = True"""
code = code.replace(player_init_old, player_init_new)

player_draw_old = """        # Main body (blob)
        pygame.draw.rect(surface, self.color, (rx - wobble/2, ry + bop, w + abs(wobble), h - bop), border_radius=20)"""
player_draw_new = """        # Main body (blob)
        if self.aura:
            pygame.draw.rect(surface, self.aura_color, (rx - wobble/2 - 4, ry + bop - 4, w + abs(wobble) + 8, h - bop + 8), border_radius=22)
            pygame.draw.rect(surface, (255, 255, 200), (rx - wobble/2 - 2, ry + bop - 2, w + abs(wobble) + 4, h - bop + 4), border_radius=21)
        pygame.draw.rect(surface, self.color, (rx - wobble/2, ry + bop, w + abs(wobble), h - bop), border_radius=20)"""
code = code.replace(player_draw_old, player_draw_new)


# 3. GAME STATE AND FILE PERSISTENCE
init_state_old = """        # Game State
        self.state = "game_manual"
        self.session_data = []"""
init_state_new = """        # Game State
        self.session_data = []
        self.load_save_data()
        self.state = "lobby" # METAGAME ENTRY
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
        self.save_file = "save_data.json"
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, "r") as f:
                    data = json.load(f)
                    self.total_coins = data.get("total_coins", 0)
                    self.unlocked_levels = data.get("unlocked_levels", [0, 1])
                    self.owned_items = data.get("owned_items", ["default"])
                    self.equipped_item = data.get("equipped_item", "default")
            except:
                self.setup_default_save()
        else:
            self.setup_default_save()
            
    def setup_default_save(self):
        self.total_coins = 0
        self.unlocked_levels = [0, 1]  # 0 is Test, 1 is Bronze
        self.owned_items = ["default"]
        self.equipped_item = "default"
        self.save_game()
        
    def save_game(self):
        data = {
            "total_coins": self.total_coins,
            "unlocked_levels": self.unlocked_levels,
            "owned_items": self.owned_items,
            "equipped_item": self.equipped_item
        }
        with open(self.save_file, "w") as f:
            json.dump(data, f)"""
code = code.replace(init_state_old, init_state_new)


# Update checkpoint/reset to apply cosmetic
reset_old = """    def reset_game_state(self):
        self.checkpoint = (100, 300)
        self.player = Player(*self.checkpoint)"""
reset_new = """    def reset_game_state(self):
        self.checkpoint = (100, 300)
        self.player = Player(*self.checkpoint)
        if hasattr(self, 'equipped_item'):
            self.player.apply_cosmetic(self.equipped_item)"""
code = code.replace(reset_old, reset_new)

# Level completion state update and saving
lvl_comp_old = """                            self.log_level(completed=True)
                            self.state = "level_complete"
                            self.transition_timer = 180"""
lvl_comp_new = """                            self.log_level(completed=True)
                            self.state = "level_complete"
                            self.transition_timer = 180
                            # Unlock next stage/level
                            next_lvl = self.current_level + 1
                            if next_lvl not in self.unlocked_levels and next_lvl <= 3:
                                self.unlocked_levels.append(next_lvl)
                            self.total_coins += self.coins_collected
                            self.save_game()"""
code = code.replace(lvl_comp_old, lvl_comp_new)

# Rewards in question correctness
correct_old = """                    if i == self.question_ui["correct"]:
                        self.log_questions_correct += 1
                        self.active_gate.unlocked = True
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GRASS_GREEN, 30)
                        self.state = "playing"
                        # Set new checkpoint based on this gate!
                        self.checkpoint = (self.active_gate.rect.x + 50, self.player.rect.y - 100)"""
correct_new = """                    if i == self.question_ui["correct"]:
                        self.log_questions_correct += 1
                        self.active_gate.unlocked = True
                        self.state = "playing"
                        self.checkpoint = (self.active_gate.rect.x + 50, self.player.rect.y - 100)
                        
                        # ENHANCED REWARDS!
                        if FANFARE_SOUND: FANFARE_SOUND.play()
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GOLD, 50)
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, CYAN, 50)
                        self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, PURPLE, 50)
                        
                        self.total_coins += 15 # Bonus
                        self.save_game()
                        self.feedback_particles.append({"text": "+15 BONUS COINS!", "x": self.active_gate.rect.centerx, "y": self.active_gate.rect.centery, "life": 120})
                        self.feedback_particles.append({"text": "AWESOME!", "x": self.active_gate.rect.centerx, "y": self.active_gate.rect.centery - 40, "life": 120})"""
code = code.replace(correct_old, correct_new)

# Add processing for new menus
mouse_old = """    def process_mouse_click(self, pos):
        if self.state == "question" and self.question_ui["delay"] <= 0:"""
mouse_new = """    def process_mouse_click(self, pos):
        if self.state == "lobby":
            # Play button
            if pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 120, 200, 80).collidepoint(pos):
                self.state = "level_select"
            # Store button
            elif pygame.Rect(50, SCREEN_HEIGHT - 120, 200, 80).collidepoint(pos):
                self.state = "store"
                
        elif self.state == "level_select":
            # Back button
            if pygame.Rect(20, 20, 120, 50).collidepoint(pos):
                self.state = "lobby"
            # Levels
            for idx in range(4):
                locked = idx not in self.unlocked_levels
                rx = SCREEN_WIDTH//2 - 200
                ry = 150 + idx * 80
                rect = pygame.Rect(rx, ry, 400, 60)
                if rect.collidepoint(pos) and not locked:
                    self.build_level(idx)
                    self.state = "playing"
                    if self.timer_active:
                        self.time_left = 300
                    break
                    
        elif self.state == "store":
            # Back button
            if pygame.Rect(20, 20, 120, 50).collidepoint(pos):
                self.state = "lobby"
                
            # Items
            start_y = 150
            for i, item in enumerate(self.store_items):
                r = pygame.Rect(300, start_y + i*70, 450, 60)
                if r.collidepoint(pos):
                    if item["id"] in self.owned_items:
                        self.equipped_item = item["id"]
                        self.save_game()
                        # Update player purely for visual render in store
                        if hasattr(self, 'player'):
                            self.player.apply_cosmetic(self.equipped_item)
                    elif self.total_coins >= item["price"]:
                        self.total_coins -= item["price"]
                        self.owned_items.append(item["id"])
                        self.equipped_item = item["id"]
                        self.save_game()
                        if REWARD_SOUND: REWARD_SOUND.play()
                        if hasattr(self, 'player'):
                            self.player.apply_cosmetic(self.equipped_item)
                            
        elif self.state == "question" and self.question_ui["delay"] <= 0:"""
code = code.replace(mouse_old, mouse_new)

player_trail_old = """            # Dash particle trail
            if self.player.on_ground and abs(self.player.vel_x) > 3:
                if random.random() > 0.6:
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, WHITE, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=4)"""
player_trail_new = """            # Dash particle trail
            if self.player.on_ground and abs(self.player.vel_x) > 3:
                if random.random() > 0.6:
                    trail_col = (random.randint(50,250), random.randint(50,250), random.randint(50,250)) if self.player.trail else WHITE
                    self.particles.add(self.player.rect.centerx, self.player.rect.bottom, trail_col, -self.player.vel_x * 0.3, -1, random.randint(10, 20), size=6 if self.player.trail else 4)"""
code = code.replace(player_trail_old, player_trail_new)

lvl_trans_old = """        elif self.state == "level_complete":
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                if self.current_level < 3:
                    self.build_level(self.current_level + 1)
                else:
                    self.build_level(0) # loop or game win"""
lvl_trans_new = """        elif self.state == "level_complete":
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                self.state = "level_select" # Return to map"""
code = code.replace(lvl_trans_old, lvl_trans_new)

draw_feedback_old = """        # 3. Player & Particles
        if self.state != "level_complete":
            self.player.draw(self.screen, cam_x, cam_y)
        self.particles.update_and_draw(self.screen, cam_x, cam_y)"""
draw_feedback_new = """        # 3. Player & Particles
        if self.state not in ["level_complete", "lobby", "store", "level_select"]:
            self.player.draw(self.screen, cam_x, cam_y)
        self.particles.update_and_draw(self.screen, cam_x, cam_y)
        
        # Feedback texts
        for fb in self.feedback_particles[:]:
            fb["y"] -= 0.5
            fb["life"] -= 1
            alpha = min(255, fb["life"] * 3)
            # Hack for alpha on text:
            txt_surf = FONT_LARGE.render(fb["text"], True, GOLD)
            txt_surf.set_alpha(alpha)
            self.screen.blit(txt_surf, txt_surf.get_rect(center=(fb["x"] - cam_x, fb["y"] - cam_y)))
            if fb["life"] <= 0:
                self.feedback_particles.remove(fb)"""
code = code.replace(draw_feedback_old, draw_feedback_new)

ui_states_old = """        # 5. Menus & Overlays
        if self.state == "intro_story":"""
ui_states_new = """        # 5. Menus & Overlays
        if self.state == "lobby":
            draw_parallax_bg(self.screen, 500, 1) # Static background
            # Player in middle
            self.player.rect.x = SCREEN_WIDTH // 2 - 20
            self.player.rect.y = SCREEN_HEIGHT // 2
            self.player.on_ground = True
            self.player.draw(self.screen, 0, 0)
            
            # Profile Top Left
            pygame.draw.rect(self.screen, (30, 40, 80), (20, 20, 250, 70), border_radius=10)
            pygame.draw.rect(self.screen, WHITE, (20, 20, 250, 70), 3, border_radius=10)
            highest = max(self.unlocked_levels)
            st_map = {0: "Test", 1: "Bronze", 2: "Silver", 3: "Gold"}
            draw_text_outlined(self.screen, "NEURO", FONT_MED, WHITE, BLACK, 145, 35, True)
            draw_text_outlined(self.screen, f"Highest: {st_map.get(highest, 'None')} Stage", FONT_SMALL, GOLD, BLACK, 145, 65, True)
            
            # Total Coins Top Right
            pygame.draw.rect(self.screen, (80, 40, 30), (SCREEN_WIDTH - 220, 20, 200, 60), border_radius=10)
            pygame.draw.rect(self.screen, GOLD, (SCREEN_WIDTH - 220, 20, 200, 60), 3, border_radius=10)
            draw_text_outlined(self.screen, f"Total Coins: {self.total_coins}", FONT_MED, GOLD, BLACK, SCREEN_WIDTH - 120, 50, True)
            
            # Store Button Bottom Left
            store_rect = pygame.Rect(50, SCREEN_HEIGHT - 120, 200, 80)
            hover = store_rect.collidepoint(pygame.mouse.get_pos())
            col = (100, 50, 150) if hover else (80, 30, 120)
            pygame.draw.rect(self.screen, col, store_rect, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, store_rect, 4, border_radius=15)
            draw_text_outlined(self.screen, "STORE 🛒", FONT_LARGE, WHITE, BLACK, 150, SCREEN_HEIGHT - 80, True)
            
            # Play Button Bottom Right
            play_rect = pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 120, 200, 80)
            hover = play_rect.collidepoint(pygame.mouse.get_pos())
            col = (50, 180, 50) if hover else (40, 140, 40)
            pygame.draw.rect(self.screen, col, play_rect, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, play_rect, 4, border_radius=15)
            draw_text_outlined(self.screen, "PLAY ▶", FONT_LARGE, WHITE, BLACK, SCREEN_WIDTH - 150, SCREEN_HEIGHT - 80, True)
            
            # Title
            draw_text_outlined(self.screen, "COGNITIVE RESTORATION", FONT_LARGE, CYAN, BLACK, SCREEN_WIDTH//2, 80, True)

        elif self.state == "store":
            self.screen.fill(NIGHT_SKY)
            draw_text_outlined(self.screen, "COSMETIC STORE", FONT_LARGE, GOLD, BLACK, SCREEN_WIDTH//2, 60, True)
            draw_text_outlined(self.screen, f"Your Coins: {self.total_coins}", FONT_MED, GOLD, BLACK, SCREEN_WIDTH//2, 100, True)
            
            # Back btn
            back_rect = pygame.Rect(20, 20, 120, 50)
            pygame.draw.rect(self.screen, (100, 50, 50), back_rect, border_radius=10)
            draw_text_outlined(self.screen, "BACK", FONT_MED, WHITE, BLACK, 80, 45, True)
            
            # Render Player Preview
            pygame.draw.rect(self.screen, (40, 40, 60), (40, 200, 200, 250), border_radius=20)
            self.player.rect.x = 120
            self.player.rect.y = 350
            self.player.draw(self.screen, 0, 0)
            draw_text_outlined(self.screen, "PREVIEW", FONT_MED, WHITE, BLACK, 140, 230, True)
            
            # Items List
            start_y = 150
            for i, item in enumerate(self.store_items):
                r = pygame.Rect(300, start_y + i*70, 450, 60)
                hover = r.collidepoint(pygame.mouse.get_pos())
                col = (60, 60, 90) if hover else (40, 40, 60)
                
                pygame.draw.rect(self.screen, col, r, border_radius=10)
                if item["id"] == self.equipped_item:
                    pygame.draw.rect(self.screen, GRASS_GREEN, r, 3, border_radius=10)
                
                draw_text_outlined(self.screen, item["name"], FONT_MED, item["color"], BLACK, 320, r.centery, False)
                
                status_txt = ""
                status_col = WHITE
                if item["id"] == self.equipped_item:
                    status_txt = "[ EQUIPPED ]"
                    status_col = GRASS_GREEN
                elif item["id"] in self.owned_items:
                    status_txt = "OWNED"
                    status_col = CYAN
                else:
                    status_txt = f"{item['price']} Coins"
                    status_col = GOLD if self.total_coins >= item["price"] else RED
                    
                draw_text_outlined(self.screen, status_txt, FONT_MED, status_col, BLACK, 600, r.centery, False)

        elif self.state == "level_select":
            draw_parallax_bg(self.screen, 100, 0)
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(150)
            self.screen.blit(overlay, (0,0))
            
            draw_text_outlined(self.screen, "SELECT REGION", FONT_LARGE, CYAN, BLACK, SCREEN_WIDTH//2, 60, True)
            
            back_rect = pygame.Rect(20, 20, 120, 50)
            pygame.draw.rect(self.screen, (100, 50, 50), back_rect, border_radius=10)
            draw_text_outlined(self.screen, "BACK", FONT_MED, WHITE, BLACK, 80, 45, True)
            
            st_map = {0: "Level 0: Tutorial Region", 1: "Level 1: Bronze Stage", 2: "Level 1: Silver Stage", 3: "Level 1: Gold Stage"}
            for idx in range(4):
                rx = SCREEN_WIDTH//2 - 200
                ry = 150 + idx * 80
                rect = pygame.Rect(rx, ry, 400, 60)
                locked = idx not in self.unlocked_levels
                
                hover = rect.collidepoint(pygame.mouse.get_pos()) and not locked
                col = (60, 120, 60) if hover else (40, 80, 40)
                if locked:
                    col = (50, 50, 50)
                    
                pygame.draw.rect(self.screen, col, rect, border_radius=10)
                pygame.draw.rect(self.screen, WHITE, rect, 2, border_radius=10)
                
                txt = st_map[idx]
                col_t = WHITE if not locked else GRAY
                draw_text_outlined(self.screen, txt, FONT_MED, col_t, BLACK, rx + 20, ry + 30, False)
                if locked:
                    draw_text_outlined(self.screen, "🔒 LOCKED", FONT_MED, RED, BLACK, rx + 300, ry + 30, False)

        elif self.state == "intro_story":"""
code = code.replace(ui_states_old, ui_states_new)

keys_old = """                    elif self.state == "game_manual" and event.key == pygame.K_SPACE:
                        self.state = "playing"
                    elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and self.state == "playing":"""
keys_new = """                    elif self.state == "game_manual" and event.key == pygame.K_SPACE:
                        self.state = "playing"
                    elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and self.state == "playing":"""
code = code.replace(keys_old, keys_new)

with open("game.py", "w", encoding="utf-8") as f:
    f.write(code)
print("game.py updated successfully via python updater.")
