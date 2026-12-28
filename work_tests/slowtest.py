import json,sys,copy; sys.path.insert(0,"scripts"); import mixer
V="videos/Tiktok_Video"; S=json.load(open(V+"/v3/script.json",encoding="utf-8")); P={i["id"]:i for i in json.load(open(V+"/v3/picked.json",encoding="utf-8"))}; mixer.RATE=9
for l in S["lines"]: l["a_db"]=0.
mixer.plan_time(S["lines"],S); r=mixer.mix(V,S,S["lines"],P,"work_tests/slow/full.mp4",json.load(open(V+"/voice_lock.json",encoding="utf-8"))); print("slowed parts",r["slowed"],"expected length",r["seconds"],"max",max(l["slow"] for l in r["lines"]))
