"""Pipeline 100 % gratuit : idée -> script (Groq) -> images (Pollinations) -> voix+sous-titres (Edge-TTS)
-> montage (FFmpeg) -> upload YouTube. Lancé par GitHub Actions."""
import asyncio, glob, json, os, random, re, subprocess, sys, time, urllib.parse
import requests, edge_tts

THEME, IDEA = os.environ["THEME"], os.environ["IDEA"]
OUT = "out"; os.makedirs(OUT, exist_ok=True)
VOICE = os.environ.get("VOICE", "fr-FR-RemyMultilingualNeural")
STYLES = {
    "Fruit 3D": "cute 3D animated fruit characters, Pixar style, glossy, vibrant colors",
    "Animaux 3D": "hyperrealistic 3D anthropomorphic animals in clothes, cinematic lighting",
    "Tchiki brr": "absurd surreal brainrot meme, bizarre hybrid creatures, chaotic funny, hyper detailed 3D",
    "Humains cartoon": "3D cartoon humans, Pixar style, expressive faces, warm light",
    "Objets 3D": "anthropomorphic 3D objects with faces and arms, glossy product render",
    "Roblox": "Roblox game screenshot style, blocky characters, colorful map",
}
STYLE = STYLES.get(THEME, STYLES["Fruit 3D"])

def sh(*a):
    p = subprocess.run(a, capture_output=True, text=True)
    if p.returncode: sys.exit("ERREUR ffmpeg:\n" + p.stderr[-1500:])
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))

# 1. Script
prompt = f"""Tu écris un script de YouTube Short viral (35 secondes max) en français.
Thème: {THEME}. Idée: {IDEA}
Réponds UNIQUEMENT en JSON: {{"title": "titre accrocheur FR", "characters": "description visuelle EN précise et fixe de chaque personnage (visage, couleurs, tenue)", "scenes": [{{"narration": "1 ou 2 phrases courtes FR, ton punchy", "visual": "description EN de l'image de la scène"}}]}}
6 à 8 scènes. Accroche choc dans la première scène, chute dans la dernière."""
if os.environ.get("GROQ_API_KEY"):  # gratuit, sans carte bancaire
    H = {"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]}
    m = requests.get("https://api.groq.com/openai/v1/models", headers=H, timeout=30)
    if not m.ok: sys.exit(f"Groq (clé ?) {m.status_code}: {m.text}")
    bad = ("whisper", "guard", "tts", "orpheus", "playai", "embed", "safeguard", "prompt")
    ids = [x["id"] for x in m.json()["data"] if not any(b in x["id"] for b in bad)]
    pref = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant"]
    model = os.environ.get("GROQ_MODEL") or next((p for p in pref if p in ids), ids[0])
    print("modèle Groq :", model)
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=120, headers=H,
        json={"model": model, "response_format": {"type": "json_object"},
              "messages": [{"role": "user", "content": prompt}]})
    if not r.ok: sys.exit(f"Groq {r.status_code}: {r.text}")
    script = json.loads(r.json()["choices"][0]["message"]["content"])
else:  # secours : Gemini
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')}:generateContent",
        params={"key": os.environ["GEMINI_API_KEY"]}, timeout=120,
        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}})
    r.raise_for_status()
    script = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
json.dump(script, open(f"{OUT}/script.json", "w"), ensure_ascii=False, indent=1)
seed = random.randint(1, 10**6)  # même seed pour toutes les scènes = persos plus constants

# 2. Images
def image(i, visual):
    p = f"{STYLE}. Characters: {script['characters']}. Scene: {visual}. vertical 9:16, no text"
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p) + f"?width=1080&height=1920&seed={seed}&model=flux&nologo=true"
    for t in range(4):
        try:
            x = requests.get(url, timeout=180)
            if x.ok and x.headers.get("content-type", "").startswith("image"):
                open(f"{OUT}/s{i}.jpg", "wb").write(x.content); return
        except requests.RequestException: pass
        time.sleep(8 * (t + 1))
    if i > 0: sh("cp", f"{OUT}/s{i-1}.jpg", f"{OUT}/s{i}.jpg")  # secours
    else: sys.exit("Impossible de générer la première image")

