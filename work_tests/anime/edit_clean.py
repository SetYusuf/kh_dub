p="scripts/anime_clean.py";s=open(p,encoding="utf-8").read()
# names the user gave on 2026-12-27; the old recordings are the same ones under a new name
s=s.replace('"male bg.wav": ("male_bg", 1, .5, 3)','"uncle male voice.wav": ("male_bg", 1, .5, 3)').replace('"famale main.wav": ("female_main", 0, .5, 3)','"famale main_make_the sound clearer.wav": ("female_main", 0, .5, 3)').replace('"female tengeer.wav": ("female_teen", 0, .5, 2)','"friend of female character.wav": ("female_teen", 0, .5, 2)')
s=s.replace('"kid.wav": ("kid", 0, .6, 2)}','''"kid.wav": ("kid", 0, .6, 2),
     # 2026-12-27. "speed" and "warm": what the user wrote in the file name
     "auntie_voice_adjust her voice like ahuman'.mp3": ("female_auntie", 0, .3, 6), "bg_male_voice.wav": ("male_extra", 1, .4, 3), "big fat male character.wav": ("male_fat", 1, .4, 6), "female_who_doesnt_talk_much_villian_hero_make her voice abit warm and abit faster.wav": ("female_quiet", 0, .3, 6),
     "friewnd of main character.wav": ("male_friend", 1, .7, 0), "grandma_finalize.mp3": ("female_grandma", 0, .4, 2), "grandpa_voice.mpeg": ("male_grandpa", 1, .4, 5), "kid 2.wav": ("kid2", 0, .3, 2), "mom voice.wav": ("female_mom", 0, .4, 3), "old man villain.wav": ("male_oldvillain", 1, .4, 6),
     "side female villain_make sure to fix the sound.wav": ("female_sidevillain", 0, .5, 3), "side villian_make he voice abit faster.wav": ("male_sidevillain", 1, .4, 4), "the one girl that doesnt talk much.mp3": ("female_silent", 0, .3, 4)}
SPEED = {"female_quiet": 1.08, "male_sidevillain": 1.08}; WARM = {"female_quiet": 2.0}  # speaking speed (pitch stays) and body of the voice, dB''')
s=s.replace('''    z = z * .09 /''','''    if n in WARM: F = np.fft.rfft(z); q = np.fft.rfftfreq(len(z), 1 / r); z = np.fft.irfft(F * 10 ** (WARM[n] * np.exp(-(np.log2(np.maximum(q, 1) / 320) / .9) ** 2) / 20), len(z))
    if n in SPEED: import parselmouth; from parselmouth.praat import call; z = call(parselmouth.Sound(z.astype("f8"), r), "Lengthen (overlap-add)", 75 if man else 120, 600, 1 / SPEED[n]).values[0]
    z = z * .09 /''')
s=s.replace('x.map(one, F.items())','x.map(one, [i for i in F.items() if len(sys.argv) < 2 or i[1][0] in sys.argv[1].split(",")])')
open(p,"w",encoding="utf-8").write(s)
