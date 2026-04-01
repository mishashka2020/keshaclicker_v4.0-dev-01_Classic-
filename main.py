# -*- coding: utf-8 -*-
"""
Кеша Кликер — Оптимизированная версия
Сохраняет весь функционал, но легче для слабых устройств
"""

import math
import webbrowser
import json
import os
import random
import threading
from datetime import datetime, timedelta

# ========== ОПТИМИЗАЦИЯ KIVY ==========
from kivy import Config
Config.set('graphics', 'multisamples', '0')  # Отключаем сглаживание
Config.set('kivy', 'log_level', 'warning')   # Меньше логов
Config.set('input', 'mouse', 'mouse')

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.progressbar import ProgressBar
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput
from kivy.animation import Animation
from kivy.properties import (NumericProperty, StringProperty,
                              BooleanProperty, ListProperty)
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import (Color, Ellipse, Line, PushMatrix, PopMatrix,
                            Rotate, Mesh, Rectangle, RoundedRectangle)
from kivy.core.audio import SoundLoader

# Ограничиваем кэш текстур (экономия RAM)
from kivy.core.image import Image
Image.cache_limit = 5


# ========== КОНСТАНТЫ ==========
VERSION = "4.0 Optimized"
SKINS_DIR = "skins"
SKIN_URLS = {
    "kesha.png":  "https://files.catbox.moe/ljrhbn.png",
    "kesha2.png": "https://files.catbox.moe/hpyih6.png",
    "kesha3.png": "https://files.catbox.moe/g2fzk1.png",
}

os.makedirs(SKINS_DIR, exist_ok=True)


def skin_path(name):
    p = os.path.join(SKINS_DIR, name)
    if os.path.exists(p):
        return p
    if os.path.exists(name):
        return name
    return ""


# ========== DEV ЛОГГЕР ==========
class DevLogger:
    def __init__(self):
        self.logs = []

    def add(self, msg, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] [{level}] {msg}")
        if len(self.logs) > 100:
            self.logs.pop(0)
        print(f"[DEV] {msg}")

    def get_logs(self):
        return "\n".join(self.logs[-50:])

    def clear(self):
        self.logs.clear()


# ========== ГАДЖЕТЫ ==========
class Gadget:
    __slots__ = ('id', 'name', 'description', 'price', 'price_type', 'cooldown', 'last_used', 'active')
    def __init__(self, gid, name, description, price, price_type='coins', cooldown=30):
        self.id = gid
        self.name = name
        self.description = description
        self.price = price
        self.price_type = price_type
        self.cooldown = cooldown
        self.last_used = None
        self.active = False

    def activate(self, app): pass

    def can_use(self, app):
        if self.last_used is None:
            return True
        return datetime.now() >= self.last_used + timedelta(seconds=self.cooldown)

    def get_cooldown_remaining(self):
        if self.last_used is None:
            return 0
        remaining = (self.last_used + timedelta(seconds=self.cooldown) - datetime.now()).total_seconds()
        return max(0.0, remaining)


class RapidFireGadget(Gadget):
    def __init__(self):
        super().__init__("rapid_fire", "⚡ Ускорение", "Сила клика ×2 на 10 секунд", 50000, 'coins', 60)
        self._orig = 1

    def activate(self, app):
        if self.active:
            return False
        self.active = True
        self._orig = app.click_power
        app.click_power = int(app.click_power * 2)
        app.gadget_effect_text = "⚡ УСКОРЕНИЕ ×2 АКТИВНО!"
        Clock.schedule_once(lambda dt: self._deactivate(app), 10)
        return True

    def _deactivate(self, app):
        self.active = False
        app.click_power = self._orig
        app.gadget_effect_text = ""
        self.last_used = datetime.now()


class LuckyStrikeGadget(Gadget):
    def __init__(self):
        super().__init__("lucky_strike", "🍀 Удачный удар", "Следующий клик ×10 монет", 150000, 'coins', 45)

    def activate(self, app):
        if self.active:
            return False
        self.active = True
        app.next_click_multiplier = 10
        app.gadget_effect_text = "🍀 СЛЕДУЮЩИЙ УДАР ×10!"
        self.last_used = datetime.now()
        return True

    def deactivate(self, app):
        self.active = False
        app.next_click_multiplier = 1
        app.gadget_effect_text = ""


class CoinMagnetGadget(Gadget):
    def __init__(self):
        super().__init__("coin_magnet", "🧲 Магнит", "Автоклики каждую секунду 5 раз", 300000, 'coins', 90)
        self._events = []

    def activate(self, app):
        if self.active:
            return False
        self.active = True
        app.gadget_effect_text = "🧲 МАГНИТ АКТИВЕН!"
        for i in range(5):
            e = Clock.schedule_once(lambda dt: self._auto(app), i + 0.5)
            self._events.append(e)
        Clock.schedule_once(lambda dt: self._deactivate(app), 5.5)
        self.last_used = datetime.now()
        return True

    def _auto(self, app):
        if self.active:
            app.coins += app.click_power

    def _deactivate(self, app):
        self.active = False
        app.gadget_effect_text = ""
        for e in self._events:
            e.cancel()
        self._events.clear()


class TimeWarpGadget(Gadget):
    def __init__(self):
        super().__init__("time_warp", "⏰ Временная петля", "Моментально +1 уровень пасса", 80, 'crystals', 300)

    def activate(self, app):
        xp_gain = app.bp_xp_needed - app.bp_xp
        if xp_gain > 0:
            app.bp_xp += xp_gain
            app.check_level_up()
            self.last_used = datetime.now()
            return True
        return False


class CrystalRainGadget(Gadget):
    def __init__(self):
        super().__init__("crystal_rain", "💎 Дождь кристаллов", "Получить 20-50 кристаллов", 120, 'crystals', 120)

    def activate(self, app):
        amount = random.randint(20, 50)
        app.crystals += amount
        self.last_used = datetime.now()
        return True


# ========== ПАССИВКИ ==========
class Passive:
    __slots__ = ('id', 'name', 'description', 'price', 'price_type', 'unlocked')
    def __init__(self, pid, name, description, price, price_type='coins'):
        self.id = pid
        self.name = name
        self.description = description
        self.price = price
        self.price_type = price_type
        self.unlocked = False

    def apply_effect(self, app, value):
        return value


class ComboMasterPassive(Passive):
    def __init__(self):
        super().__init__("combo_master", "🎯 Мастер комбо", "Каждый 5-й клик даёт ×2 монет", 500000, 'coins')
        self._counter = 0

    def apply_effect(self, app, coins):
        self._counter += 1
        if self._counter >= 5:
            self._counter = 0
            return coins * 2
        return coins


class RhythmMasterPassive(Passive):
    def __init__(self):
        super().__init__("rhythm_master", "🎵 Мастер ритма", "Клики через 0.5–1 с дают ×1.3", 750000, 'coins')
        self._last = None

    def apply_effect(self, app, coins):
        now = datetime.now()
        if self._last:
            interval = (now - self._last).total_seconds()
            if 0.5 <= interval <= 1.0:
                coins = int(coins * 1.3)
        self._last = now
        return coins


class CriticalStrikePassive(Passive):
    def __init__(self):
        super().__init__("critical_strike", "⚔️ Критический удар", "20% шанс ×3 монет", 1000000, 'coins')

    def apply_effect(self, app, coins):
        if random.random() < 0.2:
            return coins * 3
        return coins


