import re
import os

with open('game.py', 'r', encoding='utf-8') as f:
    code = f.read()

# FX4: Star Burst
code = code.replace(
    '    def add_confetti(self, x, y, count=30):',
    '''    def add_star_burst(self, x, y, count=12):
        import math, random
        for i in range(count):
            angle = (i / count) * 2 * math.pi
            speed = random.uniform(3, 7)
            self.add(x, y, GOLD, math.cos(angle)*speed, math.sin(angle)*speed, random.randint(30,60), random.randint(5,10), 'star')

    def add_confetti(self, x, y, count=30):'''
)

code = code.replace(
    '''                    if p[8] == "square":
                        pygame.draw.rect(surf, (*p[6], alpha), (0, 0, s*2, s*2))
                        surface.blit(surf, (px, py))
                else:''',
    '''                    if p[8] == "square":
                        pygame.draw.rect(surf, (*p[6], alpha), (0, 0, s*2, s*2))
                        surface.blit(surf, (px, py))
                    elif p[8] == "star":
                        import math
                        pts = []
                        for i in range(10):
                            r = s if i%2==0 else s/2
                            ang = math.pi/2 - i*math.pi/5
                            pts.append((s + math.cos(ang)*r, s - math.sin(ang)*r))
                        pygame.draw.polygon(surf, (*p[6], alpha), pts)
                        surface.blit(surf, (px-s, py-s))
                else:'''
)

code = code.replace(
    'self.particles.add_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, GOLD, 20)',
    'self.particles.add_star_burst(self.active_gate.rect.centerx, self.active_gate.rect.centery, 20)'
)

# FX5: Coin Magnetic Sparkle Trail
code = code.replace('def update(self, player):', 'def update(self, player, particles=None):')
code = code.replace(
    '''        if dist < 120 and self.type == "gold" and dist != 0:
            self.rect.x -= 8 * (dx / dist); self.rect.y -= 8 * (dy / dist)''',
    '''        if dist < 120 and self.type == "gold" and dist != 0:
            self.rect.x -= 8 * (dx / dist); self.rect.y -= 8 * (dy / dist)
            if particles:
                import random
                particles.add(self.rect.centerx, self.rect.centery, GOLD, random.uniform(-1,1), random.uniform(-1,1), 15, 4)'''
)
code = code.replace('c.update(self.player)', 'c.update(self.player, getattr(self, "particles", None))')

# FX6: Gate Portal Effect
old_gate_draw = '''        alpha = 150 + int(math.sin(self.timer * 0.1) * 50)
        pulse = pygame.Surface((40, 100), pygame.SRCALPHA)
        pygame.draw.rect(pulse, (50, 255, 50, alpha), (0, 0, 40, 100), border_radius=8)
        surface.blit(pulse, (rx, ry))
        pygame.draw.rect(surface, WHITE, (rx, ry, 40, 100), 2, border_radius=8)
        
        draw_text_outlined(surface, f"{self.req_coins}", FONT_SMALL, WHITE, BLACK, rx + 20, ry - 20)'''
new_gate_draw = '''        rect_l = pygame.Rect(rx-10, ry, 20, self.rect.height)
        rect_r = pygame.Rect(rx+self.rect.width-10, ry, 20, self.rect.height)
        import math
        pygame.draw.arc(surface, CYAN, rect_l, math.pi/2, 3*math.pi/2, 4)
        pygame.draw.arc(surface, CYAN, rect_r, -math.pi/2, math.pi/2, 4)
        for i in range(3):
            ang = self.timer * 0.1 + (i * 2 * math.pi / 3)
            px = rx + self.rect.width/2 + math.cos(ang) * 20
            py = ry + self.rect.height/2 + math.sin(ang) * 40
            pygame.draw.circle(surface, GRASS_GREEN, (int(px), int(py)), 3)
        draw_text_outlined(surface, f"{self.req_coins}", FONT_SMALL, WHITE, BLACK, rx + 20, ry - 20)'''
code = code.replace(old_gate_draw, new_gate_draw)

