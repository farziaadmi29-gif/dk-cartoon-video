import os, json, requests

def make_scenes(text, topic_mode=False):
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    key = os.getenv("GEMINI_API_KEY")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"

    task = ("Is topic par 1-2 minute ki kahani likho: " if topic_mode
            else "Ye kahani script hai: ") + text
    prompt = task + """
Isse scenes mein todo. Sirf JSON do, is format mein:
{"title": "...",
 "characters": [{"name": "...", "look": "english mein look ka description", "voice": "male/female/child/old"}],
 "scenes": [{"narration": "...",
             "dialogues": [{"character": "...", "text": "..."}],
             "image_prompt": "english mein scene ka cartoon image prompt"}]}
Kahani ki bhasha wahi rakho. Hindi ya Hinglish ho to narration aur dialogues Devanagari script mein likho.
6 se 10 scenes rakho."""

    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    r = requests.post(url, json=body, timeout=90)
    r.raise_for_status()
    out = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(out)
