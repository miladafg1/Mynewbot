import telebot
import re
import json
from telebot import types

# -----------------------------
#   تنظیمات اولیه
# -----------------------------

TOKEN = "8594444224:AAEQtZWcvmHURX6vyYOM60ifGJuRxrvV2r4"   # توکن ربات
bot = telebot.TeleBot(TOKEN)

# فایل ذخیره ادمین‌ها
ADMINS_FILE = "admins.json"

# -----------------------------
#   توابع کمکی
# -----------------------------

def load_admins():
    try:
        with open(ADMINS_FILE, "r") as f:
            return json.load(f)
    except:
        return {"owner": None, "admins": []}

def save_admins(data):
    with open(ADMINS_FILE, "w") as f:
        json.dump(data, f, indent=4)

admins = load_admins()

def is_admin(user_id):
    return user_id == admins["owner"] or user_id in admins["admins"]

# -----------------------------
#   الگوی تشخیص لینک
# -----------------------------

LINK_REGEX = re.compile(
    r"(https?://\S+|t\.me/\S+|telegram\.me/\S+|@\w+)",
    re.IGNORECASE
)

# -----------------------------
#   شروع ربات
# -----------------------------

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id

    # اگر اولین بار است، این کاربر Owner می‌شود
    if admins["owner"] is None:
        admins["owner"] = user_id
        admins["admins"].append(user_id)
        save_admins(admins)
        bot.send_message(user_id, "👑 شما به عنوان سازنده ربات ثبت شدید.")

    # اگر Owner باشد
    if user_id == admins["owner"]:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("➕ افزودن ادمین", "📋 لیست ادمین‌ها")
        markup.add("⚙️ تنظیمات ضد لینک", "📢 ارسال پیام همگانی")
        bot.send_message(user_id, "سلام سازنده عزیز 👑\nاز منوی زیر استفاده کن:", reply_markup=markup)
        return

    # اگر ادمین معمولی باشد
    if is_admin(user_id):
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("⚙️ تنظیمات ضد لینک")
        bot.send_message(user_id, "سلام ادمین عزیز 🌟", reply_markup=markup)
        return

    # کاربران معمولی
    bot.send_message(user_id, "سلام! من ربات مدیریت گروه هستم 🌟")

# -----------------------------
#   افزودن ادمین
# -----------------------------

@bot.message_handler(func=lambda m: m.text == "➕ افزودن ادمین")
def ask_admin_id(message):
    if message.from_user.id != admins["owner"]:
        return
    bot.send_message(message.chat.id, "آیدی عددی کاربر را ارسال کن:")
    bot.register_next_step_handler(message, add_admin)

def add_admin(message):
    if message.from_user.id != admins["owner"]:
        return

    try:
        new_admin = int(message.text)
        if new_admin not in admins["admins"]:
            admins["admins"].append(new_admin)
            save_admins(admins)
            bot.send_message(message.chat.id, "✔️ ادمین جدید اضافه شد.")
        else:
            bot.send_message(message.chat.id, "این کاربر قبلاً ادمین بوده.")
    except:
        bot.send_message(message.chat.id, "❌ آیدی معتبر نیست.")

# -----------------------------
#   لیست ادمین‌ها
# -----------------------------

@bot.message_handler(func=lambda m: m.text == "📋 لیست ادمین‌ها")
def list_admins(message):
    if message.from_user.id != admins["owner"]:
        return

    text = "👑 لیست ادمین‌ها:\n\n"
    for admin in admins["admins"]:
        text += f"- {admin}\n"

    bot.send_message(message.chat.id, text)

# -----------------------------
#   تنظیمات ضد لینک
# -----------------------------

@bot.message_handler(func=lambda m: m.text == "⚙️ تنظیمات ضد لینک")
def anti_link_settings(message):
    if not is_admin(message.from_user.id):
        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🔴 خاموش کردن ضد لینک", "🟢 روشن کردن ضد لینک")
    markup.add("🔙 برگشت")
    bot.send_message(message.chat.id, "تنظیمات ضد لینک:", reply_markup=markup)

# -----------------------------
#   ضد لینک در گروه
# -----------------------------

anti_link_enabled = True

@bot.message_handler(func=lambda m: m.text == "🟢 روشن کردن ضد لینک")
def enable_anti_link(message):
    global anti_link_enabled
    anti_link_enabled = True
    bot.send_message(message.chat.id, "🟢 ضد لینک فعال شد.")

@bot.message_handler(func=lambda m: m.text == "🔴 خاموش کردن ضد لینک")
def disable_anti_link(message):
    global anti_link_enabled
    anti_link_enabled = False
    bot.send_message(message.chat.id, "🔴 ضد لینک غیرفعال شد.")

# -----------------------------
#   حذف لینک‌ها در گروه
# -----------------------------

@bot.message_handler(func=lambda m: True, content_types=['text'])
def anti_link(message):
    if message.chat.type == "private":
        return

    if not anti_link_enabled:
        return

    text = message.text or ""

    if not LINK_REGEX.search(text):
        return

    user_id = message.from_user.id
    chat_id = message.chat.id

    # چک ادمین بودن
    try:
        member = bot.get_chat_member(chat_id, user_id)
        if member.status in ["administrator", "creator"]:
            return
    except:
        pass

    # حذف پیام
    try:
        bot.delete_message(chat_id, message.message_id)
    except:
        pass

    # هشدار
    try:
        bot.send_message(chat_id, f"🚫 {message.from_user.first_name} ارسال لینک ممنوع است.")
    except:
        pass

# -----------------------------
#   اجرای ربات
# -----------------------------

print("ربات روشن شد...")
bot.infinity_polling()