"""
AndroMate App — main.py
Full Kivy UI + Telegram Bot Background Service
"""

import os
import sys
import json
import threading
import time
from datetime import datetime

# Kivy imports
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.switch import Switch
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.metrics import dp
from kivy.properties import StringProperty, BooleanProperty

# Android specific
try:
    from android.permissions import request_permissions, Permission
    from android import mActivity
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False

# ── Colors ───────────────────────────────────────────────
BG_DARK    = get_color_from_hex("#0F1117")
BG_CARD    = get_color_from_hex("#1A1D2E")
BG_CARD2   = get_color_from_hex("#252840")
ACCENT     = get_color_from_hex("#6C63FF")
ACCENT2    = get_color_from_hex("#FF6584")
GREEN      = get_color_from_hex("#43D98C")
RED        = get_color_from_hex("#FF4757")
YELLOW     = get_color_from_hex("#FFD32A")
TEXT_WHITE = get_color_from_hex("#FFFFFF")
TEXT_GREY  = get_color_from_hex("#8B8FA8")

Window.clearcolor = BG_DARK

# ── Config ────────────────────────────────────────────────
CONFIG_DIR  = os.path.expanduser("~/.andromate")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

# ── Widgets ───────────────────────────────────────────────

class RoundedButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal  = ""
        self.background_color   = ACCENT
        self.color              = TEXT_WHITE
        self.bold               = True
        self.font_size          = dp(14)
        self.size_hint_y        = None
        self.height             = dp(48)

class CardLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation  = "vertical"
        self.padding      = dp(16)
        self.spacing      = dp(8)
        self.size_hint_y  = None
        self.canvas.before.clear()
        with self.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*BG_CARD)
            self.rect = RoundedRectangle(radius=[dp(12)])
        self.bind(pos=self._update, size=self._update)

    def _update(self, *args):
        self.rect.pos  = self.pos
        self.rect.size = self.size

