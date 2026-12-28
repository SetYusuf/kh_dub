"""Every man's own emotion clips, spoken straight in his own voice, once for each voice and kept for every video.
Before, the example of another man was pushed through the voice changer: it lost its clean sound and its melody, and the lines it led sounded like a robot (user, 2026-12-25).
Same directions and sentences as the approved man/uncle examples; part of the tries follow the approved example itself.   python scripts/own_acting.py 17:0 2:1 [feeling,feeling]"""
import os, sys, json, time, numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path[:0] = [ROOT + "/scripts"]; os.chdir(ROOT)
import engine, voice_ref; J = lambda p: json.load(open(p, encoding="utf-8")); VM = J("voices_map.json")
# folder: energy, highest rise in semitones, how he acts, what he says
D = {"normal_talk": (.52, 3, "relaxed everyday talk with a friend, normal volume", "ម៉េចហើយបងប្រុស? ស្អែកទំនេរអត់? ទៅញ៉ាំកាហ្វេគ្នា។"), "happy": (.74, 6, "very happy, proud, hearty voice", "ពិតមែនហ៎? អស្ចារ្យណាស់! ខ្ញុំធ្វើបានហើយ!"),
     "laughing": (.76, 7, "laughing out loud with his friends, hearty laugh", "[laughing] ហាហាហា! ឯងឆ្កួតមែនទែន! មើលវាទៅ!"), "annoyed": (.68, 5, "annoyed, losing patience", "ឈប់និយាយទៅ! ខ្ញុំធុញស្តាប់ណាស់ហើយ!"),
     "angry_shouting": (.90, 8, "furious, roaring at somebody from the chest", "ចេញពីផ្ទះអញភ្លាម! កុំឲ្យអញឃើញមុខឯងទៀត!"), "shocked": (.80, 7, "shocked, cannot believe it", "ម៉េចអ៊ីចឹង? អ្នកណាធ្វើ? មិនគួរឲ្យជឿសោះ!"),
     "worried": (.58, 4, "worried, tense", "ម៉ោងប៉ុន្មានហើយ? ម៉េចគាត់នៅមិនទាន់មកទៀត?"), "sad": (.36, 2, "heartbroken, holding back tears", "ខ្ញុំ... ខ្ញុំមិនបានជួយគាត់ទេ... វាជាកំហុសរបស់ខ្ញុំ។"), "loving": (.48, 2, "warm, kind and sincere", "កុំបារម្ភអី ខ្ញុំនៅទីនេះ ខ្ញុំជួយឯងជានិច្ច។"),
     "scared_for_his_life": (.82, 8, "terrified, shouting for help, breathless", "រត់! រត់ទៅ! វាមកហើយ! ជួយផង!"), "whispering": (.30, 2, "speaking very low and quiet, hiding from danger", "ស្ងាត់... កុំមាត់... ពួកវានៅខាងក្រៅ។"), "tired": (.32, 1, "exhausted after work, slow", "ហត់ណាស់ថ្ងៃនេះ... ខ្ញុំចង់គេងហើយ។"), "begging": (.64, 5, "begging, voice breaking", "ខ្ញុំសុំអង្វរ... ឲ្យឱកាសខ្ញុំម្តងទៀត!")}
D["calling_out"] = (.84, 9, "calling his wife from far away with a clear, open, ringing voice, long vowels, relaxed throat, not hoarse", "អូន! អូននៅឯណា? អូនអើយ!")  # a clean call: rage and panic squeeze the throat (user, 2026-12-25: "something stuck in his throat")
# women: feelings without a locked clip. Folder names of Emotion_examples/female
F = {"loving": (.45, 3, "warm and caring, speaking gently to her husband, normal volume", "បង... អូនស្រឡាញ់បងណា... នៅជាមួយអូនណា។"), "worried": (.55, 4, "worried and uneasy, normal volume", "ម៉េចនៅមិនទាន់មកទៀត... ម៉ោងប៉ុន្មានហើយហ្នឹង?"),
     "sad": (.40, 3, "sad, close to tears", "ខ្ញុំ... ខ្ញុំមិនដឹងធ្វើម៉េចទៀតទេ..."), "scared": (.72, 6, "frightened, breath short", "មានអ្នកណានៅខាងក្រៅហ្នឹង? ខ្ញុំខ្លាចណាស់!")}
