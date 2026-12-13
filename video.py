import os, subprocess

W, H = 540, 960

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

def build_video(scenes, out_path):
    folder = os.path.dirname(out_path)
    clips, last_img = [], None
    for i, (img, audios) in enumerate(scenes, 1):
        audios = [a for a in audios if os.path.exists(a)]
        if img and os.path.exists(img):
            last_img = img
        if not audios or not last_img:
            continue

        lst = os.path.abspath(f"{folder}/a{i}.txt")
        aud = os.path.abspath(f"{folder}/a{i}.m4a")
        listfile(lst, audios)
        if not run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", aud]):
            continue

        dur = duration(aud)
        clip = os.path.abspath(f"{folder}/c{i}.mp4")
        base = ["ffmpeg", "-y", "-loop", "1", "-i", os.path.abspath(last_img),
                "-i", aud]
        enc = ["-t", f"{dur:.2f}", "-r", "20", "-c:v", "libx264",
               "-preset", "ultrafast", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-ar", "44100", "-ac", "2", clip]
        zoom = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,"
                f"crop={W*2}:{H*2},"
                f"zoompan=z='min(zoom+0.0006,1.15)':d=1:"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=20")
        static = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H}")
        if not run(base + ["-vf", zoom] + enc):
            if not run(base + ["-vf", static] + enc):
                continue
        clips.append(clip)

    if not clips:
        return False
    lst = os.path.abspath(f"{folder}/clips.txt")
    listfile(lst, clips)
    return run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                "-c", "copy", os.path.abspath(out_path)])