# ========== ЕЖЕДНЕВНЫЕ НАГРАДЫ ==========
class DailyRewardSystem:
    REWARDS = {
        1: {"coins": 1000, "xp": 50, "special": None},
        2: {"coins": 2000, "xp": 100, "special": None},
        3: {"coins": 5000, "xp": 200, "special": "small_chest"},
        4: {"coins": 10000, "xp": 300, "special": None},
        5: {"coins": 20000, "xp": 500, "special": None},
        6: {"coins": 50000, "xp": 800, "special": "big_chest"},
        7: {"coins": 100000, "xp": 1000, "special": "mega_chest"},
    }

    def __init__(self):
        self.last_claim_date = None
        self.streak = 0

    def can_claim(self):
        if self.last_claim_date is None:
            return True
        return datetime.now().date() > self.last_claim_date

    def claim(self, app):
        if not self.can_claim():
            return False, "Уже получено сегодня!"

        today = datetime.now().date()
        if self.last_claim_date and (today - self.last_claim_date).days == 1:
            self.streak = min(self.streak + 1, 7)
        else:
            self.streak = 1

        reward = self.REWARDS[self.streak]
        app.coins += reward["coins"]
        app.bp_xp += reward["xp"]

        msg = f"День {self.streak}! +{reward['coins']} 🪙 +{reward['xp']} XP"

        if reward["special"]:
            chest_map = {"small_chest": "обычный", "big_chest": "большой", "mega_chest": "мегаящик"}
            app._apply_chest_loot(app.get_chest_loot(chest_map[reward["special"]]))
            msg += f" + СУНДУК!"

        app.check_level_up()
        self.last_claim_date = today
        app.save_progress()
        return True, msg


# ========== ВИДЖЕТЫ ==========
class SpiralRays(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angle = 0
        Clock.schedule_interval(self._update, 1 / 60)

    def _update(self, dt):
        self.angle = (self.angle + 0.3) % 360
        self.canvas.before.clear()
        with self.canvas.before:
            PushMatrix()
            Rotate(angle=self.angle, origin=self.center)
            for i in range(12):  # уменьшено с 16 для оптимизации
                a = math.radians(i * 30)
                Color(0, 0.6, 1, 0.12)
                Line(points=[self.center_x, self.center_y,
                             self.center_x + math.cos(a) * 1000,
                             self.center_y + math.sin(a) * 1000], width=3)
            PopMatrix()


class GlowEffect(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._phase = 0
        Clock.schedule_interval(self._tick, 1 / 60)

    def _tick(self, dt):
        self._phase = (self._phase + dt * 2) % (2 * math.pi)
        self.canvas.clear()
        alpha = 0.15 + 0.12 * math.sin(self._phase)
        with self.canvas:
            for i in range(3):  # уменьшено с 4 для оптимизации
                r_extra = i * 12
                Color(0, 0.7, 1, alpha * (1 - i * 0.2))
                r = self.width / 2 + r_extra
                Ellipse(pos=(self.center_x - r, self.center_y - r),
                        size=(r * 2, r * 2))


class ClickableKesha(ButtonBehavior, Widget):
    skin_path = StringProperty('')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (280, 280)  # уменьшено с 310
        self._error_texture = None
        self.bind(pos=self._draw, size=self._draw, skin_path=self._draw)
        Clock.schedule_once(self._draw, 0)

    def _create_error_texture(self, filename):
        try:
            from PIL import Image, ImageDraw
            import io
            img = Image.new('RGBA', (280, 280), (80, 40, 100, 255))
            draw = ImageDraw.Draw(img)
            draw.rectangle([5, 5, 275, 275], outline=(255, 80, 80, 255), width=3)
            draw.text((40, 80), "❌ ФАЙЛ НЕ НАЙДЕН", fill=(255, 100, 100, 255))
            draw.text((40, 120), f"📁 {filename}", fill=(255, 200, 100, 255))
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            from kivy.core.image import Image as CoreImage
            return CoreImage(img_bytes, ext='png').texture
        except:
            return None

    def _draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            p = self.skin_path
            if p and os.path.exists(p):
                Color(1, 1, 1, 1)
                Ellipse(source=p, pos=self.pos, size=self.size)
                Color(0, 0.9, 0.3, 0.9)
                Line(circle=(self.center_x, self.center_y, self.width / 2), width=3)
            else:
                filename = os.path.basename(p) if p else "неизвестно"
                error_texture = self._create_error_texture(filename)
                if error_texture:
                    Color(1, 1, 1, 1)
                    Rectangle(texture=error_texture, pos=self.pos, size=self.size)
                else:
                    Color(0.5, 0.2, 0.6, 1)
                    Rectangle(pos=self.pos, size=self.size)
                alpha = 0.5 + 0.5 * math.sin(datetime.now().timestamp() * 4)
                Color(1, 0.2, 0.2, alpha)
                Line(circle=(self.center_x, self.center_y, self.width / 2 - 2), width=3)
                Color(1, 0.8, 0, 0.8)
                Line(circle=(self.center_x, self.center_y, self.width / 2 - 5), width=2)

    def on_press(self):
        anim = (Animation(size=(250, 250), duration=0.06, t='out_quad') +
                Animation(size=(280, 280), duration=0.12, t='in_back'))
        anim.start(self)
        app = App.get_running_app()
        if app:
            app._spawn_click_particles(self.center_x, self.center_y)


class SkinArrow(ButtonBehavior, Widget):
    def __init__(self, direction='right', **kwargs):
        super().__init__(**kwargs)
        self.direction = direction
        self.size_hint = (None, None)
        self.size = (50, 50)
        self.bind(pos=self._draw, size=self._draw)
        Clock.schedule_once(self._draw, 0)

    def _draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(0.15, 0.15, 0.25, 0.85)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[8])
            Color(0, 0.8, 1, 1)
            Line(rounded_rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2, 7), width=1.5)
            cx, cy = self.center_x, self.center_y
            s = 12
            Color(1, 1, 1, 1)
            if self.direction == 'right':
                pts = [cx - s * 0.6, cy - s, cx - s * 0.6, cy + s, cx + s * 0.8, cy]
            else:
                pts = [cx + s * 0.6, cy - s, cx + s * 0.6, cy + s, cx - s * 0.8, cy]
            Mesh(vertices=pts, indices=[0, 1, 2], mode='triangles')


class FloatingText(Label):
    def __init__(self, text, color, pos, font_size='18sp', **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.color = color
        self.pos = (pos[0] - 60, pos[1])
        self.font_size = font_size
        self.size_hint = (None, None)
        self.size = (120, 35)
        self.bold = True
        anim = Animation(y=pos[1] + 80, opacity=0, duration=0.8, t='out_quad')
        anim.bind(on_complete=lambda *_: self.parent.remove_widget(self) if self.parent else None)
        anim.start(self)


class ClickParticle(Widget):
    def __init__(self, x, y, **kwargs):
        super().__init__(**kwargs)
        angle = random.uniform(0, math.tau)
        spd = random.uniform(60, 200)
        self._vx = math.cos(angle) * spd
        self._vy = math.sin(angle) * spd
        self._life = random.uniform(0.3, 0.6)
        self._maxl = self._life
        self._r = random.uniform(3, 7)
        self._col = random.choice([(1, 0.9, 0.2, 1), (0, 0.8, 1, 1), (1, 0.4, 0.8, 1)])
        self.size_hint = (None, None)
        self.size = (1, 1)
        self.pos = (x, y)
        Clock.schedule_interval(self._tick, 1 / 60)

    def _tick(self, dt):
        self._life -= dt
        if self._life <= 0 or self.parent is None:
            Clock.unschedule(self._tick)
            if self.parent:
                self.parent.remove_widget(self)
            return
        self.x += self._vx * dt
        self.y += self._vy * dt
        self._vy -= 300 * dt
        alpha = self._life / self._maxl
        self.canvas.clear()
        with self.canvas:
            Color(*self._col[:3], alpha * self._col[3])
            Ellipse(pos=(self.x - self._r, self.y - self._r), size=(self._r * 2, self._r * 2))


class AnimatedChest(Widget):
    def __init__(self, chest_type="обычный", **kwargs):
        super().__init__(**kwargs)
        self.chest_type = chest_type
        self.is_open = False
        self.lid_offset = 0
        self.size_hint = (None, None)
        self.size = (160, 160)
        self._phase = 0
        Clock.schedule_interval(self._tick, 1 / 60)
        Clock.schedule_once(self._draw, 0)
        self.bind(pos=self._draw, size=self._draw)

    def _tick(self, dt):
        self._phase = (self._phase + dt * 4) % (2 * math.pi)
        if not self.is_open:
            self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        colors = {
            "обычный": [(0.65, 0.42, 0.18, 1), (0.80, 0.55, 0.28, 1)],
            "большой": [(0.25, 0.55, 0.90, 1), (0.45, 0.72, 1.00, 1)],
            "мегаящик": [(0.75, 0.20, 0.85, 1), (1.00, 0.50, 1.00, 1)],
        }
        c1, c2 = colors.get(self.chest_type, colors["обычный"])
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*c1)
            RoundedRectangle(pos=(x, y), size=(w, h * 0.65), radius=[8, 8, 12, 12])
            Color(1, 0.8, 0, 1)
            Rectangle(pos=(x, y + h * 0.55), size=(w, h * 0.07))
            Color(*c2)
            lid_y = y + h * 0.62 + self.lid_offset
            RoundedRectangle(pos=(x, lid_y), size=(w, h * 0.38), radius=[12, 12, 4, 4])
            Color(1, 0.85, 0, 1)
            lock_r = w * 0.12
            Ellipse(pos=(x + w / 2 - lock_r, y + h * 0.52 - lock_r),
                    size=(lock_r * 2, lock_r * 2))
            if not self.is_open:
                glow = 0.12 + 0.08 * math.sin(self._phase)
                Color(*c2[:3], glow)
                gr = w * 0.55
                Ellipse(pos=(x + w / 2 - gr, y + h / 2 - gr), size=(gr * 2, gr * 2))

    def open_animation(self, callback=None):
        self.is_open = True
        anim = (Animation(lid_offset=50, duration=0.25, t='out_back') +
                Animation(lid_offset=60, duration=0.1))
        anim.bind(on_progress=lambda *_: self._draw())
        anim.start(self)
        if callback:
            Clock.schedule_once(lambda dt: callback(), 0.4)