# FX10: Ring Pulse
ring_pulse_code = '''
class RingPulse:
    def __init__(self, x, y, col): self.x,self.y,self.col,self.r,self.life = x,y,col,10,20
    def update(self): self.r += 8; self.life -= 2
    def draw(self, surf, cx, cy):
        if self.life > 0:
            s = pygame.Surface((self.r*2,self.r*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.col, int(self.life*10)), (self.r,self.r), self.r, 3)
            surf.blit(s, (self.x-self.r-cx, self.y-self.r-cy))

'''
code = code.replace('class FloatText:', ring_pulse_code + 'class FloatText:')

# Add self.ring_pulses = [] to reset_level_state
code = code.replace('self.floating_texts = []', 'self.floating_texts = []\n        self.ring_pulses = []')

# Add to update
code = code.replace('for ft in self.floating_texts: ft.update()', 'for ft in self.floating_texts: ft.update()\n            for rp in getattr(self, "ring_pulses", []): rp.update()\n            if hasattr(self, "ring_pulses"): self.ring_pulses = [rp for rp in self.ring_pulses if rp.life > 0]')

# Add to draw
code = code.replace('for ft in getattr(self, \'floating_texts\', []): ft.draw(self.screen, cx, cy)', 'for ft in getattr(self, \'floating_texts\', []): ft.draw(self.screen, cx, cy)\n            for rp in getattr(self, "ring_pulses", []): rp.draw(self.screen, cx, cy)')

# Add burst creation on bounce pad
code = code.replace(
    '''                        self.particles.add_burst(self.player.rect.centerx, p.rect.top, (255, 100, 200), 15)''',
    '''                        self.particles.add_burst(self.player.rect.centerx, p.rect.top, (255, 100, 200), 15)
                        if not hasattr(self, "ring_pulses"): self.ring_pulses = []
                        self.ring_pulses.append(RingPulse(p.rect.centerx, p.rect.centery, (255,100,200)))'''
)

# FX11: Animated Cloud Layer
code = code.replace(
    'def draw_parallax_bg(surface, scroll_x, continent_index, country_index):',
    'def draw_parallax_bg(surface, scroll_x, continent_index, country_index, clouds=None):'
)

code = code.replace(
    '        surface.blit(sun, (cx, cy))',
    '''        surface.blit(sun, (cx, cy))
    
    if clouds:
        for cloud in clouds:
            cx = (cloud['x'] - scroll_x * 0.05) % (SCREEN_WIDTH + 400) - 200
            s = pygame.Surface((cloud['w'], cloud['h']), pygame.SRCALPHA)
            pygame.draw.ellipse(s, (255,255,255,60), (0,0,cloud['w'],cloud['h']))
            surface.blit(s, (cx, cloud['y']))'''
)

# Add clouds array in init
code = code.replace(
    '        self.save_data = self.load()',
    '''        self.save_data = self.load()
        import random
        self.clouds = [{'x': random.randint(0,3000), 'y': random.randint(50,200), 'w': random.randint(120,300), 'h': random.randint(30,60)} for _ in range(6)]'''
)

code = re.sub(r'draw_parallax_bg\((.*?)\)', r'draw_parallax_bg(\1, getattr(self, "clouds", None))', code)
code = code.replace(', getattr(self, "clouds", None), getattr(self, "clouds", None)', ', getattr(self, "clouds", None)')

# FX12: Bottom Depth Vignette
code = code.replace(
    '        self.clouds = ',
    '''        self.vignette = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for y in range(200):
            alpha = int(180 * (1 - y/200))
            pygame.draw.line(self.vignette, (0,0,0,alpha), (0, SCREEN_HEIGHT-y), (SCREEN_WIDTH, SCREEN_HEIGHT-y))
        self.clouds = '''
)

code = code.replace(
    '            # HUD Top',
    '''            if hasattr(self, 'vignette'): self.screen.blit(self.vignette, (0,0))
            
            # HUD Top'''
)

