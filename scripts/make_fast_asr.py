"""One-time setup: convert the Khmer recogniser to CTranslate2 (models/khmer_asr_ct2, about 0.5 GB). Run in .venv."""
import os, glob; os.environ["CUDA_VISIBLE_DEVICES"] = ""
from ctranslate2.converters.transformers import TransformersConverter as T
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(self, cls, name, **k):  # this transformers version calls the argument torch_dtype
    if "dtype" in k: k["torch_dtype"] = k.pop("dtype")
    return cls.from_pretrained(name, **k)
T.load_model = load
src = glob.glob(os.path.join(os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), "hub/models--seanghay--whisper-small-khmer-v2/snapshots/*"))[0]
print(T(src).convert(ROOT + "/models/khmer_asr_ct2", quantization="float16", force=True))