# ========== ЭКРАНЫ ==========
class LoadingScreen(Screen):
    progress = NumericProperty(0)
    status = StringProperty("Подготовка…")

    def on_enter(self):
        Clock.schedule_once(self._start, 0.3)

    def _start(self, dt):
        missing = [n for n in SKIN_URLS if not os.path.exists(os.path.join(SKINS_DIR, n))]
        if not missing:
            self._finish()
            return
        self.status = f"Загружаем {len(missing)} скин(ов)…"
        def worker():
            total = len(missing)
            for i, name in enumerate(missing, 1):
                url = SKIN_URLS[name]
                dest = os.path.join(SKINS_DIR, name)
                try:
                    import urllib.request
                    urllib.request.urlretrieve(url, dest)
                except Exception as e:
                    print(f"[DL] {name}: {e}")
                Clock.schedule_once(lambda dt, p=i/total*100: setattr(self, 'progress', p), 0)
            Clock.schedule_once(lambda dt: self._finish(), 0.3)
        threading.Thread(target=worker, daemon=True).start()

    def _finish(self):
        self.progress = 100
        self.status = "Готово! ✓"
        Clock.schedule_once(lambda dt: self._go(), 0.5)

    def _go(self):
        app = App.get_running_app()
        app.load_progress()
        app.load_music()
        self.manager.current = 'game'


class GameScreen(Screen):
    def on_kesha_click(self):
        app = App.get_running_app()
        coins = app.click_power
        for passive in app.unlocked_passives:
            coins = passive.apply_effect(app, coins)
        if app.next_click_multiplier > 1:
            coins *= app.next_click_multiplier
            for g in app.available_gadgets:
                if g.id == "lucky_strike" and g.active:
                    g.deactivate(app)
        app.coins += coins
        app.bp_xp += 1
        app.check_level_up()
        app.show_floating_text(f"+{app.format_number(coins)} 🪙", (1, 1, 0.2, 1),
                               pos=(Window.width * 0.5, Window.height * 0.46))
        app.save_progress()

    def open_builds(self):
        self.manager.current = 'builds'

    def open_daily(self):
        self.manager.current = 'daily'

    def open_settings(self):
        self.manager.current = 'settings'


class BuildsScreen(Screen):
    def on_pre_enter(self):
        self._refresh()

    def _refresh(self):
        self.update_gadgets()
        self.update_passives()

    def update_gadgets(self):
        app = App.get_running_app()
        grid = self.ids.get('gadgets_grid')
        if not grid:
            return
        grid.clear_widgets()
        for g in app.available_gadgets:
            owned = g.id in app.owned_gadgets
            cd = g.get_cooldown_remaining()
            if not owned:
                col = (0.28, 0.28, 0.50, 1)
                txt = f"{g.name}\n{g.description}\n\n💰 {app.format_number(g.price)} {g.price_type}"
            elif cd > 0:
                col = (0.40, 0.40, 0.40, 1)
                txt = f"{g.name}\n⌛ {app.format_gadget_cooldown(cd)}"
            else:
                col = (0.15, 0.65, 0.20, 1)
                txt = f"{g.name}\n▶ ИСПОЛЬЗОВАТЬ"
            btn = Button(text=txt, size_hint_y=None, height=100, background_color=col, font_size='14sp')
            if not owned:
                btn.bind(on_release=lambda _, gg=g: app.buy_gadget(gg))
            elif cd <= 0:
                btn.bind(on_release=lambda _, gg=g: app.use_gadget(gg))
            else:
                btn.disabled = True
            grid.add_widget(btn)

    def update_passives(self):
        app = App.get_running_app()
        grid = self.ids.get('passives_grid')
        if not grid:
            return
        grid.clear_widgets()
        for p in app.available_passives:
            owned = p.id in app.owned_passives
            col = (0.15, 0.60, 0.15, 1) if owned else (0.28, 0.28, 0.50, 1)
            txt = (f"{p.name}\n✅ АКТИВНА" if owned else
                   f"{p.name}\n{p.description}\n\n💰 {app.format_number(p.price)} {p.price_type}")
            btn = Button(text=txt, size_hint_y=None, height=100, background_color=col, font_size='14sp', disabled=owned)
            if not owned:
                btn.bind(on_release=lambda _, pp=p: app.buy_passive(pp))
            grid.add_widget(btn)


class DailyScreen(Screen):
    def update_daily_info(self):
        app = App.get_running_app()
        daily = app.daily_rewards
        sl = self.ids.get('streak_label')
        if sl:
            sl.text = f"🔥 Серия: {daily.streak} из 7 дней"
        st = self.ids.get('status_label')
        if st:
            if daily.can_claim():
                st.text = "✅ ГОТОВО К ПОЛУЧЕНИЮ!"
                st.color = (0.3, 1, 0.3, 1)
            else:
                st.text = "⏳ УЖЕ ПОЛУЧЕНО СЕГОДНЯ"
                st.color = (1, 0.5, 0.2, 1)
        grid = self.ids.get('rewards_grid')
        if not grid:
            return
        grid.clear_widgets()
        for day in range(1, 8):
            r = daily.REWARDS[day]
            done = day <= daily.streak
            col = (0.15, 0.60, 0.15, 1) if done else (0.22, 0.22, 0.38, 1)
            special_str = {"small_chest": "📦", "big_chest": "🎁", "mega_chest": "🌟"}.get(r["special"], "")
            txt = f"День {day}\n+{app.format_number(r['coins'])} 🪙  +{r['xp']} XP {special_str}"
            if done:
                txt = "✓  " + txt
            btn = Button(text=txt, size_hint_y=None, height=75, background_color=col, font_size='13sp')
            grid.add_widget(btn)

    def claim_reward(self):
        app = App.get_running_app()
        success, msg = app.daily_rewards.claim(app)
        color = (0.3, 1, 0.3, 1) if success else (1, 0.3, 0.3, 1)
        app.show_floating_text(msg, color, pos=(Window.width * 0.5, Window.height * 0.7))
        self.update_daily_info()