# FX9: Ambient Lobby Particles
code = code.replace(
    '        if self.state == "lobby":',
    '''        if self.state == "lobby":
            if hasattr(self, 'lobby_player') and getattr(self.lobby_player, 'anim_timer', 0) % 3 == 0:
                import random
                self.particles.add(random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT + 10, random.choice([CYAN, GOLD, WHITE, PURPLE]), random.uniform(-0.5, 0.5), random.uniform(-1.5, -0.5), random.randint(60, 120), random.randint(2, 5))'''
)

# CHAR1 & CHAR2: Animations
old_player_draw = '''        pygame.draw.rect(surface, col, (rx - wobble/2, ry + bop, bw + abs(wobble), bh - bop), border_radius=int(20*scale_mod))'''
new_player_draw = '''        # CHAR2: Idle breathing
        idle_bob = 0
        if abs(self.vel_x) < 0.5 and getattr(self, 'on_ground', False):
            import math
            idle_bob = math.sin(self.anim_timer * 0.08) * 2

        pygame.draw.rect(surface, col, (rx - wobble/2, ry + bop + idle_bob, bw + abs(wobble), bh - bop), border_radius=int(20*scale_mod))

        # CHAR1: Running Legs
        if getattr(self, 'on_ground', False) and abs(self.vel_x) > 0.5:
            import math
            leg_swing = math.sin(self.anim_timer * 0.5) * 15 * scale_mod
            leg_y = ry + bh - 5*scale_mod + math.sin(self.anim_timer*0.5)*8*scale_mod
            pygame.draw.ellipse(surface, col, (rx+5*scale_mod + leg_swing, leg_y, 12*scale_mod, 18*scale_mod))
            pygame.draw.ellipse(surface, col, (rx+bw-17*scale_mod - leg_swing, leg_y, 12*scale_mod, 18*scale_mod))'''
code = code.replace(old_player_draw, new_player_draw)

# P5: Speed Lines at Max Velocity
old_draw_speed_lines = '''        if self.squash > 0: self.squash = max(0, self.squash - 0.05)'''
new_draw_speed_lines = '''        if abs(self.vel_x) > self.speed - 0.5:
            for i in range(4):
                lx = rx - 30*scale_mod if self.vel_x > 0 else rx + bw + 30*scale_mod
                ly = ry + 8*scale_mod + i*8*scale_mod
                pygame.draw.line(surface, (*col[:3], 120), (lx, ly), (lx - self.vel_x*8, ly), 2)
        
        if self.squash > 0: self.squash = max(0, self.squash - 0.05)'''
code = code.replace(old_draw_speed_lines, new_draw_speed_lines)

# P3: Horizontal Air Control
code = code.replace(
    '            accel = 1.2',
    '            accel = 1.2 if self.player.on_ground else 0.65'
)
code = code.replace(
    '            if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.player.vel_x += accel; self.player.facing_right = True',
    '''            if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.player.vel_x += accel; self.player.facing_right = True
            
            # Cap max speed
            self.player.vel_x = max(-self.player.speed, min(self.player.speed, self.player.vel_x))'''
)

# HUD1: Animated Coin Counter
code = code.replace(
    '                        self.coins_collected += 1',
    '                        self.coins_collected += 1\n                        self.coin_pop = 15'
)

old_hud_coins = '            draw_text_outlined(self.screen, f"Coins: {self.coins_collected}", FONT_MED, GOLD, BLACK, 20, 20, False)'
new_hud_coins = '''            if getattr(self, 'coin_pop', 0) > 0: self.coin_pop -= 1
            pop_scale = 1.0 + (getattr(self, 'coin_pop', 0) / 30.0)
            pygame.draw.circle(self.screen, GOLD, (35, 35), int(15 * pop_scale))
            pygame.draw.circle(self.screen, WHITE, (35, 35), int(15 * pop_scale), 2)
            coin_font = pygame.font.SysFont("Arial", int(28 * pop_scale), bold=True)
            draw_text_outlined(self.screen, str(self.coins_collected), coin_font, WHITE, BLACK, 60, 35 - int(14 * pop_scale), False)'''
code = code.replace(old_hud_coins, new_hud_coins)

