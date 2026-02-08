from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from gtts import gTTS
import random, datetime, os, time, json, threading, schedule

# ================= CONFIG =================
TOKEN = "8000092005:AAGYQDGbbCyZJuhzXQ1Kz2m_GjWGZeVoZks"
ADMIN_ID = "8457743022"  # numbers only

DATA_FILE = "user_data.json"
RATE_LIMIT_SECONDS = 2

# ================= DATA =================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(user_data, f, indent=2)

user_data = load_data()
last_message_time = {}

# ================= CONTENT =================
responses = {
    "sad": [
        "Arey yaar 😔 dil bhaari lag raha hai, par sab theek ho jayega ❤️",
        "Tum weak nahi ho, bas thak gaye ho 🤍"
    ],
    "lonely": [
        "Tum akela nahi ho 🤍 main yahin hoon",
        "Kabhi kabhi tanha lagta hai, par tum important ho 💫"
    ],
    "stress": [
        "Deep breath lo 😌 thoda slow ho jao",
        "Pressure temporary hota hai, tum permanent ho 💪"
    ],
    "angry": [
        "Gussa aana normal hai 😤 par control zaroori hai",
        "Reaction se pehle thoda ruk jao 🧘"
    ],
    "default": [
        "Main sun raha hoon 😊 batao",
        "Hmm… samajh raha hoon 🤔"
    ]
}

motivations = [
    "Tum kar sakte ho 💥 bas rukna mat",
    "Aaj nahi toh kal, jeet tumhari hogi 🏆",
    "Khud pe bharosa hi asli power hai 🔥"
]

calm_lines = [
    "Aankhein band karo… gehri saans lo 🌿",
    "Socho saari tension hawa mein dissolve ho rahi hai 😌"
]

# ================= UTILITIES =================
def human_delay():
    time.sleep(random.uniform(0.7, 1.6))

def detect_mood(text):
    t = text.lower()
    if any(w in t for w in ["sad","dukhi","rona","dard"]): return "sad"
    if any(w in t for w in ["lonely","akela","tanha"]): return "lonely"
    if any(w in t for w in ["stress","tension","pressure"]): return "stress"
    if any(w in t for w in ["gussa","angry","hate"]): return "angry"
    return "default"

def text_to_voice(text, filename):
    gTTS(text=text, lang="hi").save(filename)

def rate_limited(uid):
    now = time.time()
    last = last_message_time.get(uid, 0)
    if now - last < RATE_LIMIT_SECONDS:
        return True
    last_message_time[uid] = now
    return False

# ================= COMMANDS =================
def start(update, context):
    update.message.reply_text(
        "🤖 *Ultimate Emotional Hinglish Bot* ❤️\n\n"
        "Dil ki baat share karo.\n\n"
        "Commands:\n"
        "/motivate 💪\n"
        "/calm 🧘\n"
        "/mood 💭",
        parse_mode="Markdown"
    )

def motivate(update, context):
    human_delay()
    update.message.reply_text(random.choice(motivations))

def calm(update, context):
    human_delay()
    update.message.reply_text(random.choice(calm_lines))

def mood(update, context):
    uid = str(update.message.from_user.id)
    mood = user_data.get(uid, {}).get("mood", "detect nahi hua")
    update.message.reply_text(f"💭 Tumhara last mood: *{mood}*", parse_mode="Markdown")

# ================= ADMIN =================
def admin_stats(update, context):
    if str(update.message.from_user.id) != ADMIN_ID:
        return
    total_users = len(user_data)
    update.message.reply_text(f"📊 Total users: {total_users}")

def broadcast(update, context):
    if str(update.message.from_user.id) != ADMIN_ID:
        return
    msg = " ".join(context.args)
    for uid in user_data:
        try:
            context.bot.send_message(chat_id=int(uid), text=msg)
        except:
            pass
    update.message.reply_text("✅ Broadcast sent")

# ================= MAIN CHAT =================
def reply(update, context):
    uid = str(update.message.from_user.id)
    text = update.message.text

    if rate_limited(uid):
        return

    mood = detect_mood(text)
    hour = datetime.datetime.now().hour

    if uid not in user_data:
        user_data[uid] = {"mood": mood, "stats": {}, "context": []}

    user_data[uid]["mood"] = mood
    user_data[uid]["stats"][mood] = user_data[uid]["stats"].get(mood, 0) + 1
    user_data[uid]["context"].append(text)
    user_data[uid]["context"] = user_data[uid]["context"][-5:]  # short memory
    save_data()

    response = random.choice(responses[mood])

    if hour >= 22:
        response += "\n🌙 Raat ho gayi hai, rest bhi zaroori hai."
    elif hour <= 9:
        response += "\n☀️ Good morning! Aaj positive raho."

    human_delay()
    update.message.reply_text(response)

    if random.choice([True, False]):
        voice = "voice.mp3"
        text_to_voice(response, voice)
        update.message.reply_voice(voice=open(voice, "rb"))
        os.remove(voice)

# ================= GROUP JOIN =================
def welcome(update, context):
    update.message.reply_text("🤍 Welcome! Agar dil heavy ho, mujhse baat karo.")

# ================= DAILY MOTIVATION =================
def daily_motivation(context):
    for uid in user_data:
        try:
            context.bot.send_message(chat_id=int(uid), text=random.choice(motivations))
        except:
            pass

def scheduler(updater):
    schedule.every().day.at("08:00").do(daily_motivation, updater.bot)
    while True:
        schedule.run_pending()
        time.sleep(60)

# ================= BOT START =================
updater = Updater(TOKEN, use_context=True)
dp = updater.dispatcher

dp.add_handler(CommandHandler("start", start))
dp.add_handler(CommandHandler("motivate", motivate))
dp.add_handler(CommandHandler("calm", calm))
dp.add_handler(CommandHandler("mood", mood))
dp.add_handler(CommandHandler("stats", admin_stats))
dp.add_handler(CommandHandler("broadcast", broadcast))
dp.add_handler(MessageHandler(Filters.status_update.new_chat_members, welcome))
dp.add_handler(MessageHandler(Filters.text & ~Filters.command, reply))

threading.Thread(target=scheduler, args=(updater,), daemon=True).start()

updater.start_polling()
print("🤖 NEXT-LEVEL Ultimate Emotional Bot is LIVE")
updater.idle()