class SettingsScreen(Screen):
    music_vol = NumericProperty(0.5)
    sfx_vol = NumericProperty(1.0)

    def on_pre_enter(self):
        app = App.get_running_app()
        self.music_vol = app.music_volume
        self.sfx_vol = app.sfx_volume

    def set_music(self, val):
        app = App.get_running_app()
        app.music_volume = val
        if app.sound:
            app.sound.volume = val

    def set_sfx(self, val):
        app = App.get_running_app()
        app.sfx_volume = val

    def reload_skins(self):
        app = App.get_running_app()
        for name in SKIN_URLS:
            p = os.path.join(SKINS_DIR, name)
            if os.path.exists(p):
                os.remove(p)
        self.manager.current = 'loading'


class ShopScreen(Screen):
    pass


class BpScreen(Screen):
    def on_pre_enter(self):
        app = App.get_running_app()
        app.update_premium_btn_color()
        self.update_rewards()

    def update_rewards(self):
        app = App.get_running_app()
        for grid_id, getter in [('free_rewards_grid', app.get_free_rewards),
                                 ('premium_rewards_grid', app.get_premium_rewards)]:
            grid = self.ids.get(grid_id)
            if not grid:
                continue
            grid.clear_widgets()
            is_premium = (grid_id == 'premium_rewards_grid')
            for level, reward_text in getter():
                unlocked = app.bp_level >= level and (not is_premium or app.bp_premium)
                col = (1, 1, 1, 1) if unlocked else (0.45, 0.45, 0.45, 0.65)
                container = BoxLayout(orientation='vertical', size_hint_y=None, height=50, spacing=2)
                container.add_widget(Label(text=f"Ур. {level}", font_size='12sp',
                    color=(0.6, 0.8, 1, 1) if not is_premium else (0.9, 0.6, 0.1, 1)))
                container.add_widget(Label(text=reward_text, font_size='11sp', color=col))
                grid.add_widget(container)


class ChestScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._chest_widget = None
        self._loot = []

    def open_chest(self, chest_type):
        app = App.get_running_app()
        self._loot = app.get_chest_loot(chest_type)
        app._apply_chest_loot(self._loot)
        app.save_progress()
        container = self.ids.get('chest_container')
        if container:
            container.clear_widgets()
            self._chest_widget = AnimatedChest(chest_type=chest_type, pos_hint={'center_x': .5, 'center_y': .5})
            container.add_widget(self._chest_widget)
            self._chest_widget.open_animation(self._show_loot)

    def _show_loot(self):
        grid = self.ids.get('loot_grid')
        if not grid:
            return
        grid.clear_widgets()
        icons = {'coins': '🪙', 'crystals': '💎', 'click_power': '👆', 'xp': '📊', 'skin': '👕', 'gadget': '🔧', 'passive': '✨'}
        for item in self._loot:
            row = BoxLayout(size_hint_y=None, height=45, spacing=8, padding=[8, 4])
            row.add_widget(Label(text=icons.get(item['type'], '📦'), font_size='22sp', size_hint_x=0.2))
            row.add_widget(Label(text=item['description'], font_size='15sp',
                                 color=(1, 1, 0, 1) if item['type'] == 'skin' else (1, 1, 1, 1),
                                 halign='left', valign='middle', text_size=(self.width * 0.65, None)))
            grid.add_widget(row)

    def close_chest(self):
        if self._chest_widget and self._chest_widget.parent:
            self._chest_widget.parent.remove_widget(self._chest_widget)
        self._chest_widget = None
        self.manager.current = 'game'


class DevScreen(Screen):
    def __init__(self, logger, **kwargs):
        super().__init__(**kwargs)
        self.logger = logger
        layout = BoxLayout(orientation='vertical', padding=10)
        layout.add_widget(Label(text="[b]DEV ПАНЕЛЬ[/b]", font_size='24sp', markup=True, size_hint_y=0.08))
        btn_layout = BoxLayout(size_hint_y=0.08, spacing=8)
        check_btn = Button(text="Проверить файлы")
        check_btn.bind(on_release=self.check_files)
        clear_btn = Button(text="Очистить логи")
        clear_btn.bind(on_release=self.clear_logs)
        btn_layout.add_widget(check_btn)
        btn_layout.add_widget(clear_btn)
        layout.add_widget(btn_layout)
        self.log_display = TextInput(readonly=True, font_size='9sp', size_hint_y=0.7,
                                      background_color=(0.05, 0.05, 0.12, 1))
        layout.add_widget(self.log_display)
        back_btn = Button(text="◀ НАЗАД", size_hint_y=0.08, background_color=(0.7, 0.2, 0.2, 1))
        back_btn.bind(on_release=lambda x: setattr(self.manager, 'current', 'game'))
        layout.add_widget(back_btn)
        self.add_widget(layout)
        self.update_logs()

    def update_logs(self):
        self.log_display.text = self.logger.get_logs()

    def check_files(self, instance):
        self.logger.add("Проверка файлов...")
        for skin in ['kesha.png', 'kesha2.png', 'kesha3.png']:
            if os.path.exists(f'skins/{skin}'):
                self.logger.add(f"✅ {skin} найден в skins/")
            elif os.path.exists(skin):
                self.logger.add(f"✅ {skin} найден в корне")
            else:
                self.logger.add(f"❌ {skin} НЕ НАЙДЕН!", "WARNING")
        self.update_logs()

    def clear_logs(self, instance):
        self.logger.clear()
        self.update_logs()

    def on_enter(self):
        self.update_logs()