class HeaderLabel(Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.color     = TEXT_WHITE
        self.bold      = True
        self.font_size = dp(18)
        self.size_hint_y = None
        self.height    = dp(40)

class SubLabel(Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.color     = TEXT_GREY
        self.font_size = dp(13)
        self.size_hint_y = None
        self.height    = dp(28)

class StatusDot(Label):
    def __init__(self, active=False, **kwargs):
        super().__init__(**kwargs)
        self.active    = active
        self.font_size = dp(10)
        self.size_hint = (None, None)
        self.size      = (dp(80), dp(24))
        self._update_status()

    def _update_status(self):
        if self.active:
            self.text  = "● ONLINE"
            self.color = GREEN
        else:
            self.text  = "● OFFLINE"
            self.color = RED

    def set_active(self, val):
        self.active = val
        self._update_status()

def make_divider():
    from kivy.uix.widget import Widget
    from kivy.graphics import Color, Rectangle
    d = Widget(size_hint_y=None, height=dp(1))
    with d.canvas:
        from kivy.graphics import Color, Rectangle
        Color(*BG_CARD2)
        d.rect = Rectangle(size=d.size, pos=d.pos)
    d.bind(pos=lambda w, v: setattr(d.rect, 'pos', v),
           size=lambda w, v: setattr(d.rect, 'size', v))
    return d

# ═══════════════════════════════════════════════════════
#  SCREEN 1 — DASHBOARD
# ═══════════════════════════════════════════════════════

class DashboardScreen(Screen):
    bot_running = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bot_thread  = None
        self._build_ui()
        Clock.schedule_interval(self._update_stats, 5)

    def _build_ui(self):
        root = ScrollView()
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12),
            size_hint_y=None
        )
        layout.bind(minimum_height=layout.setter("height"))

        # ── Header ──
        header = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(8))
        title = Label(
            text="🤖 AndroMate",
            font_size=dp(22),
            bold=True,
            color=ACCENT,
            size_hint_x=0.7,
            halign="left",
            valign="middle"
        )
        title.bind(size=title.setter("text_size"))

        self.status_dot = StatusDot(active=False)
        header.add_widget(title)
        header.add_widget(self.status_dot)
        layout.add_widget(header)

        # ── Bot Control Card ──
        bot_card = CardLayout(height=dp(180), spacing=dp(12))

        bot_title = HeaderLabel(text="Telegram Bot Control")
        self.token_input = TextInput(
            hint_text="Bot Token (BotFather se)",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(44),
            background_color=BG_CARD2,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY,
            cursor_color=ACCENT,
            font_size=dp(13),
            padding=[dp(12), dp(12)]
        )
        self.chatid_input = TextInput(
            hint_text="Chat ID (@userinfobot se)",
            multiline=False,
            size_hint_y=None,
            height=dp(44),
            background_color=BG_CARD2,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY,
            cursor_color=ACCENT,
            font_size=dp(13),
            padding=[dp(12), dp(12)]
        )

        # Load saved config
        cfg = load_config()
        self.token_input.text  = cfg.get("TELEGRAM_BOT_TOKEN", "")
        self.chatid_input.text = str(cfg.get("TELEGRAM_AUTHORIZED_CHAT_ID", ""))

        btn_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.start_btn = RoundedButton(text="▶  Start Bot", background_color=GREEN)
        self.stop_btn  = RoundedButton(text="⏹  Stop Bot",  background_color=RED)
        self.stop_btn.disabled = True

        self.start_btn.bind(on_press=self.start_bot)
        self.stop_btn.bind(on_press=self.stop_bot)

        btn_row.add_widget(self.start_btn)
        btn_row.add_widget(self.stop_btn)

        bot_card.add_widget(bot_title)
        bot_card.add_widget(self.token_input)
        bot_card.add_widget(self.chatid_input)
        bot_card.add_widget(btn_row)
        layout.add_widget(bot_card)

        # ── Stats Card ──
        stats_card = CardLayout(height=dp(160), spacing=dp(8))
        stats_card.add_widget(HeaderLabel(text="📊 Device Stats"))
        stats_card.add_widget(make_divider())

        self.battery_lbl  = SubLabel(text="🔋 Battery: Loading...")
        self.uptime_lbl   = SubLabel(text="⏱️ Uptime: Loading...")
        self.storage_lbl  = SubLabel(text="💾 Storage: Loading...")
        self.memory_lbl   = SubLabel(text="🧠 Memory: Loading...")

        for lbl in [self.battery_lbl, self.uptime_lbl, self.storage_lbl, self.memory_lbl]:
            lbl.halign = "left"
            lbl.bind(size=lbl.setter("text_size"))
            stats_card.add_widget(lbl)

        layout.add_widget(stats_card)

        # ── Quick Actions ──
        qa_card = CardLayout(height=dp(220), spacing=dp(8))
        qa_card.add_widget(HeaderLabel(text="⚡ Quick Actions"))
        qa_card.add_widget(make_divider())

        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(140))

        actions = [
            ("📸 Screenshot", self.do_screenshot),
            ("🔋 Battery",    self.do_battery),
            ("📍 Location",   self.do_location),
            ("📇 Contacts",   self.do_contacts),
        ]
        for label, cb in actions:
            btn = RoundedButton(text=label, background_color=BG_CARD2)
            btn.bind(on_press=cb)
            grid.add_widget(btn)

        qa_card.add_widget(grid)
        layout.add_widget(qa_card)

        # ── Log Card ──
        log_card = CardLayout(height=dp(200), spacing=dp(8))
        log_card.add_widget(HeaderLabel(text="📋 Bot Log"))
        log_card.add_widget(make_divider())

        log_scroll = ScrollView(size_hint_y=None, height=dp(140))
        self.log_label = Label(
            text="Bot log yahan dikhega...",
            color=TEXT_GREY,
            font_size=dp(12),
            size_hint_y=None,
            halign="left",
            valign="top",
            markup=True
        )
        self.log_label.bind(texture_size=self.log_label.setter("size"))
        self.log_label.bind(size=self.log_label.setter("text_size"))
        log_scroll.add_widget(self.log_label)
        log_card.add_widget(log_scroll)
        layout.add_widget(log_card)

        # ── Nav Buttons ──
        nav = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        settings_btn = RoundedButton(text="⚙️ Settings", background_color=BG_CARD2)
        commands_btn = RoundedButton(text="📋 Commands", background_color=BG_CARD2)
        settings_btn.bind(on_press=lambda x: setattr(self.manager, "current", "settings"))
        commands_btn.bind(on_press=lambda x: setattr(self.manager, "current", "commands"))
        nav.add_widget(settings_btn)
        nav.add_widget(commands_btn)
        layout.add_widget(nav)

        root.add_widget(layout)
        self.add_widget(root)

        # Initial stats load
        Clock.schedule_once(lambda dt: self._update_stats(dt), 1)

    def _log(self, msg):
        ts  = datetime.now().strftime("%H:%M:%S")
        cur = self.log_label.text
        if cur == "Bot log yahan dikhega...":
            cur = ""
        lines = (cur + f"\n[{ts}] {msg}").strip().split("\n")
        # Keep last 20 lines
        self.log_label.text = "\n".join(lines[-20:])

    def _update_stats(self, dt):
        def fetch():
            # Battery
            try:
                cap    = open("/sys/class/power_supply/battery/capacity").read().strip()
                status = open("/sys/class/power_supply/battery/status").read().strip()
                batt   = f"🔋 Battery: {cap}% ({status})"
            except:
                batt = "🔋 Battery: N/A"

            # Uptime
            try:
                import subprocess
                up = subprocess.run("uptime -p", shell=True, capture_output=True, text=True).stdout.strip()
                uptime = f"⏱️ {up}"
            except:
                uptime = "⏱️ N/A"

            # Storage
            try:
                import subprocess
                st = subprocess.run("df -h /data | tail -1 | awk '{print $3\"/\"$2\" (\"$5\")'}", shell=True, capture_output=True, text=True).stdout.strip()
                storage = f"💾 Storage: {st}"
            except:
                storage = "💾 Storage: N/A"

            # Memory
            try:
                import subprocess
                mem = subprocess.run("free -m | awk '/Mem:/{print $3\"MB / \"$2\"MB\"}'", shell=True, capture_output=True, text=True).stdout.strip()
                memory = f"🧠 Memory: {mem}"
            except:
                memory = "🧠 Memory: N/A"

            Clock.schedule_once(lambda dt: self._apply_stats(batt, uptime, storage, memory))

        threading.Thread(target=fetch, daemon=True).start()

    def _apply_stats(self, batt, uptime, storage, memory):
        self.battery_lbl.text = batt
        self.uptime_lbl.text  = uptime
        self.storage_lbl.text = storage
        self.memory_lbl.text  = memory

    def start_bot(self, *args):
        token   = self.token_input.text.strip()
        chat_id = self.chatid_input.text.strip()

        if not token or not chat_id:
            self._show_popup("❌ Error", "Bot Token aur Chat ID dono bharein!")
            return

        # Save config
        cfg = load_config()
        cfg["TELEGRAM_BOT_TOKEN"]          = token
        cfg["TELEGRAM_AUTHORIZED_CHAT_ID"] = int(chat_id)
        cfg["AI_PROVIDER"]                 = cfg.get("AI_PROVIDER", "pollinations")
        save_config(cfg)

        self._log("Bot start ho raha hai...")

        # Request Android permissions
        if IS_ANDROID:
            request_permissions([
                Permission.READ_CONTACTS,
                Permission.SEND_SMS,
                Permission.CALL_PHONE,
                Permission.ACCESS_FINE_LOCATION,
                Permission.CAMERA,
                Permission.READ_CALL_LOG,
                Permission.RECORD_AUDIO,
            ])

        # Start bot in background thread
        from modules.bot_service import BotService
        self._bot_service = BotService()
        self.bot_thread   = threading.Thread(target=self._bot_service.start, daemon=True)
        self.bot_thread.start()

        self.bot_running       = True
        self.start_btn.disabled = True
        self.stop_btn.disabled  = False
        self.status_dot.set_active(True)
        self._log("✅ Bot Online!")
        self._show_popup("✅ Success", "Bot start ho gaya!\nTelegram pe /start bhejo.")

    def stop_bot(self, *args):
        if hasattr(self, "_bot_service"):
            self._bot_service.stop()
        self.bot_running        = False
        self.start_btn.disabled = False
        self.stop_btn.disabled  = True
        self.status_dot.set_active(False)
        self._log("⏹ Bot stopped.")

    def do_screenshot(self, *args):
        import subprocess, os
        path = os.path.join(CONFIG_DIR, "ss.png")
        r = subprocess.run(f"screencap -p {path}", shell=True)
        if os.path.exists(path):
            self._log(f"📸 Screenshot: {path}")
            self._show_popup("✅", f"Screenshot liya!\n{path}")
        else:
            self._log("❌ Screenshot fail")
            self._show_popup("❌", "Screenshot nahi hua.\nTermux:API install karo.")

    def do_battery(self, *args):
        try:
            cap    = open("/sys/class/power_supply/battery/capacity").read().strip()
            status = open("/sys/class/power_supply/battery/status").read().strip()
            self._show_popup("🔋 Battery", f"Level: {cap}%\nStatus: {status}")
        except:
            self._show_popup("❌", "Battery info nahi mili.")

    def do_location(self, *args):
        import subprocess
        self._log("📍 Location le raha hoon...")
        def fetch():
            r = subprocess.run("termux-location", shell=True, capture_output=True, text=True, timeout=30)
            try:
                d = json.loads(r.stdout)
                lat = d.get("latitude"); lon = d.get("longitude")
                Clock.schedule_once(lambda dt: self._show_popup("📍 Location", f"Lat: {lat}\nLon: {lon}"))
            except:
                Clock.schedule_once(lambda dt: self._show_popup("❌", "Location nahi mili.\nGPS on karo."))
        threading.Thread(target=fetch, daemon=True).start()

    def do_contacts(self, *args):
        import subprocess
        r = subprocess.run("termux-contact-list", shell=True, capture_output=True, text=True, timeout=10)
        try:
            contacts = json.loads(r.stdout)
            self._show_popup("📇 Contacts", f"Total: {len(contacts)} contacts")
        except:
            self._show_popup("❌", "Contacts nahi mile.\nPermission do.")

    def _show_popup(self, title, msg):
        content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        content.add_widget(Label(text=msg, color=TEXT_WHITE, font_size=dp(14), halign="center"))
        ok_btn = RoundedButton(text="OK")
        popup  = Popup(
            title=title,
            content=content,
            size_hint=(0.85, None),
            height=dp(200),
            background_color=BG_CARD,
            title_color=ACCENT
        )
        ok_btn.bind(on_press=popup.dismiss)
        content.add_widget(ok_btn)
        popup.open()

