import json,re
V="videos/yt_WL9gMe6XPQ/";P={
"Q":["XuQing",dict(type="young man",role="male_main",lead=True,who="Xu Qing, the hero: quiet, tough survivor, most lines are his thoughts")],
"L":["MrLei",dict(type="mature man",role="male_king",lead=True,who="Mr. Lei, team leader with beard and golden cape: calm, kind, strong")],
"C":["Canniu",dict(type="mature man",role="male_fat",who="Canniu, huge man with the axe: loud, cruel, mocking")],
"G":["BladeGirl",dict(type="young woman",role="female_main",lead=True,who="girl with the curved blades, the only woman: lively, sharp")],
"A":["ArtVoice",dict(type="old man",role="male_master",who="old teaching voice of the Sea Mountain Art in his mind: slow, deep")],
"M":["MaskMan",dict(type="mature man",role="male_extra",semitones=0,gain=0,who="man with the demon mask: cold, loyal to Mr. Lei")],
"N":["HornMan",dict(type="mature man",role="male_bg",semitones=0,gain=-2,who="man with the dragon helmet: careful")],
"T":["Thug",dict(type="young man",role="male_sidevillain",who="thug of the slum")],
"K":["LittleXuQing",dict(type="small boy",role="kid",semitones=0,who="Xu Qing at six")],
"S":["SmallGirl",dict(type="small girl",role="kid2",semitones=0,gain=-1,who="little girl in pink")]}
L=[q.split("|") for q in open(V+"lines.txt",encoding="utf-8").read().splitlines()];t=0;O=[];ev=[tuple(map(float,q.split()[0].split("-"))) for q in open(V+"work/events.txt")]
for q in L+[[0,1621.9,1621.9]]:   # wherever nobody has a Khmer line the film keeps its own sound: songs, screams, laughs, breath, crowds
    a,b=float(q[1]),float(q[2]);x,y=t+(.15 if t else 0),a-.12
    if y-x>.35 and (y-x>8 or any(p<y and e>x for p,e in ev)): O.append([round(x,2),round(y,2)])
    t=b
json.dump(dict(series="beyond_times_gaze",style="chinese anime",end=1621.9,more=0,names=["ស៊ូឈីង","ឡី","ឆានញូ","ថៃគូ","ឈី","ស៊ាវ","ឃ្វី"],original=O,people=P),open(V+"cast.json","w",encoding="utf-8"),ensure_ascii=False,indent=1);print(len(O),"original parts, seconds:",round(sum(b-a for a,b in O)))
