"""Women act directly in their own voice: the user's sample plus a short direction, in everyday Khmer.
No voice converter and no pitch shifting (both made them sound robotic, December 2026). The best clip of each mood guides the character's lines."""
import math
SAY = {"calm": "អឺ, ចឹងក៏បាន។ ចាំបន្តិចទៀត យើងទៅញ៉ាំបាយជាមួយគ្នាណា។", "sad": "ខ្ញុំ, ខ្ញុំសុំទោសណា។ ខ្ញុំមិនដឹងថាត្រូវនិយាយម៉េចទេ។",
       "worried": "អត់ទេ, កុំយល់ច្រឡំអី។ ខ្ញុំមិនមែនចង់និយាយចឹងទេ។", "curious": "ហេ, ម៉េចហ្នឹង? ប្រាប់ខ្ញុំមើល រឿងអីគេហ្នឹង?", "happy": "យី! ពិតមែនឬ? សប្បាយណាស់! តោះ ទៅជាមួយគ្នា!",
       "angry": "ឈប់និយាយទៀតទៅ! ខ្ញុំធុញណាស់ហើយ ដឹងទេ?", "amazed": "ហា! ម៉េចអ៊ីចឹង? មិនគួរឲ្យជឿសោះ! ពិតមែនឬ?", "warm": "អរគុណណា។ មានឯងនៅជាមួយ ខ្ញុំសប្បាយចិត្តណាស់។",
       "scared": "ជួយផង! មានអ្វីមួយនៅខាងក្រោយខ្ញុំ! លឿនឡើង ខ្ញុំខ្លាចណាស់!", "shout": "លឿនឡើង! កាន់ឲ្យជាប់! កុំលែងដៃ! ឡើងមក!"}
ACT = {"calm": "calm, relaxed, quiet everyday talk", "sad": "sad, soft, hesitant", "worried": "nervous, awkward", "curious": "curious, asking a friend", "happy": "happy, smiling", "angry": "annoyed, sharp",
       "amazed": "shocked, surprised", "warm": "soft, warm, thankful", "scared": "terrified, breathless", "shout": "shouting urgently"}
HOW = {"low": ", quiet", "medium": "", "high": ", loud, very strong emotion"}
AIM = {"calm": .50, "sad": .43, "warm": .50, "worried": .58, "curious": .60, "happy": .68, "angry": .70, "amazed": .72, "scared": .78, "shout": .85}
aim = lambda e, s: AIM[e] + {"low": -.06, "medium": 0, "high": .14}[s]

WHO = {"teen girl": "A teenage girl with a bright, clear voice", "young woman": "A young woman with a bright, clear voice", "mature woman": "A grown woman with a warm voice", "old woman": "An old woman with a warm, gentle voice"}
BRIGHT = {"teen girl": 2, "young woman": 1.5}  # when choosing between takes, prefer the ones she naturally spoke this much higher; nothing is ever shifted
who = lambda c: (c.get("age") or c["kind"]).replace(" lead", "")


def jobs(kind, ref, e, s, out, n=8, guide=None):
    if guide: return [dict(out=f"{out}_{q}.wav", text=SAY[e], mood=guide["p"], mood_text=guide["km"], ref=ref, secs=8, seed=q) for q in range(n)]  # Khmer only: no English direction, which brought a foreign accent
    return [dict(out=f"{out}_{q}.wav", text=SAY[e], style=f"{kind}, {ACT[e]}{HOW[s]}", ref=ref, secs=8, seed=q) for q in range(n)]


def cost(i, e, s, want=0):  # clear words, the right amount of feeling, still her
    return i["cer"] + 2 * abs(i["ar"] - aim(e, s)) + 1.5 * max(0, .68 - i["sim"]) + .03 * max(0, 12 - i["hnr"]) + (.05 * max(0, 12 * math.log2(want / i["f0"])) if want and i["f0"] else 0) + (1 if i["speech"] < .8 or i["f0"] == 0 else 0)