# ========== ОСНОВНОЕ ПРИЛОЖЕНИЕ ==========
class KharkivClickerApp(App):
    coins = NumericProperty(0)
    crystals = NumericProperty(0)
    click_power = NumericProperty(1)
    bp_level = NumericProperty(1)
    bp_xp = NumericProperty(0)
    bp_xp_needed = NumericProperty(100)
    bp_premium = BooleanProperty(False)
    premium_btn_color = ListProperty([0.9, 0.6, 0.1, 1])
    owned_skins = ListProperty(['kesha.png'])
    current_skin_index = NumericProperty(0)
    show_skin_arrows = BooleanProperty(False)
    one_time_purchases = ListProperty([])
    owned_gadgets = ListProperty([])
    owned_passives = ListProperty([])
    gadget_active = BooleanProperty(False)
    gadget_effect_text = StringProperty("")
    next_click_multiplier = NumericProperty(1)
    version_text = StringProperty(f"Версия: {VERSION}")
    sfx_volume = NumericProperty(1.0)
    music_volume = NumericProperty(0.5)

    save_file = "save_clicker.json"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sound = None
        self.daily_rewards = DailyRewardSystem()
        self.unlocked_passives = []
        self.dev_logger = DevLogger()
        self.available_gadgets = [RapidFireGadget(), LuckyStrikeGadget(), CoinMagnetGadget(), TimeWarpGadget(), CrystalRainGadget()]
        self.available_passives = [ComboMasterPassive(), RhythmMasterPassive(), CriticalStrikePassive()]
        Clock.schedule_interval(lambda dt: self.save_progress(), 60)  # реже сохраняем

    def format_number(self, num):
        num = int(num)
        if num >= 1_000_000_000_000: return f"{num/1e12:.1f}T"
        if num >= 1_000_000_000: return f"{num/1e9:.1f}B"
        if num >= 1_000_000: return f"{num/1e6:.1f}M"
        if num >= 1_000: return f"{num/1e3:.1f}K"
        return str(num)

    def format_gadget_cooldown(self, s):
        s = int(s)
        return f"⌛ {s//60}м {s%60}с" if s >= 60 else f"⌛ {s}с"

    def show_floating_text(self, text, color, pos=None):
        if pos is None:
            pos = (Window.width * 0.5, Window.height * 0.5)
        try:
            screen = self.root.get_screen(self.root.current)
            ft = FloatingText(text=text, color=color, pos=pos)
            screen.add_widget(ft)
        except Exception:
            pass

    def _spawn_click_particles(self, cx, cy):
        try:
            screen = self.root.get_screen(self.root.current)
            for _ in range(random.randint(4, 8)):
                screen.add_widget(ClickParticle(cx, cy))
        except Exception:
            pass

    def buy_gadget(self, g):
        if g.id in self.owned_gadgets:
            return
        ok = False
        if g.price_type == 'coins' and self.coins >= g.price:
            self.coins -= g.price
            ok = True
        elif g.price_type == 'crystals' and self.crystals >= g.price:
            self.crystals -= g.price
            ok = True
        if ok:
            self.owned_gadgets.append(g.id)
            self.save_progress()
            self.show_floating_text(f"🔧 Куплен: {g.name}!", (0.3, 1, 0.3, 1))
            self._refresh_builds()

    def use_gadget(self, g):
        if g.id not in self.owned_gadgets:
            return
        if g.can_use(self):
            g.activate(self)
            self.save_progress()
            self._refresh_builds()
        else:
            rem = g.get_cooldown_remaining()
            self.show_floating_text(f"⌛ {self.format_gadget_cooldown(rem)}", (1, 0.5, 0, 1))

    def buy_passive(self, p):
        if p.id in self.owned_passives:
            return
        ok = False
        if p.price_type == 'coins' and self.coins >= p.price:
            self.coins -= p.price
            ok = True
        elif p.price_type == 'crystals' and self.crystals >= p.price:
            self.crystals -= p.price
            ok = True
        if ok:
            self.owned_passives.append(p.id)
            p.unlocked = True
            self.unlocked_passives.append(p)
            self.save_progress()
            self.show_floating_text(f"✨ Активна: {p.name}!", (0.3, 1, 0.3, 1))
            self._refresh_builds()

    def _refresh_builds(self):
        try:
            if self.root.current == 'builds':
                self.root.get_screen('builds')._refresh()
        except Exception:
            pass

    def _current_skin_path(self):
        idx = max(0, min(self.current_skin_index, len(self.owned_skins) - 1))
        return skin_path(self.owned_skins[idx])

    def next_skin(self):
        if len(self.owned_skins) > 1:
            self.current_skin_index = (self.current_skin_index + 1) % len(self.owned_skins)
            self._update_kesha_skin()

    def prev_skin(self):
        if len(self.owned_skins) > 1:
            self.current_skin_index = (self.current_skin_index - 1) % len(self.owned_skins)
            self._update_kesha_skin()

    def _update_kesha_skin(self):
        try:
            game = self.root.get_screen('game')
            for w in game.walk():
                if isinstance(w, ClickableKesha):
                    w.skin_path = self._current_skin_path()
                    break
        except Exception:
            pass

    def buy_skin(self, name, cost):
        if self.crystals >= cost and name not in self.owned_skins:
            self.crystals -= cost
            self.owned_skins.append(name)
            self.show_skin_arrows = len(self.owned_skins) > 1
            self.save_progress()
            self.show_floating_text(f"👕 Куплен скин: {name}!", (1, 0.7, 0, 1))
            return True
        return False

    def get_chest_loot(self, chest_type):
        loot = []
        params = {
            "обычный": dict(n=(1,2), coins=(1000,5000), cr=(1,3), cp=(1,3), xp=(10,30), sg=0.05, gg=0.05, pg=0.03),
            "большой": dict(n=(2,3), coins=(5000,15000), cr=(3,8), cp=(3,8), xp=(30,80), sg=0.15, gg=0.15, pg=0.10),
            "мегаящик": dict(n=(3,4), coins=(15000,50000), cr=(8,20), cp=(8,20), xp=(80,200), sg=0.30, gg=0.30, pg=0.20),
        }.get(chest_type, dict(n=(1,2), coins=(500,2000), cr=(1,2), cp=(1,2), xp=(5,20), sg=0.02, gg=0.02, pg=0.01))
        num = random.randint(*params['n'])
        for _ in range(num):
            if random.random() < params['gg']:
                avail = [g for g in self.available_gadgets if g.id not in self.owned_gadgets]
                if avail:
                    g = random.choice(avail)
                    self.owned_gadgets.append(g.id)
                    loot.append({'type': 'gadget', 'description': f"ГАДЖЕТ: {g.name}!"})
                    continue
            if random.random() < params['pg']:
                avail = [p for p in self.available_passives if p.id not in self.owned_passives]
                if avail:
                    p = random.choice(avail)
                    self.owned_passives.append(p.id)
                    p.unlocked = True
                    self.unlocked_passives.append(p)
                    loot.append({'type': 'passive', 'description': f"ПАССИВКА: {p.name}!"})
                    continue
            if random.random() < params['sg']:
                avail = [s for s in ['kesha2.png', 'kesha3.png'] if s not in self.owned_skins]
                if avail:
                    s = random.choice(avail)
                    self.owned_skins.append(s)
                    self.show_skin_arrows = len(self.owned_skins) > 1
                    loot.append({'type': 'skin', 'description': f"СКИН: {s}!"})
                    continue
            t = random.choice(['coins', 'crystals', 'click_power', 'xp'])
            if t == 'coins':
                a = random.randint(*params['coins'])
                loot.append({'type': 'coins', 'description': f"+{self.format_number(a)} монет"})
            elif t == 'crystals':
                a = random.randint(*params['cr'])
                loot.append({'type': 'crystals', 'description': f"+{a} 💎"})
            elif t == 'click_power':
                a = random.randint(*params['cp'])
                loot.append({'type': 'click_power', 'description': f"+{a} к клику"})
            else:
                a = random.randint(*params['xp'])
                loot.append({'type': 'xp', 'description': f"+{a} XP"})
        return loot

    def _apply_chest_loot(self, loot):
        for item in loot:
            t = item['type']
            if t == 'coins':
                try:
                    val = item['description'].split('+')[1].split()[0]
                    if 'K' in val:
                        self.coins += int(float(val.replace('K', '')) * 1000)
                    elif 'M' in val:
                        self.coins += int(float(val.replace('M', '')) * 1000000)
                    else:
                        self.coins += int(val)
                except:
                    pass
            elif t == 'crystals':
                try:
                    self.crystals += int(''.join(filter(str.isdigit, item['description'])))
                except:
                    pass
            elif t == 'click_power':
                try:
                    self.click_power += int(''.join(filter(str.isdigit, item['description'])))
                except:
                    pass
            elif t == 'xp':
                try:
                    self.bp_xp += int(''.join(filter(str.isdigit, item['description'])))
                    self.check_level_up()
                except:
                    pass

    def buy_chest_with_crystals(self, chest_type, cost, _name):
        if self.crystals >= cost:
            self.crystals -= cost
            screen = self.root.get_screen('chest')
            screen.open_chest(chest_type)
            self.root.current = 'chest'
            self.save_progress()

    def buy_one_time_item(self, item_id, cost_type, cost, reward_fn):
        if item_id in self.one_time_purchases:
            return
        ok = False
        if cost_type == 'coins' and self.coins >= cost:
            self.coins -= cost
            ok = True
        elif cost_type == 'crystals' and self.crystals >= cost:
            self.crystals -= cost
            ok = True
        if ok:
            self.one_time_purchases.append(item_id)
            if reward_fn:
                reward_fn()
            self.save_progress()

    def convert_coins_to_crystals(self, coins, cr):
        self.crystals += cr

    def check_level_up(self):
        while self.bp_xp >= self.bp_xp_needed:
            self.bp_xp -= self.bp_xp_needed
            self.bp_level += 1
            self.bp_xp_needed = int(100 * 1.4 ** (self.bp_level - 1))
            self._give_level_rewards()
            self.show_floating_text(f"🏆 УРОВЕНЬ {self.bp_level}!", (1, 0.8, 0, 1))

    def _give_level_rewards(self):
        free_map = {1:5, 3:10, 5:20, 7:30, 10:50, 13:75, 15:100, 18:150, 20:200}
        self.click_power += free_map.get(self.bp_level, 0)
        if self.bp_premium:
            prem_coins = {2:500, 6:1000, 9:2000, 12:5000, 16:10000}
            prem_cp = {4:15, 8:25, 11:50, 14:100, 17:150, 20:35000}
            self.coins += prem_coins.get(self.bp_level, 0)
            self.click_power += prem_cp.get(self.bp_level, 0)
            if self.bp_level == 19 and 'kesha3.png' not in self.owned_skins:
                self.owned_skins.append('kesha3.png')
                self.show_skin_arrows = True

    def buy_chest(self, price, cp):
        if self.coins >= price:
            self.coins -= price
            self.click_power += cp
            self.save_progress()

    def buy_xp(self, price, xp):
        if self.coins >= price:
            self.coins -= price
            self.bp_xp += xp
            self.check_level_up()
            self.save_progress()

    def buy_premium_pass(self):
        price = 2_500_000_000
        if self.coins >= price and not self.bp_premium:
            self.coins -= price
            self.bp_premium = True
            self.click_power += 1000
            self.update_premium_btn_color()
            self.save_progress()

    def update_premium_btn_color(self):
        self.premium_btn_color = [0.3, 0.3, 0.3, 1] if self.bp_premium else [0.9, 0.6, 0.1, 1]

    def get_free_rewards(self):
        rows = []
        for lv in range(1, 21):
            bonus = {1:"+5 к клику", 3:"+10 к клику", 5:"+20 к клику", 7:"+30 к клику",
                     10:"+50 к клику", 13:"+75 к клику", 15:"+100 к клику", 18:"+150 к клику", 20:"+200 к клику"}
            rows.append((lv, bonus.get(lv, f"+{lv} к клику" if lv%2 else f"+{lv*2} монет")))
        return rows

    def get_premium_rewards(self):
        rows = []
        pm = {2:"+500🪙", 4:"+15 к клику", 6:"+1K🪙", 8:"+25 к клику", 9:"+2K🪙",
              11:"+50 к клику", 12:"+5K🪙", 14:"+100 к клику", 16:"+10K🪙",
              17:"+150 к клику", 19:"Скин🎭", 20:"+35K к клику"}
        for lv in range(1, 21):
            rows.append((lv, pm.get(lv, f"+{lv*5} к клику")))
        return rows

    def save_progress(self):
        data = {
            "coins": self.coins, "crystals": self.crystals,
            "click_power": self.click_power,
            "bp_level": self.bp_level, "bp_xp": self.bp_xp,
            "bp_xp_needed": self.bp_xp_needed, "bp_premium": self.bp_premium,
            "owned_skins": list(self.owned_skins),
            "current_skin_index": self.current_skin_index,
            "one_time_purchases": list(self.one_time_purchases),
            "owned_gadgets": list(self.owned_gadgets),
            "owned_passives": list(self.owned_passives),
            "daily_last_claim": self.daily_rewards.last_claim_date.isoformat() if self.daily_rewards.last_claim_date else None,
            "daily_streak": self.daily_rewards.streak,
            "music_volume": self.music_volume,
            "sfx_volume": self.sfx_volume,
            "save_date": datetime.now().isoformat(),
        }
        try:
            with open(self.save_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"[SAVE] {e}")

    def load_progress(self):
        if not os.path.exists(self.save_file):
            return
        try:
            with open(self.save_file, "r", encoding="utf-8") as f:
                d = json.load(f)
            self.coins = d.get("coins", 0)
            self.crystals = d.get("crystals", 0)
            self.click_power = d.get("click_power", 1)
            self.bp_level = d.get("bp_level", 1)
            self.bp_xp = d.get("bp_xp", 0)
            self.bp_xp_needed = d.get("bp_xp_needed", 100)
            self.bp_premium = d.get("bp_premium", False)
            self.owned_skins = d.get("owned_skins", ['kesha.png'])
            self.current_skin_index = d.get("current_skin_index", 0)
            self.one_time_purchases = d.get("one_time_purchases", [])
            self.owned_gadgets = d.get("owned_gadgets", [])
            self.owned_passives = d.get("owned_passives", [])
            self.show_skin_arrows = len(self.owned_skins) > 1
            self.music_volume = d.get("music_volume", 0.5)
            self.sfx_volume = d.get("sfx_volume", 1.0)
            dc = d.get("daily_last_claim")
            if dc:
                self.daily_rewards.last_claim_date = datetime.fromisoformat(dc).date()
            self.daily_rewards.streak = d.get("daily_streak", 0)
            self.unlocked_passives = []
            for p in self.available_passives:
                if p.id in self.owned_passives:
                    p.unlocked = True
                    self.unlocked_passives.append(p)
        except Exception as e:
            print(f"[LOAD] {e}")

    def load_music(self):
        for path in ['music.mp3', 'music.wav', 'audio/music.mp3']:
            if os.path.exists(path):
                self.sound = SoundLoader.load(path)
                if self.sound:
                    self.sound.loop = True
                    self.sound.volume = self.music_volume
                    self.sound.play()
                    return

    def build(self):
        Builder.load_string(KV)
        sm = ScreenManager(transition=FadeTransition(duration=0.2))
        sm.add_widget(LoadingScreen(name='loading'))
        sm.add_widget(GameScreen(name='game'))
        sm.add_widget(ShopScreen(name='shop'))
        sm.add_widget(BpScreen(name='bp'))
        sm.add_widget(ChestScreen(name='chest'))
        sm.add_widget(BuildsScreen(name='builds'))
        sm.add_widget(DailyScreen(name='daily'))
        sm.add_widget(SettingsScreen(name='settings'))
        sm.add_widget(DevScreen(self.dev_logger, name='dev'))
        sm.current = 'loading'
        return sm

    def open_telegram(self):
        webbrowser.open('https://t.me/+IdK7v9yblvcyNzBi')

    def on_stop(self):
        if self.sound:
            self.sound.stop()
        self.save_progress()


