"""The Chinese-anime voices: every character of voice_for_chinese_anime acts every feeling in his or her own voice (user, 2026-12-26).
These voices are for Chinese anime ONLY, each one only for the kind of character its file is named after. Movies and dramas use Voice_folder.
Laugh, cry and scream without words are never made (the film's own sound stays); after_laughing / after_crying are WORDS spoken with the laugh or the tears still in the voice.
python scripts/anime_voices.py [voice,voice] [feeling,feeling]"""
import os, sys, json, time, numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path[:0] = [ROOT + "/scripts"]; os.chdir(ROOT); J = lambda p: json.load(open(p, encoding="utf-8"))
H = "locked_voices/anime/"; TRIES = 8; FROM = int(os.environ.get("DUB_FROM", 0))  # more tries of a weak feeling: DUB_FROM=8
# key: (woman?, who speaks, how such a character usually talks in these shows)
WHO = {"male_main": (0, "young Cambodian man about 25, clear masculine voice", "calm, sure of himself"), "male_villain": (0, "Cambodian man about 40, dark masculine voice", "cold, mocking"), "male_king": (0, "Cambodian man about 50, deep noble voice", "dignified, unhurried"),
       "male_master": (0, "Cambodian man about 60, deep wise voice", "slow, wise"), "male_bg": (0, "ordinary Cambodian man about 30, clear voice", "plain, everyday"), "female_main": (1, "Cambodian woman about 23, clear bright voice", "elegant, natural"),
       "female_teen": (1, "Cambodian girl about 17, clear lively voice", "lively, natural"), "female_villain": (1, "Cambodian woman about 35, steady cool voice", "cold, proud, unhurried"), "female_young": (1, "young Cambodian woman, light clear voice", "cheerful, natural"),
       "old_woman": (1, "old Cambodian woman about 70, clear voice", "slow, kind"), "kid": (1, "Cambodian child about 8, clear voice", "natural, playful"), "female_bg1": (1, "ordinary Cambodian woman about 28, clear voice", "plain, everyday"), "female_bg2": (1, "ordinary Cambodian woman about 35, clear voice", "plain, everyday"),
       # added by the user on 2026-12-27, named after the character; the notes in the file names are part of the direction
       "female_quiet": (1, "Cambodian woman about 24, calm low clear voice", "cool, few words, a little warm, brisk pace"), "female_silent": (1, "Cambodian woman about 25, calm soft voice", "quiet, few words"), "female_mom": (1, "Cambodian mother about 42, warm full voice", "warm, motherly, strong"), "female_auntie": (1, "Cambodian auntie about 50, natural human voice", "lively, chatting like a real neighbour"),
       "female_grandma": (1, "Cambodian grandmother about 72, clear voice", "slow, loving"), "female_sidevillain": (1, "Cambodian woman about 30, clear sharp voice", "sly, proud"), "male_extra": (0, "ordinary Cambodian villager about 35, clear voice", "plain, everyday"), "male_fat": (0, "huge heavy Cambodian man about 48, very deep low bass voice from the chest, low pitch", "heavy, slow, threatening"),
       "male_friend": (0, "young Cambodian man about 24, clear friendly voice", "friendly, easy"), "male_grandpa": (0, "Cambodian grandfather about 70, clear old voice", "lively old man, dignified"), "male_oldvillain": (0, "old Cambodian man about 65, dark voice", "cold, cunning"), "male_sidevillain": (0, "Cambodian man about 32, sharp voice", "sneaky, brisk pace"), "kid2": (1, "Cambodian child about 9, clear voice", "natural, playful")}
