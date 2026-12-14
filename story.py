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
 "characters": [{"name": "...", "look": "...", "voice": "male/female/child/old"}],
 "scenes": [{"narration": "...",
             "dialogues": [{"character": "...", "text": "..."}],
             "image_prompt": "..."}]}

Rules:
- Hindi ya Hinglish kahani ho to narration aur dialogues Devanagari script mein likho.
- look: english mein, bahut detail se (umar, rang, kapde, chehra), taki har scene mein same dikhe.
- image_prompt: english mein, 30-40 shabd. Isme likho: kya ho raha hai, background, characters ka look (naam nahi, unka description), camera angle, lighting. Koi text ya likhawat image mein na ho.
- Har scene ka dialogues kam se kam 1 aur zyada se zyada 3 ho.
- 6 se 8 scenes rakho."""

    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    r = requests.post(url, json=body, timeout=240)
    r.raise_for_status()
    out = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(out)
