import asyncio, time, urllib.parse
import requests

try:
    import edge_tts
    HAVE_EDGE = True
except ImportError:
    HAVE_EDGE = False
    from gtts import gTTS

STYLE = ("vibrant 2D cartoon animation style, Pixar-like, clean lines, "
         "detailed colorful background, cinematic lighting, "
         "no text, no watermark, ")

def make_image(prompt, path, seed=7):
    full = (STYLE + prompt)[:700]
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(full)
           + f"?width=768&height=1344&nologo=true&model=flux&seed={seed}")
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=150)
            if r.status_code == 200 and r.headers.get(
                    "content-type", "").startswith("image"):
                with open(path, "wb") as f:
                    f.write(r.content)
                return True
        except Exception:
            pass
        time.sleep(4 * (attempt + 1))
    return False

VOICES = {
    "hi": {"male": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural"},
    "en": {"male": "en-US-GuyNeural", "female": "en-US-JennyNeural"},
}

def _lang(text):
    return "hi" if any("\u0900" <= c <= "\u097f" for c in text) else "en"

async def make_voice(text, voice_type, path):
    lang = _lang(text)
    if HAVE_EDGE:
        base = "female" if voice_type in ("female", "child") else "male"
        pitch = {"child": "+25Hz", "old": "-8Hz"}.get(voice_type, "+0Hz")
        rate = "-10%" if voice_type == "old" else "+0%"
        await edge_tts.Communicate(
            text, VOICES[lang][base], rate=rate, pitch=pitch).save(path)
    else:
        await asyncio.to_thread(lambda: gTTS(text=text, lang=lang).save(path))