# ═══════════════════════════════════════════════════════
#  SCREEN 2 — SETTINGS
# ═══════════════════════════════════════════════════════

class SettingsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_ui()

    def _build_ui(self):
        root = ScrollView()
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12),
            size_hint_y=None
        )
        layout.bind(minimum_height=layout.setter("height"))

        # Header
        header = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        back_btn = RoundedButton(text="← Back", size_hint_x=0.3, background_color=BG_CARD2)
        back_btn.bind(on_press=lambda x: setattr(self.manager, "current", "dashboard"))
        title = HeaderLabel(text="⚙️ Settings")
        header.add_widget(back_btn)
        header.add_widget(title)
        layout.add_widget(header)

        cfg = load_config()

        # AI Provider Card
        ai_card = CardLayout(height=dp(200), spacing=dp(10))
        ai_card.add_widget(HeaderLabel(text="🤖 AI Provider"))
        ai_card.add_widget(make_divider())

        self.provider_input = TextInput(
            text=cfg.get("AI_PROVIDER", "pollinations"),
            multiline=False, size_hint_y=None, height=dp(44),
            background_color=BG_CARD2, foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY, font_size=dp(13),
            padding=[dp(12), dp(12)]
        )
        self.apikey_input = TextInput(
            text=cfg.get("OPENROUTER_API_KEY", ""),
            hint_text="API Key (OpenRouter/OpenAI)", password=True,
            multiline=False, size_hint_y=None, height=dp(44),
            background_color=BG_CARD2, foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY, font_size=dp(13),
            padding=[dp(12), dp(12)]
        )
        note = SubLabel(text="pollinations = Free (key nahi chahiye)")
        note.halign = "left"
        note.bind(size=note.setter("text_size"))

        ai_card.add_widget(self.provider_input)
        ai_card.add_widget(self.apikey_input)
        ai_card.add_widget(note)
        layout.add_widget(ai_card)

        # Email Card
        email_card = CardLayout(height=dp(200), spacing=dp(10))
        email_card.add_widget(HeaderLabel(text="📧 Email Setup"))
        email_card.add_widget(make_divider())

        self.email_input = TextInput(
            text=cfg.get("EMAIL_SENDER", ""),
            hint_text="Gmail address", multiline=False,
            size_hint_y=None, height=dp(44),
            background_color=BG_CARD2, foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY, font_size=dp(13),
            padding=[dp(12), dp(12)]
        )
        self.emailpass_input = TextInput(
            text=cfg.get("EMAIL_APP_PASSWORD", ""),
            hint_text="Gmail App Password", password=True,
            multiline=False, size_hint_y=None, height=dp(44),
            background_color=BG_CARD2, foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_GREY, font_size=dp(13),
            padding=[dp(12), dp(12)]
        )
        email_card.add_widget(self.email_input)
        email_card.add_widget(self.emailpass_input)
        layout.add_widget(email_card)

        # Save Button
        save_btn = RoundedButton(text="💾 Save Settings", background_color=GREEN)
        save_btn.bind(on_press=self.save_settings)
        layout.add_widget(save_btn)

        root.add_widget(layout)
        self.add_widget(root)

    def save_settings(self, *args):
        cfg = load_config()
        cfg["AI_PROVIDER"]        = self.provider_input.text.strip()
        cfg["OPENROUTER_API_KEY"] = self.apikey_input.text.strip()
        cfg["EMAIL_SENDER"]       = self.email_input.text.strip()
        cfg["EMAIL_APP_PASSWORD"] = self.emailpass_input.text.strip()
        save_config(cfg)

        popup = Popup(
            title="✅ Saved!",
            content=Label(text="Settings save ho gayi!", color=TEXT_WHITE),
            size_hint=(0.7, None), height=dp(150),
            background_color=BG_CARD
        )
        popup.open()
        Clock.schedule_once(lambda dt: popup.dismiss(), 1.5)

