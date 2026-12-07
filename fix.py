with open('game.py', 'r', encoding='utf-8') as f:
    code = f.read()

bad_block = '''    def update(self):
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

# We need to replace all but the LAST occurrence of bad_block with '    def update(self):\n'
# Wait, let's just find where Game.update starts. It usually has `if self.state == "lobby"` right after it.
# Let's replace ALL bad blocks back to "    def update(self):\n"
code = code.replace(bad_block, "    def update(self):\n        ")

# Then add the transition logic only to Game.update
import re
# Game.update starts around line 1300 and has `keys = pygame.key.get_pressed()`
# So we can just find:
#     def update(self):
#         if self.state == "lobby":
# or similar. Actually, Game.update has:
#     def update(self):
#         if self.state == "disclaimer":
old_game_update = '''    def update(self):
        if self.state == "disclaimer":'''

new_game_update = '''    def update(self):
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

        if self.state == "disclaimer":'''

code = code.replace(old_game_update, new_game_update)

# Also fix RingPulse.update spacing:
# Currently it might be:
#     def update(self):
#          self.r += 8; self.life -= 2
# We need to remove the extra space.
code = code.replace('    def update(self):\n         self.r += 8; self.life -= 2', '    def update(self): self.r += 8; self.life -= 2')
code = code.replace('    def update(self):\n        self.y -= 1; self.life -= 1', '    def update(self): self.y -= 1; self.life -= 1')

with open('game.py', 'w', encoding='utf-8') as f:
    f.write(code)
