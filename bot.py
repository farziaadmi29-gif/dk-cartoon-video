import os, asyncio
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (ApplicationBuilder, CommandHandler,
                          MessageHandler, ContextTypes, filters)
from story import make_scenes

load_dotenv()

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Namaste! Mujhe kahani ki script bhejo.\n"
        "Ya /topic ke baad topic likho, jaise:\n/topic lalchi kauwa")

async def handle(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await run(update, update.message.text, False)

async def topic(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    t = " ".join(ctx.args)
    if not t:
        await update.message.reply_text("Topic bhi likho: /topic lalchi kauwa")
        return
    await run(update, t, True)

async def run(update, text, topic_mode):
    msg = await update.message.reply_text("Kahani scenes mein tod raha hoon...")
    try:
        data = await asyncio.to_thread(make_scenes, text, topic_mode)
    except Exception as e:
        await msg.edit_text(f"Error aaya: {e}")
        return

    out = f"🎬 {data['title']}\n\n👥 Characters:\n"
    for c in data["characters"]:
        out += f"• {c['name']} ({c['voice']})\n"
    for i, s in enumerate(data["scenes"], 1):
        out += f"\nScene {i}: {s['narration']}\n"
        for d in s["dialogues"]:
            out += f"  {d['character']}: {d['text']}\n"
    await msg.edit_text(out[:4000])

app = ApplicationBuilder().token(os.getenv("BOT_TOKEN")).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("topic", topic))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
app.run_polling()
