"""Proves an installation: both environments, the card, every model, one real Khmer sentence in the user's voice 2, checked.  .venv python scripts/self_test.py"""
import os, sys, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT


def main():
    os.chdir(ROOT); os.makedirs("work_tests/self_test", exist_ok=True); import voice_ref, soundfile as sf; from auto_dub import Worker; from profile_pc import profile
    print("settings chosen for this computer:", profile()); t = time.time(); c = dict(voice="2", semitones=1, formant=1.0); v = "work_tests/self_test"; ref = voice_ref.make(v, "man", c); km = "ថ្ងៃនេះមេឃល្អណាស់។ តោះ យើងទៅផ្សារជាមួយគ្នា!"; J = []
    for q in range(12):
        o = f"{v}/say_{q}.wav"; J.append(dict(out=o, text=km, ref=ref, secs=6, seed=q))
        if os.path.exists(o): os.remove(o)
    g = Worker(".venv-omni/Scripts/python.exe", "worker_vox.py"); j = Worker(".venv/Scripts/python.exe", "worker_judge.py"); g(cmd="gen", steps=10, jobs=J); a = time.time(); R = j(cmd="score", items=[dict(p=x["out"], km=km, ref=ref) for x in J])
    for w in (g, j): w.p.stdin.close()
    good = [r for r in R if r["cer"] < .35 and r["sim"] > .6 and r["speech"] > .8]; print("good sentences %d of 12, sound %.0f s, whole test %.0f s" % (len(good), sum(sf.info(x["out"]).duration for x in J), time.time() - t))
    assert len(good) >= 8, "the voices do not come out right on this computer"; print("SELF TEST PASSED")


if __name__ == "__main__": main()
