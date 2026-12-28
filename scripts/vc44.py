"""Stage: 44.1 kHz Seed-VC that keeps the acted pitch line and gives it a sample's timbre.
python vc44.py jobs.json     job: {src, out, ref, semi}  (semi = semitones added after centring on the sample's own pitch)"""
import os, sys, json, argparse, time, numpy as np
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import FAST as ROOT; SV = os.path.join(ROOT, "tools", "seed-vc")


class VC44:
    def __init__(self):
        cwd = os.getcwd(); os.chdir(SV); sys.path.insert(0, SV)
        import inference as inf, torch, torchaudio, librosa
        self.m, self.sem, self.f0, self.voc, self.camp, self.mel, _ = inf.load_models(argparse.Namespace(f0_condition=True, checkpoint=None, config=None, fp16=True))
        os.chdir(cwd); self.t, self.ta, self.lb, self.refs = torch, torchaudio, librosa, {}

    def _pre(self, p):
        x = self.t.tensor(self.lb.load(p, sr=44100)[0][:44100 * 20])[None].float().cuda()
        x16 = self.ta.functional.resample(x, 44100, 16000)
        return self.mel(x), self.sem(x16), x16, self.t.from_numpy(self.f0(x16[0], thred=0.03)).float().cuda()[None]

    def ref(self, p):
        if p not in self.refs:
            mel, S, x16, f = self._pre(p)
            fb = self.ta.compliance.kaldi.fbank(x16, num_mel_bins=80, dither=0, sample_frequency=16000)
            st = self.camp((fb - fb.mean(0, keepdim=True))[None])
            c = self.m.length_regulator(S, ylens=self.t.LongTensor([mel.size(2)]).cuda(), n_quantizers=3, f0=f)[0]
            self.refs[p] = (mel, st, c, f[f > 1].log().median())
        return self.refs[p]

    def __call__(self, src, ref, semi=0.0, steps=25, cfg=0.7):
        t = self.t
        with t.no_grad():
            mel2, st, pc, med = self.ref(ref); mel, S, _, f = self._pre(src); v = f > 1
            if v.any(): f[v] = (f[v].log() - f[v].log().median() + med + semi * np.log(2) / 12).exp()
            c = self.m.length_regulator(S, ylens=t.LongTensor([mel.size(2)]).cuda(), n_quantizers=3, f0=f)[0]
            cat = t.cat([pc, c], 1)
            with t.autocast("cuda", dtype=t.float16):
                o = self.m.cfm.inference(cat, t.LongTensor([cat.size(1)]).cuda(), mel2, st, None, steps, inference_cfg_rate=cfg)
            return self.voc(o[:, :, mel2.size(-1):].float()).squeeze().cpu().numpy().astype(np.float32)


if __name__ == "__main__":
    import soundfile as sf
    jobs = [j for j in json.load(open(sys.argv[1], encoding="utf-8")) if not os.path.exists(j["out"])]
    if jobs:
        jobs = [{**j, "src": os.path.abspath(j["src"]), "out": os.path.abspath(j["out"]), "ref": os.path.abspath(j["ref"])} for j in jobs]
        vc = VC44(); t0 = time.time()
        for j in jobs:
            os.makedirs(os.path.dirname(j["out"]), exist_ok=True); sf.write(j["out"], vc(j["src"], j["ref"], j.get("semi", 0)), 44100, subtype="PCM_24")
        print("converted %d in %.0fs, peak GPU %.2f GB" % (len(jobs), time.time() - t0, vc.t.cuda.max_memory_reserved() / 2 ** 30))