# ═══════════════════════════════════════════════════════
#  SCREEN 3 — COMMANDS LIST
# ═══════════════════════════════════════════════════════

class CommandsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_ui()

    def _build_ui(self):
        root = ScrollView()
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(12),
            size_hint_y=None
        )
        layout.bind(minimum_height=layout.setter("height"))

        header = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        back_btn = RoundedButton(text="← Back", size_hint_x=0.3, background_color=BG_CARD2)
        back_btn.bind(on_press=lambda x: setattr(self.manager, "current", "dashboard"))
        header.add_widget(back_btn)
        header.add_widget(HeaderLabel(text="📋 Bot Commands"))
        layout.add_widget(header)

        sections = [
            ("📱 Device", [
                ("/battery", "Battery status"),
                ("/screenshot", "Screenshot lo"),
                ("/selfie", "Front camera"),
                ("/location", "GPS location"),
                ("/wifi on|off", "WiFi control"),
                ("/volume 70", "Volume set"),
                ("/brightness 128", "Brightness"),
                ("/torch on|off", "Flashlight"),
            ]),
            ("💬 Messaging", [
                ("/sms <num> <msg>", "SMS bhejo"),
                ("/call <num>", "Call karo"),
                ("/contacts [naam]", "Contacts"),
                ("/email <to>|<sub>|<body>", "Email bhejo"),
            ]),
            ("📁 Files", [
                ("/sendfile <path>", "File bhejo"),
                ("/listfiles", "Files dekho"),
                ("/deletefile <n>", "File delete"),
            ]),
            ("⏰ Schedule", [
                ("/schedule HH:MM <msg>", "Schedule set"),
                ("/schedules", "List dekho"),
                ("/delschedule <id>", "Delete"),
            ]),
            ("💬 Auto Reply", [
                ("/autoreply <kw> | <reply>", "Set reply"),
                ("/autoreplies", "List dekho"),
                ("/delauto <kw>", "Delete"),
            ]),
            ("📝 Notes", [
                ("/note <text>", "Note save"),
                ("/notes", "List dekho"),
                ("/delnote <n>", "Delete"),
            ]),
            ("🤖 AI", [
                ("/ai <sawaal>", "AI se poocho"),
                ("/setprovider <n>", "Provider badlo"),
            ]),
            ("🔧 System", [
                ("/sysinfo", "System info"),
                ("/shell <cmd>", "Shell command"),
                ("/clip", "Clipboard"),
                ("/status", "Bot status"),
            ]),
        ]

        for section_title, commands in sections:
            card = CardLayout(spacing=dp(6))
            card.height = dp(44 + len(commands) * dp(32))
            card.add_widget(HeaderLabel(text=section_title))
            card.add_widget(make_divider())
            for cmd, desc in commands:
                row = BoxLayout(size_hint_y=None, height=dp(28))
                cmd_lbl  = Label(text=f"[b]{cmd}[/b]", markup=True, color=ACCENT,
                                 font_size=dp(12), halign="left", size_hint_x=0.55)
                desc_lbl = Label(text=desc, color=TEXT_GREY,
                                 font_size=dp(12), halign="left", size_hint_x=0.45)
                cmd_lbl.bind(size=cmd_lbl.setter("text_size"))
                desc_lbl.bind(size=desc_lbl.setter("text_size"))
                row.add_widget(cmd_lbl)
                row.add_widget(desc_lbl)
                card.add_widget(row)
            layout.add_widget(card)

        root.add_widget(layout)
        self.add_widget(root)

# ═══════════════════════════════════════════════════════
#  APP
# ═══════════════════════════════════════════════════════

class AndroMateApp(App):
    def build(self):
        self.title = "AndroMate"
        sm = ScreenManager(transition=SlideTransition())
        sm.add_widget(DashboardScreen(name="dashboard"))
        sm.add_widget(SettingsScreen(name="settings"))
        sm.add_widget(CommandsScreen(name="commands"))
        return sm

    def on_start(self):
        if IS_ANDROID:
            request_permissions([
                Permission.READ_CONTACTS,
                Permission.SEND_SMS,
                Permission.CALL_PHONE,
                Permission.ACCESS_FINE_LOCATION,
                Permission.CAMERA,
                Permission.READ_CALL_LOG,
                Permission.RECORD_AUDIO,
                Permission.WRITE_EXTERNAL_STORAGE,
                Permission.READ_EXTERNAL_STORAGE,
            ])

if __name__ == "__main__":
    AndroMateApp().run()