# ========== KV РАЗМЕТКА ==========
KV = """
<LoadingScreen>:
    canvas.before:
        Color:
            rgba: 0.01, 0.01, 0.06, 1
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        orientation: 'vertical'
        padding: 40
        spacing: 24
        Label:
            text: "КЕША КЛИКЕР"
            font_size: '48sp'
            bold: True
            color: 0, 0.85, 1, 1
            size_hint_y: 0.25
        Label:
            text: "Загрузка..."
            font_size: '20sp'
            color: 0.7, 0.7, 1, 1
            size_hint_y: 0.1
        Label:
            text: root.status
            font_size: '16sp'
            color: 0.6, 0.9, 0.6, 1
            size_hint_y: 0.1
        BoxLayout:
            size_hint_y: 0.07
            padding: [20, 0]
            canvas.before:
                Color:
                    rgba: 0.15, 0.15, 0.25, 1
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [8]
                Color:
                    rgba: 0, 0.8, 1, 1
                RoundedRectangle:
                    pos: self.pos
                    size: root.progress / 100 * self.width, self.height
                    radius: [8]
        Label:
            text: str(int(root.progress)) + " %"
            font_size: '18sp'
            color: 1, 1, 1, 0.8
            size_hint_y: 0.08

<GameScreen>:
    canvas.before:
        Color:
            rgba: 0.01, 0.01, 0.05, 1
        Rectangle:
            pos: self.pos
            size: self.size
    RelativeLayout:
        SpiralRays:
            size_hint: None, None
            size: root.size
            pos: 0, 0

        BoxLayout:
            orientation: 'horizontal'
            size_hint: 1, None
            height: 52
            pos_hint: {'top': 1}
            padding: [10, 6]
            spacing: 8
            canvas.before:
                Color:
                    rgba: 0.05, 0.05, 0.15, 0.92
                Rectangle:
                    pos: self.pos
                    size: self.size
            BoxLayout:
                size_hint_x: 0.35
                canvas.before:
                    Color:
                        rgba: 0.8, 0.6, 0.1, 0.9
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [10]
                Label:
                    text: "💎 " + app.format_number(app.crystals)
                    font_size: '17sp'
                    bold: True
                    color: 0, 0, 0, 1
            Label:
                text: app.format_number(app.coins) + " 🪙"
                font_size: '20sp'
                bold: True
                color: 1, 0.95, 0.3, 1
                size_hint_x: 0.5
            Button:
                text: "⚙"
                font_size: '20sp'
                size_hint_x: 0.15
                background_color: 0.2, 0.2, 0.35, 1
                on_release: root.open_settings()

        Label:
            text: app.gadget_effect_text
            font_size: '15sp'
            bold: True
            color: 1, 0.85, 0, 1
            size_hint: None, None
            size: 300, 32
            pos_hint: {'center_x': 0.5, 'top': 0.88}
            canvas.before:
                Color:
                    rgba: 0, 0, 0, 0.45
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [8]

        FloatLayout:
            size_hint: 1, 0.58
            pos_hint: {'x': 0, 'center_y': 0.5}

            GlowEffect:
                size_hint: None, None
                size: 300, 300
                pos_hint: {'center_x': 0.5, 'center_y': 0.5}

            SkinArrow:
                direction: 'left'
                pos_hint: {'center_x': 0.14, 'center_y': 0.5}
                opacity: 1 if app.show_skin_arrows else 0
                on_release: app.prev_skin()

            ClickableKesha:
                skin_path: app._current_skin_path()
                on_press: root.on_kesha_click()
                pos_hint: {'center_x': 0.5, 'center_y': 0.5}

            SkinArrow:
                direction: 'right'
                pos_hint: {'center_x': 0.86, 'center_y': 0.5}
                opacity: 1 if app.show_skin_arrows else 0
                on_release: app.next_skin()

            Button:
                text: "🔧 БИЛД"
                size_hint: None, None
                size: 80, 80
                pos_hint: {'right': 0.99, 'top': 0.99}
                font_size: '15sp'
                background_color: 0.45, 0.25, 0.75, 1
                on_release: root.open_builds()

        BoxLayout:
            orientation: 'vertical'
            size_hint: 1, None
            height: 150
            pos_hint: {'x': 0, 'y': 0}
            spacing: 6
            padding: [10, 6]
            canvas.before:
                Color:
                    rgba: 0.04, 0.04, 0.14, 0.94
                Rectangle:
                    pos: self.pos
                    size: self.size

            BoxLayout:
                size_hint_y: None
                height: 24
                padding: [4, 0]
                spacing: 5
                Label:
                    text: "Ур." + str(app.bp_level)
                    font_size: '14sp'
                    color: 0.6, 0.8, 1, 1
                    size_hint_x: 0.18
                BoxLayout:
                    canvas.before:
                        Color:
                            rgba: 0.15, 0.15, 0.25, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [6]
                        Color:
                            rgba: 0.2, 0.6, 1, 1
                        RoundedRectangle:
                            pos: self.pos
                            size: (app.bp_xp / max(app.bp_xp_needed, 1)) * self.width, self.height
                            radius: [6]
                Label:
                    text: "⚡ " + app.format_number(app.click_power)
                    font_size: '14sp'
                    color: 0.8, 0.8, 1, 1
                    size_hint_x: 0.3

            BoxLayout:
                size_hint_y: None
                height: 80
                spacing: 6
                Button:
                    text: "🛒 Магазин"
                    font_size: '18sp'
                    background_color: 0.1, 0.5, 0.9, 1
                    on_release: root.manager.current = 'shop'
                Button:
                    text: "📜 Пасс"
                    font_size: '18sp'
                    background_color: 0.9, 0.6, 0.1, 1
                    on_release: root.manager.current = 'bp'
                Button:
                    text: "📅 Ежедн."
                    font_size: '18sp'
                    background_color: 0.2, 0.65, 0.25, 1
                    on_release: root.open_daily()
                Button:
                    text: "📢 ТГК"
                    font_size: '18sp'
                    background_color: 0.15, 0.55, 0.85, 1
                    on_release: app.open_telegram()

<BuildsScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: 12
        spacing: 8
        canvas.before:
            Color:
                rgba: 0.02, 0.02, 0.10, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "⚙️ БИЛД"
            font_size: '26sp'
            bold: True
            color: 0.5, 0.85, 1, 1
            size_hint_y: None
            height: 60

        Label:
            text: "🔧 ГАДЖЕТЫ"
            font_size: '16sp'
            bold: True
            color: 0.5, 1, 0.7, 1
            size_hint_y: None
            height: 28

        ScrollView:
            size_hint_y: 0.38
            GridLayout:
                id: gadgets_grid
                cols: 1
                size_hint_y: None
                height: self.minimum_height
                spacing: 5
                padding: [5, 5]

        Label:
            text: "✨ ПАССИВНЫЕ СПОСОБНОСТИ"
            font_size: '16sp'
            bold: True
            color: 1, 0.85, 0.4, 1
            size_hint_y: None
            height: 28

        ScrollView:
            size_hint_y: 0.38
            GridLayout:
                id: passives_grid
                cols: 1
                size_hint_y: None
                height: self.minimum_height
                spacing: 5
                padding: [5, 5]

        Button:
            text: "◀ НАЗАД"
            size_hint_y: None
            height: 60
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.manager.current = 'game'

<DailyScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: 15
        spacing: 10
        canvas.before:
            Color:
                rgba: 0.02, 0.02, 0.10, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "📅 ЕЖЕДНЕВНЫЕ НАГРАДЫ"
            font_size: '24sp'
            bold: True
            color: 1, 0.85, 0, 1
            size_hint_y: None
            height: 70

        Label:
            id: streak_label
            text: "🔥 Серия: 0 из 7 дней"
            font_size: '20sp'
            color: 1, 0.5, 0.1, 1
            size_hint_y: None
            height: 32

        Label:
            id: status_label
            text: ""
            font_size: '16sp'
            size_hint_y: None
            height: 28

        Button:
            text: "🎁 ЗАБРАТЬ НАГРАДУ"
            size_hint_y: None
            height: 65
            font_size: '20sp'
            background_color: 0.15, 0.70, 0.20, 1
            on_release: root.claim_reward()

        ScrollView:
            GridLayout:
                id: rewards_grid
                cols: 1
                size_hint_y: None
                height: self.minimum_height
                spacing: 5
                padding: [6, 6]

        Button:
            text: "◀ НАЗАД"
            size_hint_y: None
            height: 60
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.manager.current = 'game'

<SettingsScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: 20
        spacing: 15
        canvas.before:
            Color:
                rgba: 0.02, 0.02, 0.10, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "⚙️ НАСТРОЙКИ"
            font_size: '28sp'
            bold: True
            color: 0.5, 0.85, 1, 1
            size_hint_y: None
            height: 50

        BoxLayout:
            orientation: 'vertical'
            size_hint_y: None
            height: 70
            spacing: 5
            Label:
                text: "🎵 Музыка: " + str(int(root.music_vol * 100)) + "%"
                font_size: '18sp'
                color: 1, 1, 1, 1
            Slider:
                min: 0
                max: 1
                value: root.music_vol
                on_value: root.set_music(self.value); root.music_vol = self.value
                cursor_size: 24, 24

        BoxLayout:
            orientation: 'vertical'
            size_hint_y: None
            height: 70
            spacing: 5
            Label:
                text: "🔊 Звуки: " + str(int(root.sfx_vol * 100)) + "%"
                font_size: '18sp'
                color: 1, 1, 1, 1
            Slider:
                min: 0
                max: 1
                value: root.sfx_vol
                on_value: root.set_sfx(self.value); root.sfx_vol = self.value
                cursor_size: 24, 24

        Widget:
            size_hint_y: None
            height: 5

        Button:
            text: "♻ Перезагрузить скины"
            size_hint_y: None
            height: 65
            font_size: '16sp'
            background_color: 0.2, 0.55, 0.85, 1
            on_release: root.reload_skins()

        Label:
            text: app.version_text
            font_size: '14sp'
            color: 0.5, 0.5, 0.65, 1
            size_hint_y: None
            height: 25

        Button:
            text: "◀ НАЗАД"
            size_hint_y: None
            height: 70
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.manager.current = 'game'

<ShopScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: 12
        spacing: 10
        canvas.before:
            Color:
                rgba: 0.02, 0.02, 0.10, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "🛒 МАГАЗИН"
            font_size: '26sp'
            bold: True
            size_hint_y: None
            height: 70

        ScrollView:
            BoxLayout:
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: 8

                Label:
                    text: "━━━ СУНДУКИ ЗА 💎 ━━━"
                    font_size: '15sp'
                    bold: True
                    color: 1, 0.6, 0, 1
                    size_hint_y: None
                    height: 30
                Button:
                    text: "📦 Обычный сундук  •  10 💎  (шанс скина 5%)"
                    size_hint_y: None
                    height: 75
                    background_color: 0.6, 0.38, 0.15, 1
                    on_release: app.buy_chest_with_crystals('обычный', 10, '')
                Button:
                    text: "🎁 Большой сундук  •  25 💎  (шанс скина 15%)"
                    size_hint_y: None
                    height: 75
                    background_color: 0.25, 0.52, 0.88, 1
                    on_release: app.buy_chest_with_crystals('большой', 25, '')
                Button:
                    text: "🌟 МЕГАЯЩИК  •  80 💎  (шанс скина 30%)"
                    size_hint_y: None
                    height: 75
                    background_color: 0.72, 0.18, 0.82, 1
                    on_release: app.buy_chest_with_crystals('мегаящик', 80, '')

                Label:
                    text: "━━━ АКЦИИ (ОДНОРАЗОВО) ━━━"
                    font_size: '15sp'
                    bold: True
                    color: 0.3, 1, 0.3, 1
                    size_hint_y: None
                    height: 30
                Button:
                    text: "✅ КУПЛЕНО" if "deal1" in app.one_time_purchases else "560M 🪙 → 50 💎"
                    size_hint_y: None
                    height: 70
                    background_color: (0.4,0.4,0.4,1) if "deal1" in app.one_time_purchases else (0.1,0.75,0.1,1)
                    disabled: "deal1" in app.one_time_purchases
                    on_release: app.buy_one_time_item("deal1","coins",560000000, lambda: app.convert_coins_to_crystals(0,50))
                Button:
                    text: "✅ КУПЛЕНО" if "deal2" in app.one_time_purchases else "5B 🪙 → 360 💎"
                    size_hint_y: None
                    height: 70
                    background_color: (0.4,0.4,0.4,1) if "deal2" in app.one_time_purchases else (0.1,0.75,0.1,1)
                    disabled: "deal2" in app.one_time_purchases
                    on_release: app.buy_one_time_item("deal2","coins",5000000000, lambda: app.convert_coins_to_crystals(0,360))

                Label:
                    text: "━━━ СКИНЫ ━━━"
                    font_size: '15sp'
                    bold: True
                    color: 1, 0.5, 0.9, 1
                    size_hint_y: None
                    height: 30
                Button:
                    text: "✅ Куплен" if "kesha2.png" in app.owned_skins else "👕 Скин Любовный Кеша  •  80 💎"
                    size_hint_y: None
                    height: 70
                    background_color: (0.4,0.4,0.4,1) if "kesha2.png" in app.owned_skins else (0.85,0.35,0.65,1)
                    disabled: "kesha2.png" in app.owned_skins
                    on_release: app.buy_skin('kesha2.png', 80)

                Label:
                    text: "━━━ УЛУЧШЕНИЯ ━━━"
                    font_size: '15sp'
                    bold: True
                    color: 0.5, 0.8, 1, 1
                    size_hint_y: None
                    height: 30
                Button:
                    text: "Маленький сундук  •  50 🪙  →  +2 к клику"
                    size_hint_y: None
                    height: 65
                    background_color: 0.1, 0.48, 0.85, 1
                    on_release: app.buy_chest(50, 2)
                Button:
                    text: "Большой сундук  •  200 🪙  →  +10 к клику"
                    size_hint_y: None
                    height: 65
                    background_color: 0.1, 0.48, 0.85, 1
                    on_release: app.buy_chest(200, 10)
                Button:
                    text: "МЕГА СУНДУК  •  1K 🪙  →  +60 к клику"
                    size_hint_y: None
                    height: 65
                    background_color: 0.1, 0.48, 0.85, 1
                    on_release: app.buy_chest(1000, 60)
                Button:
                    text: "Омега ящик  •  100K 🪙  →  +120 к клику"
                    size_hint_y: None
                    height: 65
                    background_color: 0.1, 0.48, 0.85, 1
                    on_release: app.buy_chest(100000, 120)

                Label:
                    text: "━━━ XP ━━━"
                    font_size: '15sp'
                    bold: True
                    color: 0.9, 0.7, 0.2, 1
                    size_hint_y: None
                    height: 30
                Button:
                    text: "250 XP  •  300K 🪙"
                    size_hint_y: None
                    height: 65
                    background_color: 0.85, 0.55, 0.1, 1
                    on_release: app.buy_xp(300000, 250)
                Button:
                    text: "1000 XP  •  12M 🪙"
                    size_hint_y: None
                    height: 65
                    background_color: 0.85, 0.55, 0.1, 1
                    on_release: app.buy_xp(12000000, 1000)
                Button:
                    text: "7000 XP  •  80M 🪙"
                    size_hint_y: None
                    height: 65
                    background_color: 0.85, 0.55, 0.1, 1
                    on_release: app.buy_xp(80000000, 7000)

        Button:
            text: "◀ НАЗАД"
            size_hint_y: None
            height: 75
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.manager.current = 'game'

<BpScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: [12, 12, 12, 8]
        spacing: 8
        canvas.before:
            Color:
                rgba: 0.02, 0.02, 0.10, 1
            Rectangle:
                pos: self.pos
                size: self.size

        Label:
            text: "2 СЕЗОН: Мужской Февраль 🔧"
            font_size: '22sp'
            bold: True
            color: 0.9, 0.6, 0.1, 1
            size_hint_y: None
            height: 50

        BoxLayout:
            size_hint_y: None
            height: 28
            Label:
                text: "Уровень: " + str(app.bp_level)
                font_size: '18sp'
                color: 0.6, 1, 0.6, 1
            Label:
                text: "XP: " + str(int(app.bp_xp)) + "/" + str(int(app.bp_xp_needed))
                font_size: '18sp'
                color: 0.8, 0.8, 1, 1

        Button:
            text: "Купить Премиум Пасс (2.5B 🪙)" if not app.bp_premium else "✅ Премиум активирован"
            font_size: '16sp'
            size_hint_y: None
            height: 60
            disabled: app.bp_premium
            background_color: app.premium_btn_color
            on_release: app.buy_premium_pass()

        BoxLayout:
            size_hint_y: None
            height: 22
            Label:
                text: "БЕСПЛАТНЫЕ"
                font_size: '12sp'
                bold: True
                color: 0.5, 0.8, 1, 1
            Label:
                text: "ПРЕМИУМ"
                font_size: '12sp'
                bold: True
                color: 0.9, 0.6, 0.1, 1

        BoxLayout:
            orientation: 'horizontal'
            spacing: 6
            ScrollView:
                GridLayout:
                    id: free_rewards_grid
                    cols: 1
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: 4
                    padding: [5, 5, 3, 5]
            ScrollView:
                GridLayout:
                    id: premium_rewards_grid
                    cols: 1
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: 4
                    padding: [3, 5, 5, 5]

        Button:
            text: "◀ НАЗАД"
            size_hint_y: None
            height: 55
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.manager.current = 'game'

<ChestScreen>:
    canvas.before:
        Color:
            rgba: 0.01, 0.01, 0.06, 0.97
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        orientation: 'vertical'
        padding: 20
        spacing: 12

        Label:
            text: "🎁 ОТКРЫТИЕ СУНДУКА"
            font_size: '30sp'
            bold: True
            color: 1, 0.85, 0, 1
            size_hint_y: None
            height: 65

        RelativeLayout:
            id: chest_container
            size_hint_y: 0.3

        ScrollView:
            size_hint_y: 0.45
            GridLayout:
                id: loot_grid
                cols: 1
                size_hint_y: None
                height: self.minimum_height
                spacing: 6
                padding: [8, 8]

        Button:
            text: "✔ ЗАКРЫТЬ"
            size_hint_y: None
            height: 65
            font_size: '20sp'
            background_color: 0.7, 0.18, 0.18, 1
            on_release: root.close_chest()
"""

if __name__ == '__main__':
    KharkivClickerApp().run()