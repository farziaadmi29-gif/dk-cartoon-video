import os, subprocess

W, H, FPS = 540, 960, 20
FONTS = "/system/fonts"

def run(cmd):
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False

def duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True)
    return float(r.stdout.strip())

def listfile(path, items):
    with open(path, "w") as f:
        for it in items:
            f.write(f"file '{os.path.abspath(it)}'\n")

def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

def make_ass(lines, path):
    head = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\n\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,"
        "SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,"
        "StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
        "Alignment,MarginL,MarginR,MarginV,Encoding\n"
        "Style: Default,Noto Sans Devanagari,30,&H00FFFFFF,&H000000FF,"
        "&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,0,2,30,30,110,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,"
        "MarginV,Effect,Text\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for a, b, t in lines:
            t = t.replace("\n", " ").replace("{", "").replace("}", "")
            f.write(f"Dialogue: 0,{ts(a)},{ts(b)},Default,,0,0,0,,{t}\n")

def motion(kind, n):
    c_x, c_y = "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"
    if kind == 0:
        z, x, y = f"min(1+0.15*on/{n},1.15)", c_x, c_y
    elif kind == 1:
        z, x, y = f"max(1.15-0.15*on/{n},1)", c_x, c_y
    elif kind == 2:
        z, x, y = "1.15", f"(iw-iw/zoom)*on/{n}", c_y
    elif kind == 3:
        z, x, y = "1.15", f"(iw-iw/zoom)*(1-on/{n})", c_y
    else:
        z, x, y = "1.15", c_x, f"(ih-ih/zoom)*(1-on/{n})"
    return (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,"
            f"crop={W*2}:{H*2},"
            f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}")

def fill_images(imgs):
    imgs = [i if i and os.path.exists(i) else None for i in imgs]
    last = None
    for k in range(len(imgs)):
        if imgs[k]:
            last = imgs[k]
        elif last:
            imgs[k] = last
    nxt = None
    for k in range(len(imgs) - 1, -1, -1):
        if imgs[k]:
            nxt = imgs[k]
        elif nxt:
            imgs[k] = nxt
    return imgs

def build_video(scenes, out_path):
    folder = os.path.dirname(out_path)
    imgs = fill_images([s[0] for s in scenes])
    clips = []

    for i, ((_, items), img) in enumerate(zip(scenes, imgs), 1):
        items = [(p, t) for p, t in items if os.path.exists(p)]
        if not items or not img:
            continue

        lst = os.path.abspath(f"{folder}/a{i}.txt")
        aud = os.path.abspath(f"{folder}/a{i}.m4a")
        listfile(lst, [p for p, _ in items])
        if not run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", aud]):
            continue

        lines, t = [], 0.0
        for p, text in items:
            d = duration(p)
            lines.append((t, t + d, text))
            t += d
        total = duration(aud)
        ass = os.path.abspath(f"{folder}/s{i}.ass")
        make_ass(lines, ass)

        n = max(int(total * FPS), 1)
        clip = os.path.abspath(f"{folder}/c{i}.mp4")
        base = ["ffmpeg", "-y", "-framerate", str(FPS), "-loop", "1",
                "-i", os.path.abspath(img), "-i", aud]
        enc = ["-t", f"{total:.2f}", "-r", str(FPS), "-c:v", "libx264",
               "-preset", "ultrafast", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-ar", "44100", "-ac", "2", clip]
        mv = motion((i - 1) % 5, n)
        subs = f",subtitles={ass}:fontsdir={FONTS}"
        static = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H}")
        ok = (run(base + ["-vf", mv + subs] + enc)
              or run(base + ["-vf", mv] + enc)
              or run(base + ["-vf", static] + enc))
        if ok:
            clips.append(clip)

    if not clips:
        return False
    lst = os.path.abspath(f"{folder}/clips.txt")
    listfile(lst, clips)
    return run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                "-c", "copy", os.path.abspath(out_path)])