# feeling: energy wanted, highest rise in semitones, how, words, seconds. Every direction says "speaking": nothing may turn into sighing or moaning
E = {"normal": (.50, 3, "speaking normally, relaxed, normal volume", "ស្អែកព្រលឹម យើងចេញដំណើរជាមួយគ្នា។ ឯងត្រៀមខ្លួនរួចហើយឬនៅ?"),
     "happy": (.70, 5, "speaking happily, excited, smiling", "ពិតមែនហ៎? អស្ចារ្យណាស់! យើងឈ្នះហើយ!"),
     "after_laughing": (.70, 6, "speaking right after a good laugh, still laughing a little while talking", "ឯងនេះកំប្លែងមែន! ខ្ញុំសើចរហូតឈឺពោះហើយ!"),
     "sad": (.42, 2, "speaking sadly in a normal clear speaking voice, heavy heart, no sighing", "ខ្ញុំខំអស់ពីចិត្តហើយ តែនៅតែជួយគាត់មិនបាន។"),
     "after_crying": (.52, 4, "speaking clearly right after crying, voice a little shaky, no sighing", "គាត់ទៅចោលខ្ញុំហើយ។ ខ្ញុំមិនដឹងថាត្រូវធ្វើម៉េចទៀតទេ។"),
     "angry": (.68, 4, "speaking angrily, firm and annoyed", "ឈប់និយាយទៅ! ខ្ញុំធុញនឹងស្ដាប់ហើយ!"),
     "mad": (.86, 7, "furious, shouting clear words from the chest with an open throat", "ឯងហ៊ានក្បត់ខ្ញុំ! ថ្ងៃនេះ ខ្ញុំមិនលើកលែងឲ្យឯងទេ!"),
     "afraid": (.74, 6, "frightened, speaking fast and clearly, tense", "កុំចូលមក! មានអ្វីមួយនៅក្នុងទីងងឹតនោះ!"),
     "worried": (.56, 4, "worried, speaking with a tense clear voice", "គាត់ទៅយូរហើយ ម៉េចមិនទាន់ត្រឡប់មកវិញទៀត?"),
     "shocked": (.76, 7, "shocked, cannot believe it, speaking loudly and clearly", "ម៉េចអ៊ីចឹង? មិនអាចទៅរួចទេ! ឯងនៅរស់ទេហ៎?"),
     "warm": (.48, 3, "speaking kindly and sincerely, normal volume, calm", "កុំបារម្ភអី ខ្ញុំនៅទីនេះ ខ្ញុំនឹងការពារឯង។"),
     "begging": (.66, 5, "begging for somebody's life, urgent clear speech", "ខ្ញុំសូមអង្វរ! កុំធ្វើបាបគាត់ គាត់មិនដឹងរឿងអីទេ!"),
     "whispering": (.34, 3, "speaking very quietly, hiding from danger, clear words", "ស្ងាត់សិន កុំមាត់។ ពួកវានៅខាងក្រៅ។"),
     "cold": (.52, 2, "speaking coldly and proudly to an enemy, slow and firm", "ឯងគិតថា ឯងឈ្នះខ្ញុំបានឬ? ចាំមើលទៅ។")}
KID = {"normal": "ថ្ងៃនេះ ខ្ញុំទៅលេងនៅមាត់ទឹកជាមួយបង។ បងទៅទេ?", "mad": "ខ្ញុំខឹងបងហើយ! ខ្ញុំមិនលេងជាមួយបងទៀតទេ!", "angry": "ឈប់រំខានខ្ញុំទៅ! ខ្ញុំធុញហើយ!", "warm": "កុំបារម្ភអី ខ្ញុំនៅជាមួយបង។", "cold": "ខ្ញុំខ្លាំងជាងគេ! បងចាញ់ខ្ញុំហើយ!"}
KING = {k: v[3].replace("ខ្ញុំ", "យើង") for k, v in E.items() if k in ("mad", "cold", "warm", "angry")}
DEEP = {"male_fat"}  # giants: strength comes from the chest, the voice never climbs. In episode 1 of Beyond Time's Gaze he rose from 104 to 178 Hz and "sounded like a kid" (user, 2026-12-27)
def words(v, e): return KID.get(e, E[e][3]) if v.startswith("kid") else KING.get(e, E[e][3]) if v == "male_king" else E[e][3]


def drawn(p):
    """longest single sound held without a new syllable, seconds: talking stays under about .45, a moan or drawn sigh is far over"""
    import parselmouth; y, r = sf.read(p); s = parselmouth.Sound(y, r); f = s.to_pitch_ac(.01, 75, pitch_ceiling=650).selected_array["frequency"]; e = s.to_intensity(75, .01); v = np.array([e.get_value(.01 * k + .02) or 0 for k in range(len(f))]); v = np.nan_to_num(v)
    S = np.abs(np.fft.rfft(np.stack([np.pad(y[int(k * .01 * r):int(k * .01 * r) + int(.03 * r)], (0, max(0, int(.03 * r) - len(y[int(k * .01 * r):int(k * .01 * r) + int(.03 * r)])))) for k in range(len(f))]) * np.hanning(int(.03 * r)), axis=1))[:, :int(5000 * .03)]
    B = np.log(S.reshape(len(S), -1, 10).mean(2) + 1e-6); B -= B.mean(1, keepdims=True); d = np.r_[0, np.sqrt(((B[4:] - B[:-4]) ** 2).mean(1)), np.zeros(3)] if len(B) > 8 else np.zeros(len(f)); best = run = 0
    for k in range(len(f)): run = run + 1 if f[k] > 0 and v[k] > v.max() - 22 and d[min(k, len(d) - 1)] < .75 else 0; best = max(best, run)
    return best * .01