# FX14: Memory Task Reveal Animation
old_memory_draw = '''                if self.memory_ui["phase"] == "show":
                    draw_text_outlined(self.screen, "Remember the sequence!", FONT_MED, WHITE, BLACK, SCREEN_WIDTH//2, 140)
                    seq = self.memory_ui["seq"]
                    start_x = SCREEN_WIDTH//2 - (len(seq) * 100) // 2 + 50
                    for i, (sym, col) in enumerate(seq):
                        pygame.draw.circle(self.screen, col, (start_x + i*100, SCREEN_HEIGHT//2), 40)
                        draw_text_outlined(self.screen, sym, FONT_SYMBOL, BLACK, col, start_x + i*100, SCREEN_HEIGHT//2)'''
new_memory_draw = '''                if self.memory_ui["phase"] == "show":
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
                                draw_text_outlined(self.screen, sym, FONT_SYMBOL, BLACK, col, start_x + i*100, SCREEN_HEIGHT//2)'''
code = code.replace(old_memory_draw, new_memory_draw)

# UX1: Screen Transition Fade
# I will define change_state at the top of Game class
change_state_code = '''
    def change_state(self, new_state, new_lobby_state=None):
        self.next_state = new_state
        self.next_lobby_ui_state = new_lobby_state
        self.transition_alpha = 1
        self.fade_dir = 1
'''

code = code.replace(
    '    def reset_level_state(self):',
    change_state_code + '\n    def reset_level_state(self):'
)

# And in Game.__init__
code = code.replace(
    '        self.vignette = ',
    '''        self.transition_alpha = 0
        self.fade_dir = 0
        self.next_state = None
        self.next_lobby_ui_state = None
        self.transition_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.transition_surf.fill(BLACK)
        self.vignette = '''
)

# Replace all explicit state assignments
# E.g. self.state = "playing" -> self.change_state("playing")
# But wait, self.state = "paused" should be instant? No, fade is fine.
import re

def repl_state(m):
    return f"self.change_state({m.group(1)})"

def repl_lobby(m):
    return f"self.change_state(self.state, {m.group(1)})"

code = re.sub(r'self\.state\s*=\s*(["\'][a-zA-Z0-9_]+["\'])', repl_state, code)
code = re.sub(r'self\.lobby_ui_state\s*=\s*(["\'][a-zA-Z0-9_]+["\'])', repl_lobby, code)

# Add transition processing to start of Game.update
code = code.replace(
    '    def update(self):',
    '''    def update(self):
        if getattr(self, 'fade_dir', 0) != 0:
            self.transition_alpha += 17 * self.fade_dir
            if self.transition_alpha >= 255:
                self.transition_alpha = 255
                self.fade_dir = -1
                if getattr(self, 'next_state', None):
                    self._state = self.next_state
                    self.next_state = None
                if getattr(self, 'next_lobby_ui_state', None):
                    self._lobby_ui_state = self.next_lobby_ui_state
                    self.next_lobby_ui_state = None
            elif self.transition_alpha <= 0:
                self.transition_alpha = 0
                self.fade_dir = 0
            if self.fade_dir == 1:
                return # Block updates during fade out
        '''
)

# Add properties to Game to intercept existing .state references transparently
code = code.replace(
    'class Game:',
    '''class Game:
    @property
    def state(self): return getattr(self, '_state', 'disclaimer')
    @state.setter
    def state(self, val): self._state = val
    @property
    def lobby_ui_state(self): return getattr(self, '_lobby_ui_state', 'base')
    @lobby_ui_state.setter
    def lobby_ui_state(self, val): self._lobby_ui_state = val
    '''
)

# Render transition overlay
code = code.replace(
    '        pygame.display.flip()',
    '''        if getattr(self, 'transition_alpha', 0) > 0:
            self.transition_surf.set_alpha(self.transition_alpha)
            self.screen.blit(self.transition_surf, (0,0))
        pygame.display.flip()'''
)

with open('game.py', 'w', encoding='utf-8') as f:
    f.write(code)
