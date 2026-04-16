"""
modules/bot_service.py
Telegram Bot — App ke background me chalta hai
"""

import os
import json
import time
import threading
import subprocess
from datetime import datetime

try:
    import telebot
    from telebot import types
except ImportError:
    telebot = None

CONFIG_DIR   = os.path.expanduser("~/.andromate")
CONFIG_FILE  = os.path.join(CONFIG_DIR, "config.json")
DOWNLOADS    = os.path.join(CONFIG_DIR, "downloads")
SCHEDULE_F   = os.path.join(CONFIG_DIR, "schedules.json")
AUTOREPLY_F  = os.path.join(CONFIG_DIR, "autoreplies.json")
NOTES_F      = os.path.join(CONFIG_DIR, "notes.json")

for d in [DOWNLOADS]:
    os.makedirs(d, exist_ok=True)

def _load(f, default):
    if os.path.exists(f):
        with open(f) as fp: return json.load(fp)
    return default

def _save(f, d):
    with open(f, "w") as fp: json.dump(d, fp, indent=2, ensure_ascii=False)

def load_config():   return _load(CONFIG_FILE, {})
def save_config(c):  _save(CONFIG_FILE, c)
def load_schedules():    return _load(SCHEDULE_F, [])
def save_schedules(d):   _save(SCHEDULE_F, d)
def load_autoreplies():  return _load(AUTOREPLY_F, {})
def save_autoreplies(d): _save(AUTOREPLY_F, d)
def load_notes():        return _load(NOTES_F, [])
def save_notes(d):       _save(NOTES_F, d)

def shell(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or r.stderr or "✅ Done").strip()
    except:
        return "❌ Error"