F.update({"normal_talk": (.52, 3, "relaxed everyday talk, normal volume", "ថ្ងៃនេះទៅផ្សារទេ? ខ្ញុំចង់ទិញបន្លែបន្តិច។"), "annoyed_and_angry": (.70, 5, "annoyed, scolding", "ឈប់និយាយទៅ! ខ្ញុំធុញណាស់ហើយ!"), "sad_annoyed": (.60, 4, "annoyed and disappointed, scolding a little", "ខ្ញុំប្រាប់ហើយ! ម៉េចមិនស្ដាប់ខ្ញុំ?"), "happy": (.74, 6, "very happy, cheering", "ល្អណាស់! អស្ចារ្យណាស់! ម្ដងទៀត!")})
girl = lambda v: str(v) in ("1", "3", "5", "9", "10", "11", "12", "19")
AGE = {"2": "young Cambodian man about 25", "6": "young Cambodian man about 25", "16": "young Cambodian man about 25", "17": "young Cambodian man about 25", "4": "old Cambodian man about 70", "15": "old Cambodian man about 70", "9": "Cambodian woman about 35", "10": "Cambodian woman about 30", "12": "Cambodian woman about 55", "3": "old Cambodian woman", "11": "old Cambodian woman"}
home = lambda v, s: "locked_voices/own_%s_%g" % (v, s)


def make(who, feel=None, log=print):
    import examples; jobs, it = [], []; R = {}
    for v, s in who:
        h = home(v, s); os.makedirs(h + "/try", exist_ok=True); c = dict(voice=str(v), semitones=float(s), formant=1., way="own"); R[v, s] = voice_ref.own(h, "his", c, "long") if os.makedirs(h + "/refs", exist_ok=True) is None else 0; have = J(h + "/clips.json") if os.path.exists(h + "/clips.json") else {}
        for f in feel or D:
            if f in have or f not in (F if girl(v) else D): continue
            ar, up, how, t = (F if girl(v) else D)[f]; lead = [x for w in (("female",) if girl(v) else ("uncle", "man")) for x in examples.lib(w).get(f, {}).get("clips", [])][:2]; plain = t.replace("[laughing] ", "")
            for q in range(8):
                x = dict(style="A%s, clear %s voice, " % (" " + AGE.get(str(v), "young Cambodian woman" if girl(v) else "Cambodian man about 45 years old"), "bright" if girl(v) else "masculine") + how) if q < 5 or not lead else dict(mood=ROOT + "/" + lead[q % len(lead)]["p"], mood_text=lead[q % len(lead)].get("text") or lead[q % len(lead)]["km"])
                o = f"{h}/try/{f}_{q}.wav"; jobs.append(dict(out=o, text=t if q < 5 else plain, secs=9, seed=q + 701, ref=R[v, s], **x)); it.append(dict(p=o, km=plain, ref=R[v, s], v=v, s=s, f=f))
    if not jobs: return
    g, j = engine.Live("worker_vox.py", log), engine.Live("worker_judge.py", log); g(cmd="gen", steps=10, jobs=jobs); X = j(cmd="score", items=it + [dict(p=p, km="", ref=p, v=v, s=s, f="REF") for (v, s), p in R.items()]); g.close(); j.close()
    base = {(i["v"], i["s"]): i["f0"] for i in X if i["f"] == "REF"}
    for v, s in who:
        h = home(v, s); C = J(h + "/clips.json") if os.path.exists(h + "/clips.json") else {}
        for f in {i["f"] for i in X if (i["v"], i["s"]) == (v, s)} - {"REF"}:
            ar, up, how, t = (F if girl(v) else D)[f]
            def cost(i): d = 12 * np.log2(i["f0"] / base[v, s]) if i["f0"] else 12; return 1.6 * max(0, ar - i["ar"]) + .7 * max(0, i["ar"] - ar - .05) + 1.2 * i["cer"] + 1.6 * max(0, .70 - i["sim"]) + .12 * max(0, d - up) + .1 * max(0, -d - 3) + .05 * max(0, 11 - i["hnr"]) - .015 * min(i["rng"], 10)
            B = sorted((i for i in X if (i["v"], i["s"], i["f"]) == (v, s, f)), key=cost)[:2]; C[f] = dict(clips=[dict(id=f"{f}_{os.path.basename(i['p'])[:-4].split('_')[-1]}", p=i["p"], text=i["km"], hz=i["f0"] or base[v, s]) for i in B])
            log("voice %s %-20s %s" % (v, f, "  |  ".join("energy %.2f (wanted %.2f) clean %.1f match %.2f wrong %.2f melody %.1f pitch %.0f" % (i["ar"], ar, i["hnr"], i["sim"], i["cer"], i["rng"], i["f0"]) for i in B)))
        json.dump(C, open(h + "/clips.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    f = sys.argv[-1].split(",") if ":" not in sys.argv[-1] else None; t = time.time(); W = [(a.split(":")[0], float(a.split(":")[1])) for a in sys.argv[1:] if ":" in a]; make(W, f); print("DONE %.0f s" % (time.time() - t))
