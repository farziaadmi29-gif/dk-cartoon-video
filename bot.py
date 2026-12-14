import os, asyncio, time
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (ApplicationBuilder, CommandHandler,
                          MessageHandler, ContextTypes, filters)
from story import make_scenes
from media import make_image, make_voice
from video import build_video

load_dotenv()

def clean(e):
    return str(e).split("?key=")[0]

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

async def voice(text, vtype, path, items, label=""):
    try:
        await make_voice(text, vtype, path)
        items.append((path, f"{label}{text}"))
    except Exception:
        pass

async def run(update, text, topic_mode):
    msg = await update.message.reply_text("Kahani scenes mein tod raha hoon...")
    try:
        data = await asyncio.to_thread(make_scenes, text, topic_mode)
    except Exception as e:
        await msg.edit_text(f"Error aaya: {clean(e)}")
        return

    chars = {c["name"]: c for c in data["characters"]}
    scenes = data["scenes"]
    folder = f"out/{update.effective_chat.id}_{int(time.time())}"
    os.makedirs(folder, exist_ok=True)
    result = []

    for i, s in enumerate(scenes, 1):
        await msg.edit_text(f"Scene {i}/{len(scenes)} ban raha hai...")
        img, items = None, []
        try:
            names = {d["character"] for d in s["dialogues"]}
            looks = "; ".join(f"{n}: {chars[n]['look']}"
                              for n in names if n in chars)
            prompt = f"{s['image_prompt']}. Characters: {looks}"
            path = f"{folder}/scene{i}.jpg"
            if await asyncio.to_thread(make_image, prompt, path):
                img = path

            await voice(s["narration"], "male",
                        f"{folder}/scene{i}_0.mp3", items)
            for j, d in enumerate(s["dialogues"], 1):
                vt = chars.get(d["character"], {}).get("voice", "male")
                await voice(d["text"], vt, f"{folder}/scene{i}_{j}.mp3",
                            items, f"{d['character']}: ")
        except Exception as e:
            await update.message.reply_text(f"Scene {i} mein error: {clean(e)}")
        result.append((img, items))

    await msg.edit_text("Video jod raha hoon, thoda ruko...")
    final = f"{folder}/final.mp4"
    ok = await asyncio.to_thread(build_video, result, final)
    if ok:
        with open(final, "rb") as f:
            await update.message.reply_video(
                f, caption=data["title"], supports_streaming=True,
                width=540, height=960)
        await msg.edit_text("Ho gaya! ✅")
    else:
        await msg.edit_text("Video nahi ban paya. Termux mein ffmpeg hai?")

app = (ApplicationBuilder().token(os.getenv("BOT_TOKEN"))
       .read_timeout(300).write_timeout(300).build())
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("topic", topic))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
app.run_polling()