# 3. Voix + mots horodatés
async def voice(i, text):
    words = []
    with open(f"{OUT}/a{i}.mp3", "wb") as f:
        async for c in edge_tts.Communicate(text, VOICE, boundary="WordBoundary").stream():
            if c["type"] == "audio": f.write(c["data"])
            elif c["type"] == "WordBoundary": words.append((c["offset"] / 1e7, c["text"]))
    return words

def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
clips, events, t0 = [], [], 0.0
for i, s in enumerate(script["scenes"]):
    image(i, s["visual"])
    words = asyncio.run(voice(i, s["narration"]))
    d = dur(f"{OUT}/a{i}.mp3") + 0.3
    if not words:  # secours si Edge-TTS ne renvoie pas les mots
        ws = s["narration"].split(); words = [(k * (d - 0.3) / len(ws), w) for k, w in enumerate(ws)]
    sh("ffmpeg", "-y", "-i", f"{OUT}/s{i}.jpg", "-i", f"{OUT}/a{i}.mp3",
       "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='min(zoom+0.0007,1.15)':d={int(d*30)+2}:s=1080x1920:fps=30,format=yuv420p",
       "-af", "apad=pad_dur=0.3", "-t", f"{d:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "44100", "-ac", "2", f"{OUT}/c{i}.mp4")
    clips.append(f"c{i}.mp4")
    for k in range(0, len(words), 3):  # sous-titres par groupes de 3 mots
        g = words[k:k+3]; end = words[k+3][0] if k + 3 < len(words) else d - 0.1
        events.append(f"Dialogue: 0,{ts(t0+g[0][0])},{ts(t0+end)},S,,0,0,0,,{' '.join(w for _, w in g).upper()}")
    t0 += d
    print(f"scène {i+1}/{len(script['scenes'])} ok", flush=True)

open(f"{OUT}/subs.ass", "w", encoding="utf-8").write(
"[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
"Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\n"
"Style: S,DejaVu Sans,86,&H0000F0FF,&H00000000,1,1,7,2,2,60,60,520\n\n[Events]\n"
"Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "\n".join(events) + "\n")

# 4. Montage final : concat + musique + sous-titres
open(f"{OUT}/list.txt", "w").write("".join(f"file '{c}'\n" for c in clips))
sh("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt", "-c", "copy", f"{OUT}/all.mp4")
music = glob.glob("music/*.mp3")
if music:
    sh("ffmpeg", "-y", "-i", f"{OUT}/all.mp4", "-stream_loop", "-1", "-i", random.choice(music), "-filter_complex",
       f"[0:v]ass={OUT}/subs.ass[v];[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
       "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", f"{OUT}/final.mp4")
else:
    sh("ffmpeg", "-y", "-i", f"{OUT}/all.mp4", "-vf", f"ass={OUT}/subs.ass", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "copy", f"{OUT}/final.mp4")
print("vidéo prête")

# 5. Upload YouTube (si les secrets sont là)
if os.environ.get("YT_REFRESH_TOKEN"):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"])
    title = re.sub(r"\s+", " ", script["title"])[:88] + " #shorts"
    body = {"snippet": {"title": title, "description": f"{IDEA}\n\n#shorts #ia #{THEME.replace(' ', '').lower()}", "categoryId": "24"},
            "status": {"privacyStatus": os.environ.get("PRIVACY", "public"), "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    res = build("youtube", "v3", credentials=cred).videos().insert(part="snippet,status", body=body,
          media_body=MediaFileUpload(f"{OUT}/final.mp4", mimetype="video/mp4", resumable=True)).execute()
    print("Posté : https://youtube.com/shorts/" + res["id"])
else:
    print("Pas de compte YouTube connecté : la vidéo est dans les artifacts du workflow.")