def refs():  # the clean copy of each voice, and the two background women made from the user's own women by size only (nothing is rebuilt by computer)
    return {v: f"{H}refs/{v}.wav" for v in WHO}


def cost(i, e, base):
    ar, up = E[e][:2]; d = 12 * np.log2(i["f0"] / base) if i["f0"] else 12; rate = len(i["km"].replace(" ", "")) / max(i["speech"], .1)
    return 1.6 * i["cer"] + 1.4 * max(0, abs(i["ar"] - ar) - .03) + 1.8 * max(0, .72 - i["sim"]) + (.25 * max(0, d - min(up, 1.5)) if i["v"] in DEEP else .12 * max(0, d - up)) + .1 * max(0, -d - 3) + .05 * max(0, 11 - i["hnr"]) + .03 * max(0, i["hnr"] - 19) + 2.5 * max(0, i["drawn"] - .40) + .08 * max(0, 9 - rate) + .08 * max(0, rate - 18) - .012 * min(i["rng"], 9) + (2 if not i["f0"] or i["speech"] < .8 else 0)


def make(who, feel, log=print):
    import engine; from concurrent.futures import ThreadPoolExecutor; R = refs(); jobs, it = [], []
    for v in who:
        for e in feel:
            t = words(v, e); w = WHO[v]
            for q in range(FROM, FROM + TRIES): o = f"{H}try/{v}/{e}_{q}.wav"; jobs.append(dict(out=o, text=("[laughing] " if e == "after_laughing" and q - FROM < TRIES // 2 else "") + t, style="A %s, %s, %s%s" % (w[1], w[2] if e in ("normal", "cold", "warm", "angry") else "natural", E[e][2] + (", staying very low and deep, heavy chest voice" if v in DEEP else ""), ", quiet and relaxed, low energy" if FROM and E[e][0] < .55 else ", clean open voice, not hoarse" if FROM and e in ("mad", "shocked", "after_laughing", "happy") else ""), ref=R[v], secs=9, seed=q + 41)); it.append(dict(p=o, km=t, ref=R[v], v=v, e=e))
    g, j = engine.Live("worker_vox.py", log), engine.Live("worker_judge.py", log); g(cmd="gen", steps=10, jobs=jobs); X = j(cmd="score", items=it + [dict(p=R[v], km="", ref=R[v], v=v, e="REF") for v in who]); g.close(); j.close(); base = {i["v"]: i["f0"] for i in X if i["e"] == "REF"}; X = [i for i in X if i["e"] != "REF"]
    with ThreadPoolExecutor(6) as p: D = list(p.map(drawn, [i["p"] for i in X]))
    for i, d in zip(X, D): i["drawn"] = round(d, 2); i["cost"] = round(float(cost(i, i["e"], base[i["v"]])), 3); i["base"] = base[i["v"]]
    f = H + "scored.json"; old = J(f) if os.path.exists(f) else []; new = {i["p"] for i in X}; json.dump([i for i in old if i["p"] not in new] + X, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    for v in who:
        for e in feel: b = min((i for i in X if (i["v"], i["e"]) == (v, e)), key=lambda i: i["cost"]); log("%-14s %-14s cost %.2f energy %.2f/%.2f wrong %.2f same %.2f clean %.1f melody %.1f pitch %.0f (normal %.0f) longest sound %.2f" % (v, e, b["cost"], b["ar"], E[e][0], b["cer"], b["sim"], b["hnr"], b["rng"], b["f0"], b["base"], b["drawn"]))


if __name__ == "__main__":
    a = sys.argv[1:]; t = time.time(); make(a[0].split(",") if a and a[0] != "all" else list(WHO), a[1].split(",") if len(a) > 1 else list(E)); print("DONE %.0f s" % (time.time() - t))