def ask_ai(prompt):
    try:
        import urllib.request, urllib.parse
        url = f"https://text.pollinations.ai/{urllib.parse.quote(prompt)}"
        req = urllib.request.Request(url, headers={"User-Agent": "AndroMate/2.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8").strip()
    except Exception as e:
        return f"❌ AI Error: {e}"


class BotService:
    def __init__(self):
        self._running = False
        self._bot     = None

    def stop(self):
        self._running = False
        if self._bot:
            try: self._bot.stop_polling()
            except: pass

    def start(self):
        if not telebot:
            print("[ERROR] pytelegrambotapi install nahi hai!")
            return

        cfg     = load_config()
        token   = cfg.get("TELEGRAM_BOT_TOKEN", "")
        auth_id = int(cfg.get("TELEGRAM_AUTHORIZED_CHAT_ID", 0))

        if not token:
            print("[ERROR] Token nahi hai!"); return

        bot = telebot.TeleBot(token, parse_mode="Markdown")
        self._bot     = bot
        self._running = True

        def auth(func):
            def wrapper(msg, *a, **kw):
                if msg.chat.id != auth_id:
                    bot.reply_to(msg, "⛔ Unauthorized!"); return
                return func(msg, *a, **kw)
            wrapper.__name__ = func.__name__
            return wrapper

        def cb_auth(func):
            def wrapper(call, *a, **kw):
                if call.message.chat.id != auth_id:
                    bot.answer_callback_query(call.id, "⛔ Unauthorized!"); return
                return func(call, *a, **kw)
            wrapper.__name__ = func.__name__
            return wrapper

        def long(chat_id, text, **kw):
            for i in range(0, len(text), 4000):
                bot.send_message(chat_id, text[i:i+4000], **kw)

        def api_err(msg, feat):
            bot.reply_to(msg,
                f"❌ *{feat} kaam nahi kar raha!*\n\n"
                f"Fix:\n"
                f"1. F-Droid se *Termux:API* install karo\n"
                f"2. `pkg install termux-api`\n"
                f"3. Manually ek baar chalao: `termux-battery-status`"
            )

        # ── /start ──
        @bot.message_handler(commands=["start", "help"])
        @auth
        def cmd_start(msg):
            kb = types.InlineKeyboardMarkup(row_width=2)
            kb.add(
                types.InlineKeyboardButton("📱 Device",   callback_data="m_device"),
                types.InlineKeyboardButton("📁 Files",    callback_data="m_files"),
                types.InlineKeyboardButton("⏰ Schedule", callback_data="m_sched"),
                types.InlineKeyboardButton("💬 AutoReply",callback_data="m_auto"),
                types.InlineKeyboardButton("📝 Notes",    callback_data="m_notes"),
                types.InlineKeyboardButton("🤖 AI",       callback_data="m_ai"),
                types.InlineKeyboardButton("📊 System",   callback_data="m_sys"),
            )
            bot.send_message(msg.chat.id,
                "🤖 *AndroMate App Bot*\n━━━━━━━━━━━━━━━━\n\n"
                "Menu se option chuno ya `/cmds` type karo.",
                reply_markup=kb
            )

        @bot.message_handler(commands=["cmds"])
        @auth
        def cmd_cmds(msg):
            bot.send_message(msg.chat.id,
                "📱 `/battery` `/screenshot` `/selfie`\n"
                "`/location` `/wifi on|off` `/volume 70`\n"
                "`/brightness 128` `/torch on|off`\n"
                "`/sms <n> <msg>` `/call <n>` `/contacts`\n\n"
                "📁 `/sendfile <path>` `/listfiles` `/deletefile`\n\n"
                "⏰ `/schedule HH:MM <msg>` `/schedules` `/delschedule`\n\n"
                "💬 `/autoreply <kw>|<reply>` `/autoreplies` `/delauto`\n\n"
                "📝 `/note` `/notes` `/delnote`\n\n"
                "🤖 `/ai <sawaal>` `/setprovider`\n\n"
                "🔧 `/sysinfo` `/shell <cmd>` `/status`"
            )

        # ── Inline Menu ──
        @bot.callback_query_handler(func=lambda c: c.data.startswith("m_"))
        @cb_auth
        def menu(call):
            bot.answer_callback_query(call.id)
            bk = types.InlineKeyboardMarkup()
            bk.add(types.InlineKeyboardButton("🔙 Back", callback_data="m_main"))
            chat = call.message.chat.id

            if call.data == "m_main":
                kb = types.InlineKeyboardMarkup(row_width=2)
                kb.add(
                    types.InlineKeyboardButton("📱 Device",   callback_data="m_device"),
                    types.InlineKeyboardButton("📁 Files",    callback_data="m_files"),
                    types.InlineKeyboardButton("⏰ Schedule", callback_data="m_sched"),
                    types.InlineKeyboardButton("💬 AutoReply",callback_data="m_auto"),
                    types.InlineKeyboardButton("📝 Notes",    callback_data="m_notes"),
                    types.InlineKeyboardButton("🤖 AI",       callback_data="m_ai"),
                    types.InlineKeyboardButton("📊 System",   callback_data="m_sys"),
                )
                bot.send_message(chat, "🏠 *Main Menu*", reply_markup=kb)

            elif call.data == "m_device":
                bot.send_message(chat,
                    "📱 *Device:*\n`/battery` `/screenshot` `/selfie`\n"
                    "`/location` `/wifi on|off` `/volume 70`\n"
                    "`/brightness 128` `/torch on|off`\n"
                    "`/sms` `/call` `/contacts`", reply_markup=bk)

            elif call.data == "m_files":
                files = os.listdir(DOWNLOADS)
                text  = f"📁 *Files ({len(files)}):*\n" + "\n".join([f"• `{f}`" for f in files[:15]]) if files else "📂 Koi file nahi."
                bot.send_message(chat, text, reply_markup=bk)

            elif call.data == "m_sched":
                s = load_schedules()
                text = "*⏰ Schedules:*\n\n" + "\n".join([f"🆔`{x['id']}` ⏰`{x['time']}` {x['message']}" for x in s]) if s else "⏰ Koi schedule nahi."
                bot.send_message(chat, text, reply_markup=bk)

            elif call.data == "m_auto":
                a = load_autoreplies()
                text = "*💬 Auto Replies:*\n\n" + "\n".join([f"🔑`{k}` → {v}" for k, v in a.items()]) if a else "💬 Koi auto reply nahi."
                bot.send_message(chat, text, reply_markup=bk)

            elif call.data == "m_notes":
                n = load_notes()
                text = "*📝 Notes:*\n\n" + "\n".join([f"`{i+1}.` {x['text']}" for i, x in enumerate(n[:15])]) if n else "📝 Koi note nahi."
                bot.send_message(chat, text, reply_markup=bk)

            elif call.data == "m_ai":
                cfg2 = load_config()
                bot.send_message(chat, f"*🤖 AI*\nProvider: `{cfg2.get('AI_PROVIDER','pollinations')}`\n\n`/ai <sawaal>`", reply_markup=bk)

            elif call.data == "m_sys":
                bot.send_message(chat, self._sysinfo(), reply_markup=bk)

        # ── BATTERY ──
        @bot.message_handler(commands=["battery"])
        @auth
        def cmd_battery(msg):
            raw = shell("termux-battery-status", timeout=8)
            try:
                d = json.loads(raw)
                if d.get("percentage") is not None:
                    p = d["percentage"]
                    bot.reply_to(msg, f"{'🪫' if p<20 else '🔋'} *Battery*\n\n⚡ `{p}%`\n🔌 `{d.get('status','?')}`\n🌡️ `{d.get('temperature','?')}°C`")
                    return
            except: pass
            try:
                cap    = open("/sys/class/power_supply/battery/capacity").read().strip()
                status = open("/sys/class/power_supply/battery/status").read().strip()
                bot.reply_to(msg, f"🔋 *Battery*\n\n⚡ `{cap}%`\n🔌 `{status}`")
            except:
                api_err(msg, "Battery")

        # ── SCREENSHOT ──
        @bot.message_handler(commands=["screenshot"])
        @auth
        def cmd_ss(msg):
            bot.reply_to(msg, "📸 Screenshot le raha hoon...")
            path = os.path.join(DOWNLOADS, f"ss_{int(time.time())}.png")
            shell(f"termux-screenshot -f {path}", timeout=10)
            if not os.path.exists(path): shell(f"screencap -p {path}", timeout=10)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    bot.send_photo(msg.chat.id, f, caption=f"📸 {datetime.now().strftime('%H:%M:%S')}")
                os.remove(path)
            else:
                api_err(msg, "Screenshot")

        # ── SELFIE ──
        @bot.message_handler(commands=["selfie"])
        @auth
        def cmd_selfie(msg):
            bot.reply_to(msg, "🤳 Selfie le raha hoon...")
            path = os.path.join(DOWNLOADS, f"selfie_{int(time.time())}.jpg")
            shell(f"termux-camera-photo -c 1 {path}", timeout=15)
            if not os.path.exists(path): shell(f"termux-camera-photo -c 0 {path}", timeout=15)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f: bot.send_photo(msg.chat.id, f, caption="🤳")
                os.remove(path)
            else:
                api_err(msg, "Camera")

        # ── LOCATION ──
        @bot.message_handler(commands=["location"])
        @auth
        def cmd_loc(msg):
            bot.reply_to(msg, "📍 Location dhundh raha hoon...")
            raw = shell("termux-location", timeout=35)
            try:
                d = json.loads(raw)
                lat = d.get("latitude"); lon = d.get("longitude")
                if lat and lon:
                    bot.send_location(msg.chat.id, lat, lon)
                    bot.send_message(msg.chat.id, f"📍 `{lat}, {lon}`\n📏 Accuracy: `{d.get('accuracy','?')}m`")
                    return
            except: pass
            api_err(msg, "Location")

        # ── WIFI ──
        @bot.message_handler(commands=["wifi"])
        @auth
        def cmd_wifi(msg):
            p = msg.text.split()
            if len(p) < 2 or p[1].lower() not in ["on","off"]:
                bot.reply_to(msg, "⚠️ `/wifi on` ya `/wifi off`"); return
            a = p[1].lower()
            r = shell(f"termux-wifi-enable {'true' if a=='on' else 'false'}", timeout=8)
            if "not found" in r: shell(f"svc wifi {'enable' if a=='on' else 'disable'}", timeout=8)
            bot.reply_to(msg, f"{'📶' if a=='on' else '📴'} *WiFi {a.upper()}!*")

        # ── VOLUME ──
        @bot.message_handler(commands=["volume"])
        @auth
        def cmd_vol(msg):
            p = msg.text.split()
            if len(p) < 2:
                bot.reply_to(msg, "⚠️ `/volume <0-100>`"); return
            try:
                v = int(p[1]); assert 0 <= v <= 100
                r = shell(f"termux-volume music {v}", timeout=8)
                shell(f"termux-volume ring {v}", timeout=8)
                if "not found" in r: shell(f"media volume --stream 3 --set {v//10}", timeout=8)
                bot.reply_to(msg, f"🔊 *Volume: `{v}%`*")
            except: bot.reply_to(msg, "❌ 0-100 ke beech number do.")

        # ── BRIGHTNESS ──
        @bot.message_handler(commands=["brightness"])
        @auth
        def cmd_bright(msg):
            p = msg.text.split()
            if len(p) < 2:
                bot.reply_to(msg, "⚠️ `/brightness <0-255>`"); return
            try:
                v = int(p[1]); assert 0 <= v <= 255
                r = shell(f"termux-brightness {v}", timeout=8)
                if "not found" in r:
                    for pth in ["/sys/class/leds/lcd-backlight/brightness", "/sys/class/backlight/panel0-backlight/brightness"]:
                        if os.path.exists(pth): shell(f"echo {v} > {pth}", timeout=5); break
                bot.reply_to(msg, f"☀️ *Brightness: `{v}`*")
            except: bot.reply_to(msg, "❌ 0-255 ke beech number do.")

        # ── TORCH ──
        @bot.message_handler(commands=["torch"])
        @auth
        def cmd_torch(msg):
            p = msg.text.split()
            if len(p) < 2 or p[1].lower() not in ["on","off"]:
                bot.reply_to(msg, "⚠️ `/torch on` ya `/torch off`"); return
            a = p[1].lower()
            r = shell(f"termux-torch {a}", timeout=8)
            if "not found" in r:
                bv = "255" if a=="on" else "0"
                for pth in ["/sys/class/leds/torch-light/brightness", "/sys/class/leds/led:flash_torch/brightness"]:
                    if os.path.exists(pth): shell(f"echo {bv} > {pth}", timeout=5); break
            bot.reply_to(msg, f"{'🔦' if a=='on' else '⬛'} *Torch {a.upper()}!*")

        # ── SMS ──
        @bot.message_handler(commands=["sms"])
        @auth
        def cmd_sms(msg):
            p = msg.text.split(maxsplit=2)
            if len(p) < 3:
                bot.reply_to(msg, "⚠️ `/sms <number> <message>`"); return
            r = shell(f'termux-sms-send -n "{p[1]}" "{p[2]}"', timeout=15)
            if "not found" in r: api_err(msg, "SMS"); return
            bot.reply_to(msg, f"✅ SMS bhej diya `{p[1]}` ko!")

        # ── CALL ──
        @bot.message_handler(commands=["call"])
        @auth
        def cmd_call(msg):
            p = msg.text.split(maxsplit=1)
            if len(p) < 2:
                bot.reply_to(msg, "⚠️ `/call <number>`"); return
            r = shell(f'termux-telephony-call "{p[1].strip()}"', timeout=10)
            if "not found" in r: api_err(msg, "Call"); return
            bot.reply_to(msg, f"📞 Calling `{p[1].strip()}`...")

        # ── CONTACTS ──
        @bot.message_handler(commands=["contacts"])
        @auth
        def cmd_contacts(msg):
            p   = msg.text.split(maxsplit=1)
            srch= p[1].strip().lower() if len(p) > 1 else ""
            raw = shell("termux-contact-list", timeout=15)
            if "not found" in raw: api_err(msg, "Contacts"); return
            try:
                cs = json.loads(raw)
                if srch: cs = [c for c in cs if srch in c.get("name","").lower()]
                lines = [f"👤 `{c.get('name','?')}` — `{c.get('number','?')}`" for c in cs[:25]]
                long(msg.chat.id, f"📇 *Contacts ({len(cs)}):*\n\n" + "\n".join(lines))
            except: bot.reply_to(msg, f"❌ Error: `{raw[:200]}`")

        # ── FILES ──
        @bot.message_handler(content_types=["document","photo","audio","video"])
        @auth
        def recv_file(msg):
            try:
                ct = msg.content_type
                if ct=="document": fi=bot.get_file(msg.document.file_id); fn=msg.document.file_name
                elif ct=="photo":  fi=bot.get_file(msg.photo[-1].file_id); fn=f"photo_{int(time.time())}.jpg"
                elif ct=="audio":  fi=bot.get_file(msg.audio.file_id); fn=getattr(msg.audio,"file_name",f"audio_{int(time.time())}.mp3")
                elif ct=="video":  fi=bot.get_file(msg.video.file_id); fn=getattr(msg.video,"file_name",f"video_{int(time.time())}.mp4")
                else: return
                data = bot.download_file(fi.file_path)
                sp   = os.path.join(DOWNLOADS, fn)
                with open(sp,"wb") as f: f.write(data)
                bot.reply_to(msg, f"✅ Saved!\n📄 `{fn}`\n📦 {len(data)//1024}KB")
            except Exception as e: bot.reply_to(msg, f"❌ `{e}`")

        @bot.message_handler(commands=["sendfile"])
        @auth
        def cmd_sendfile(msg):
            p = msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/sendfile <path>`"); return
            path = os.path.expanduser(p[1].strip())
            if not os.path.exists(path): bot.reply_to(msg,f"❌ File nahi mili: `{path}`"); return
            sz = os.path.getsize(path)/(1024*1024)
            if sz>50: bot.reply_to(msg,f"❌ Bahut badi ({sz:.1f}MB). Max 50MB."); return
            bot.reply_to(msg,f"📤 Bhej raha hoon...")
            with open(path,"rb") as f: bot.send_document(msg.chat.id,f,caption=f"📁 `{os.path.basename(path)}`")

        @bot.message_handler(commands=["listfiles"])
        @auth
        def cmd_listfiles(msg):
            files = os.listdir(DOWNLOADS)
            if not files: bot.reply_to(msg,"📂 Koi file nahi."); return
            lines = [f"📄 `{f}` — {os.path.getsize(os.path.join(DOWNLOADS,f))//1024}KB" for f in sorted(files)]
            long(msg.chat.id, f"📂 *Files ({len(files)}):*\n\n"+"\n".join(lines))

        @bot.message_handler(commands=["deletefile"])
        @auth
        def cmd_delfile(msg):
            p = msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/deletefile <name>`"); return
            fp = os.path.join(DOWNLOADS, p[1].strip())
            if os.path.exists(fp): os.remove(fp); bot.reply_to(msg,"🗑️ Deleted!")
            else: bot.reply_to(msg,"❌ File nahi mili.")

        # ── AUTO REPLY ──
        @bot.message_handler(commands=["autoreply"])
        @auth
        def cmd_ar(msg):
            p = msg.text.split(maxsplit=1)
            if len(p)<2 or "|" not in p[1]: bot.reply_to(msg,"⚠️ `/autoreply <kw> | <reply>`"); return
            kw,rep = p[1].split("|",1)
            a = load_autoreplies(); a[kw.strip().lower()] = rep.strip(); save_autoreplies(a)
            bot.reply_to(msg,f"✅ Set! `{kw.strip()}` → {rep.strip()}")

        @bot.message_handler(commands=["autoreplies"])
        @auth
        def cmd_ars(msg):
            a = load_autoreplies()
            if not a: bot.reply_to(msg,"💬 Koi auto reply nahi."); return
            long(msg.chat.id,"*💬 Auto Replies:*\n\n"+"\n".join([f"🔑`{k}` → {v}" for k,v in a.items()]))

        @bot.message_handler(commands=["delauto"])
        @auth
        def cmd_delar(msg):
            p = msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/delauto <kw>`"); return
            kw=p[1].strip().lower(); a=load_autoreplies()
            if kw in a: del a[kw]; save_autoreplies(a); bot.reply_to(msg,f"🗑️ `{kw}` delete!")
            else: bot.reply_to(msg,f"❌ `{kw}` nahi mila.")

        # ── SCHEDULE ──
        @bot.message_handler(commands=["schedule"])
        @auth
        def cmd_sched(msg):
            p = msg.text.split(maxsplit=2)
            if len(p)<3: bot.reply_to(msg,"⚠️ `/schedule HH:MM <msg>`"); return
            try: datetime.strptime(p[1].strip(),"%H:%M")
            except: bot.reply_to(msg,"❌ Time format: `HH:MM`"); return
            s=load_schedules(); nid=int(time.time())
            s.append({"id":nid,"time":p[1].strip(),"message":p[2].strip(),"chat_id":msg.chat.id})
            save_schedules(s)
            bot.reply_to(msg,f"✅ Schedule Set!\n⏰ `{p[1].strip()}` — {p[2].strip()}\n🆔 `{nid}`")

        @bot.message_handler(commands=["schedules"])
        @auth
        def cmd_scheds(msg):
            s=load_schedules()
            if not s: bot.reply_to(msg,"⏰ Koi schedule nahi."); return
            long(msg.chat.id,"*⏰ Schedules:*\n\n"+"\n".join([f"🆔`{x['id']}` ⏰`{x['time']}` {x['message']}" for x in s]))

        @bot.message_handler(commands=["delschedule"])
        @auth
        def cmd_delsched(msg):
            p=msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/delschedule <id>`"); return
            try:
                did=int(p[1]); s=load_schedules(); ns=[x for x in s if x["id"]!=did]
                if len(ns)==len(s): bot.reply_to(msg,f"❌ ID `{did}` nahi mila.")
                else: save_schedules(ns); bot.reply_to(msg,f"🗑️ Schedule `{did}` delete!")
            except: bot.reply_to(msg,"❌ ID number hona chahiye.")

        # ── NOTES ──
        @bot.message_handler(commands=["note"])
        @auth
        def cmd_note(msg):
            p=msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/note <text>`"); return
            n=load_notes(); n.append({"text":p[1].strip(),"date":datetime.now().strftime("%d/%m %H:%M")}); save_notes(n)
            bot.reply_to(msg,f"📝 Saved!\n{p[1].strip()}")

        @bot.message_handler(commands=["notes"])
        @auth
        def cmd_notes(msg):
            n=load_notes()
            if not n: bot.reply_to(msg,"📝 Koi note nahi."); return
            long(msg.chat.id,"*📝 Notes:*\n\n"+"\n".join([f"`{i+1}.` {x['text']} _{x['date']}_" for i,x in enumerate(n)]))

        @bot.message_handler(commands=["delnote"])
        @auth
        def cmd_delnote(msg):
            p=msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/delnote <number>`"); return
            try:
                idx=int(p[1].strip())-1; n=load_notes()
                if 0<=idx<len(n): r=n.pop(idx); save_notes(n); bot.reply_to(msg,f"🗑️ _{r['text']}_")
                else: bot.reply_to(msg,"❌ Number galat.")
            except: bot.reply_to(msg,"❌ Number likho.")

        # ── AI ──
        @bot.message_handler(commands=["ai"])
        @auth
        def cmd_ai(msg):
            p=msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/ai <sawaal>`"); return
            t=bot.reply_to(msg,"🤖 _Soch raha hoon..._")
            try:
                ans=ask_ai(p[1].strip())
                bot.delete_message(msg.chat.id,t.message_id)
                long(msg.chat.id,f"🤖 *AI:*\n\n{ans}")
            except Exception as e: bot.reply_to(msg,f"❌ `{e}`")

        @bot.message_handler(commands=["setprovider"])
        @auth
        def cmd_setprov(msg):
            p=msg.text.split()
            if len(p)<2 or p[1].lower() not in ["pollinations","openrouter","openai"]:
                bot.reply_to(msg,"⚠️ `/setprovider pollinations|openrouter|openai`"); return
            c=load_config(); c["AI_PROVIDER"]=p[1].lower(); save_config(c)
            bot.reply_to(msg,f"✅ Provider: `{p[1].lower()}`")

        # ── SYSTEM ──
        @bot.message_handler(commands=["sysinfo"])
        @auth
        def cmd_sysinfo(msg):
            bot.reply_to(msg, self._sysinfo())

        @bot.message_handler(commands=["shell"])
        @auth
        def cmd_shell(msg):
            p=msg.text.split(maxsplit=1)
            if len(p)<2: bot.reply_to(msg,"⚠️ `/shell <cmd>`"); return
            long(msg.chat.id,f"```\n{shell(p[1].strip(),timeout=60)}\n```")

        @bot.message_handler(commands=["status"])
        @auth
        def cmd_status(msg):
            try: batt=open("/sys/class/power_supply/battery/capacity").read().strip()+"%"
            except: batt="N/A"
            c=load_config()
            bot.reply_to(msg,
                f"✅ *Status*\n━━━━━━━━━━━━━━\n"
                f"🤖 Bot: `Online`\n🔋 `{batt}`\n"
                f"🤖 AI: `{c.get('AI_PROVIDER','?')}`\n\n"
                f"⏰ Schedules: `{len(load_schedules())}`\n"
                f"💬 AutoReplies: `{len(load_autoreplies())}`\n"
                f"📝 Notes: `{len(load_notes())}`\n"
                f"📁 Files: `{len(os.listdir(DOWNLOADS))}`"
            )

        # ── TEXT FALLBACK ──
        @bot.message_handler(func=lambda m: True, content_types=["text"])
        @auth
        def handle_txt(msg):
            ars=load_autoreplies()
            for kw,rep in ars.items():
                if kw in msg.text.lower(): bot.reply_to(msg,f"🤖 *Auto:*\n{rep}"); return
            bot.reply_to(msg,"❓ `/cmds` — commands\n`/ai <sawaal>` — AI")

        # ── SCHEDULER ──
        def _sched_runner():
            last={}
            while self._running:
                now=datetime.now().strftime("%H:%M")
                for s in load_schedules():
                    if s["time"]==now and last.get(s["id"])!=now:
                        last[s["id"]]=now
                        try: bot.send_message(s["chat_id"],f"⏰ *Scheduled:*\n\n{s['message']}")
                        except: pass
                time.sleep(30)

        threading.Thread(target=_sched_runner, daemon=True).start()
        print("[AndroMate] Bot polling start...")
        bot.infinity_polling(timeout=20, long_polling_timeout=10)

    def _sysinfo(self):
        try: batt=open("/sys/class/power_supply/battery/capacity").read().strip()+"%"
        except: batt="N/A"
        uptime = shell("uptime -p")
        storage= shell("df -h /data | tail -1 | awk '{print $3\"/\"$2\" (\"$5\")'}")
        memory = shell("free -m | awk '/Mem:/{print $3\"MB / \"$2\"MB\"}'")
        return (f"📊 *System Info*\n\n"
                f"🔋 Battery: `{batt}`\n"
                f"⏱️ Uptime: `{uptime}`\n"
                f"💾 Storage: `{storage}`\n"
                f"🧠 Memory: `{memory}`")
