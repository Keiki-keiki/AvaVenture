"""
音声・表情の感情データを可視化
ステージクリア時間の前後5秒における感情変化量を集計
入力:
 感情ログ/voice_{名前}.csv（RunEmpath2.pyの出力）
 感情ログ/face_{名前}.csv（RunDeepface.pyの出力）
出力:（感情ログ/{名前}/ に保存）
 {名前}_top_emotion.png               一番強い感情のタイムライン（音声・表情）
 {名前}_voice_ratio_emotions.png      感情の割合（音声, 折れ線）
 {名前}_face_ratio_emotions.png       感情の割合（表情, 折れ線）
 {名前}_unified_ratio_emotions.png    感情の割合（音声＋表情, 折れ線）
 {名前}_unified_ratio_bars.png        感情の割合（音声＋表情, 積み上げ棒）
 {名前}_score_emotions.png            感情スコアの推移（音声・表情）
 {名前}_event_changes.csv             ステージクリア前後5秒の変化まとめ
実行: python emotions4.py
"""
import os, sys, glob, csv
from collections import defaultdict
from pathlib import Path
from typing import List, Dict, Union

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
try:
    import japanize_matplotlib
except Exception:
    pass

plt.rcParams["axes.unicode_minus"] = False
LOG_DIR = "感情ログ"

VOICE_EMOS = ["calm","anger","joy","sorrow","energy"]
FACE_EMOS  = ["angry","disgust","fear","happy","sad","surprise","neutral"]

VOICE_JA = {"calm":"落ち着き","anger":"怒り","joy":"喜び","sorrow":"悲しみ","energy":"活発"}
FACE_JA  = {"angry":"怒り","disgust":"嫌悪","fear":"恐れ","happy":"喜び","sad":"悲しみ","surprise":"驚き","neutral":"無表情"}

VALENCE_ORDER = ["喜び","活発","落ち着き","驚き","悲しみ","恐れ","嫌悪","怒り"]
VALENCE_INDEX = {name: i for i, name in enumerate(VALENCE_ORDER)}

COLORS = {
    "喜び":"#FFD700","活発":"#FF6F61","落ち着き":"#98FB98",
    "驚き":"#FFA500","悲しみ":"#87CEFA",
    "恐れ":"#4682B4","嫌悪":"#696969","怒り":"#800000"
}

VALENCE_W = {
    "joy": +2, "happy": +2,
    "anger": -2, "angry": -2,
    "sorrow": -1, "sad": -1,
    "calm": +1, "energy": +1,
    "neutral": 0, "surprise": 0, "disgust": -1, "fear": -1,
}

UNIFIED_MAP = {
    "喜び": ("joy", "happy"),
    "活発": ("energy", None),
    "落ち着き": ("calm", None),
    "悲しみ": ("sorrow", "sad"),
    "怒り": ("anger", "angry"),
    "恐れ": (None, "fear"),
    "嫌悪": (None, "disgust"),
    "驚き": (None, "surprise"),
}

STAGE_EVENTS: List[Dict[str, Union[str, float]]] = []

def parse_time_to_seconds(s):
    if isinstance(s, (int, float)): return float(s)
    s = str(s).strip()
    if s == "": return float("nan")
    return float(s)

def draw_event_lines(ax, events, x_as_seconds: bool, bin_width: float):
    if not events: return
    used=set()
    ymin,ymax=ax.get_ylim()
    y_text=ymax
    for e in events:
        if not e: continue
        t=e.get("time",None)
        if t is None: continue
        x=parse_time_to_seconds(t)
        label=e.get("label",None)
        color=e.get("color","red")
        plotted_label=label if (label and label not in used) else None
        if plotted_label: used.add(plotted_label)
        ax.axvline(x=x,color=color,linestyle="--",linewidth=2,label=plotted_label)
        if label:
            ax.text(x,y_text,label,va="top",ha="left",fontsize=10,color=color)

def add_clear_time_note(ax):
    ax.text(0.99,0.02,"赤線＝クリア時間",transform=ax.transAxes,ha="right",va="bottom",fontsize=10,color="red")

def resolve_person_dir(name:str)->str:
    Path(LOG_DIR).mkdir(parents=True,exist_ok=True)
    prefix=name.lower()
    candidates=[]
    for entry in os.listdir(LOG_DIR):
        p=os.path.join(LOG_DIR,entry)
        if os.path.isdir(p) and entry.lower().startswith(prefix):
            candidates.append(p)
    return max(candidates,key=lambda p: os.path.getmtime(p)) if candidates else os.path.join(LOG_DIR,name)

def detect_inputs(name:str):
    out_dir=resolve_person_dir(name)
    voice_csv=os.path.join(out_dir,f"voice_{name}.csv")
    face_csv=os.path.join(out_dir,f"face_{name}.csv")
    return face_csv if os.path.exists(face_csv) else None, voice_csv if os.path.exists(voice_csv) else None, out_dir

def read_ratio_scores(path):
    scores=defaultdict(dict)
    with open(path,newline="",encoding="utf-8")as f:
        for row in csv.DictReader(f):
            try:t=int(float(row["start_sec"]));emo=row["emotion_en"];val=float(row.get("value_ratio",0)or 0)
            except:continue
            scores[t][emo]=val
    return scores

def to_top_labels(scores_dict):
    return {t: max(d.items(), key=lambda kv: kv[1])[0] for t, d in scores_dict.items() if d}

def order_emos_by_valence(emos_en, ja_map):
    return sorted(emos_en, key=lambda e: VALENCE_INDEX.get(ja_map.get(e, ""), 999))

def runs_from_labels(times, labels, slot_fallback=5):
    runs=[]
    if not times: return runs,slot_fallback
    cur_lab=labels[0];cur_start=times[0]
    slot=(times[1]-times[0]) if len(times)>=2 else slot_fallback
    for i in range(1,len(times)):
        if labels[i]!=cur_lab:
            runs.append((cur_start,times[i],cur_lab))
            cur_lab=labels[i];cur_start=times[i]
    runs.append((cur_start,times[-1]+slot,cur_lab))
    return runs,slot

def plot_top_emotion(name,out_dir,times,top_voice,top_face):
    out_png=os.path.join(out_dir,f"{name}_top_emotion.png")
    voice_labels_en=[top_voice.get(t) for t in times]
    face_labels_en=[top_face.get(t) for t in times]
    v_runs,slot=runs_from_labels(times,voice_labels_en)
    f_runs,_=runs_from_labels(times,face_labels_en,slot_fallback=slot)
    fig,ax=plt.subplots(figsize=(14,5.6))
    y_voice,y_face,h=10,5,3
    for s,e,lab in v_runs:
        if lab is None: continue
        ja=VOICE_JA.get(lab,lab)
        ax.broken_barh([(s,max(e-s,0))],(y_voice,h),facecolors=COLORS.get(ja,"#ccc"),edgecolors="none")
    for s,e,lab in f_runs:
        if lab is None: continue
        ja=FACE_JA.get(lab,lab)
        ax.broken_barh([(s,max(e-s,0))],(y_face,h),facecolors=COLORS.get(ja,"#ccc"),edgecolors="none")
    ax.set_yticks([y_voice+h/2,y_face+h/2]);ax.set_yticklabels(["音声","表情"])
    ax.set_xlabel("時間（秒）")
    ax.set_xlim(min(times),max(times)+slot)
    ax.set_ylim(0,16)
    ax.set_title("一番強い感情")
    ax.grid(axis="x",linestyle=":",alpha=0.35)
    legend_items=[Patch(color=COLORS[name],label=name) for name in VALENCE_ORDER]
    ax.legend(handles=legend_items,ncol=6,fontsize=10,loc="upper center",bbox_to_anchor=(0.5,-0.28),frameon=False)
    try:
        draw_event_lines(ax,STAGE_EVENTS,True,slot)
        add_clear_time_note(ax)
    except: pass
    fig.savefig(out_png,dpi=170,bbox_inches="tight",pad_inches=0.8)
    plt.close(fig)
    print("保存:",out_png)

def build_ratio_lines(times,scores,emos_en,ja_map):
    ordered=order_emos_by_valence(emos_en,ja_map)
    labels,colors,series=[],[],[]
    for e in ordered:
        y=[float(scores.get(t,{}).get(e,0.0))*100.0 for t in times]
        if max(y)<=0: continue
        labels.append(ja_map[e]);colors.append(COLORS.get(ja_map[e],"#ccc"));series.append(y)
    return labels,colors,series

def plot_ratio_lines(name,out_dir,times,scores,emos_en,ja_map,title_ja,outfile_png):
    labels,colors,series=build_ratio_lines(times,scores,emos_en,ja_map)
    fig,ax=plt.subplots(figsize=(14,5.2))
    for y,c,lab in zip(series,colors,labels):
        ax.plot(times,y,linewidth=2.0,label=lab,color=c)
    ax.set_xlim(min(times),max(times))
    ax.set_ylim(0,100.0)
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("割合（%）")
    ax.set_title(title_ja)
    ax.grid(axis="both",linestyle=":",alpha=0.35)
    if labels:
        handles=[Patch(color=COLORS.get(n,"#ccc"),label=n) for n in labels]
        ax.legend(handles=handles,ncol=min(6,len(labels)),fontsize=10,loc="upper center",bbox_to_anchor=(0.5,-0.2),frameon=False)
    try:
        slot=(times[1]-times[0]) if len(times)>=2 else 5
        draw_event_lines(ax,STAGE_EVENTS,True,slot)
        add_clear_time_note(ax)
    except: pass
    fig.savefig(outfile_png,dpi=170,bbox_inches="tight",pad_inches=0.6)
    plt.close(fig)
    print("保存:",outfile_png)

def build_unified_scores(times, v_scores, f_scores):
    unified = {}
    for t in times:
        vd = v_scores.get(t, {})
        fd = f_scores.get(t, {})
        d = {}
        for ja, (vk, fk) in UNIFIED_MAP.items():
            v = vd.get(vk, np.nan) if vk else np.nan
            f = fd.get(fk, np.nan) if fk else np.nan
            if np.isfinite(v) and np.isfinite(f):
                d[ja] = (v + f) / 2.0
            elif np.isfinite(v):
                d[ja] = v
            elif np.isfinite(f):
                d[ja] = f
            else:
                d[ja] = np.nan

        total = sum(v for v in d.values() if np.isfinite(v))
        if total > 0:
            for k in d:
                if np.isfinite(d[k]):
                    d[k] /= total

        unified[t] = d

    return unified


def plot_unified_ratio_lines(name,out_dir,times,unified_scores,title_ja):
    fig,ax=plt.subplots(figsize=(14,5.2))
    slot=(times[1]-times[0])if len(times)>=2 else 1
    plotted=[]
    for emo in VALENCE_ORDER:
        y=[(unified_scores.get(t,{}).get(emo,np.nan) or 0.0)*100.0 for t in times]
        if max(y)<=0: continue
        ax.plot(times,y,linewidth=2.0,label=emo,color=COLORS.get(emo,"#ccc"))
        plotted.append(emo)
    ax.set_xlim(min(times),max(times))
    ax.set_ylim(0,100.0)
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("割合（%）")
    ax.set_title(title_ja)
    ax.grid(axis="both",linestyle=":",alpha=0.35)
    if plotted:
        handles=[Patch(color=COLORS[e],label=e) for e in plotted]
        ax.legend(handles=handles,ncol=min(6,len(plotted)),fontsize=10,loc="upper center",bbox_to_anchor=(0.5,-0.2),frameon=False)
    try:
        draw_event_lines(ax,STAGE_EVENTS,True,slot)
        add_clear_time_note(ax)
    except: pass
    out_png=os.path.join(out_dir,f"{name}_unified_ratio_emotions.png")
    fig.savefig(out_png,dpi=170,bbox_inches="tight",pad_inches=0.6)
    plt.close(fig)
    print("保存:",out_png)

def plot_unified_stacked_bars(name,out_dir,times,unified_scores):
    fig,ax=plt.subplots(figsize=(14,5.2))
    bottom=np.zeros(len(times),dtype=float)
    slot=(times[1]-times[0])if len(times)>=2 else 1.0
    bar_w=max(0.8,0.9*slot)
    plotted=[]
    for emo in VALENCE_ORDER:
        y=np.array([(unified_scores.get(t,{}).get(emo,np.nan)or 0.0)*100.0 for t in times],dtype=float)
        if np.nanmax(y)<=0: continue
        y=np.nan_to_num(y,nan=0.0)
        ax.bar(times,y,bottom=bottom,label=emo,width=bar_w,align="edge",color=COLORS.get(emo,"#ccc"))
        bottom+=y;plotted.append(emo)
    ax.set_xlim(min(times),max(times)+bar_w)
    ax.set_ylim(0,100)
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("割合（%）")
    ax.set_title("感情の割合（音声＋表情）")
    ax.grid(axis="both",linestyle=":",alpha=0.35)
    if plotted:
        handles=[Patch(color=COLORS[e],label=e) for e in plotted]
        ax.legend(handles=handles,ncol=min(6,len(plotted)),fontsize=10,loc="upper center",bbox_to_anchor=(0.5,-0.2),frameon=False)
    out_png=os.path.join(out_dir,f"{name}_unified_ratio_bars.png")
    fig.savefig(out_png,dpi=170,bbox_inches="tight",pad_inches=0.6)
    plt.close(fig)
    print("保存:",out_png)

def valence_series(times,score_table):
    vals=[]
    for t in times:
        d=score_table.get(t)
        if not d: vals.append(np.nan);continue
        s=0.0
        for emo,r in d.items():
            s+=r*VALENCE_W.get(emo,0)
        vals.append(s)
    return np.array(vals,dtype=float)

def moving_avg_ignore_nan(x,k):
    if k<=1: return x.copy()
    half=k//2
    out=np.empty_like(x,dtype=float)
    for i in range(len(x)):
        s=max(0,i-half);e=min(len(x),i+half+1)
        w=x[s:e];w=w[~np.isnan(w)]
        out[i]=np.nan if w.size==0 else w.mean()
    return out

def plot_emotion_score(name,out_dir,times,v_voice,v_face,window_sec,slot):
    out_png=os.path.join(out_dir,f"{name}_score_emotions.png")
    k=max(1,int(round(window_sec/max(1,slot))))
    if k%2==0:k+=1
    v_voice_s=moving_avg_ignore_nan(v_voice,k)
    v_face_s=moving_avg_ignore_nan(v_face,k)
    fig,ax=plt.subplots(figsize=(14,4.8))
    ax.plot(times,v_voice_s,label="音声",linewidth=2.2)
    ax.plot(times,v_face_s,label="表情",linewidth=2.2)
    ax.axhline(0,color="#666",linewidth=1.0,linestyle="--")
    ax.set_xlim(min(times),max(times))
    ax.set_ylim(-2.1,2.1)
    ax.set_xlabel("時間（秒）")
    ax.set_ylabel("感情スコア")
    ax.set_title("感情スコアの推移")
    ax.grid(axis="both",linestyle=":",alpha=0.35)
    ax.legend(loc="upper left")
    try:
        draw_event_lines(ax,STAGE_EVENTS,True,slot)
        add_clear_time_note(ax)
    except: pass
    fig.savefig(out_png,dpi=170,bbox_inches="tight")
    plt.close(fig)
    print("保存:",out_png)

def _avg_in_window(times,series_dict,emo,left,right):
    xs=[]
    for t in times:
        if left<=t<right:
            xs.append(float(series_dict.get(t,{}).get(emo,np.nan)))
    arr=np.array(xs,dtype=float)
    arr=arr[~np.isnan(arr)]
    return float(arr.mean()) if arr.size else np.nan

def analyze_event_changes(name,out_dir,times,voice_scores,face_scores,events,window_sec=5.0,threshold=0.03):
    rows=[]
    unified_scores=build_unified_scores(times,voice_scores,face_scores)
    for ev in events:
        t=parse_time_to_seconds(ev.get("time",np.nan))
        if t!=t: continue
        left,right=t-window_sec,t+window_sec
        ev_label=str(ev.get("label","イベント"))
        print(f"{ev_label}（{int(round(t))}秒）")
        printed_any=False
        for emo in VALENCE_ORDER:
            pre=_avg_in_window(times,unified_scores,emo,left,t)
            post=_avg_in_window(times,unified_scores,emo,t,right)
            if np.isnan(pre) or np.isnan(post):
                print(f"  {emo}: データ不足")
                rows.append([ev_label,t,emo,np.nan,np.nan,np.nan,np.nan,np.nan,np.nan,"データ不足"])
                printed_any=True
                continue
            pre_pct,post_pct=pre*100.0,post*100.0
            diff_pct=post_pct-pre_pct
            if abs(diff_pct)<threshold*100.0: continue
            change_type="増加" if diff_pct>0 else "減少"
            print(f"  {emo}: {diff_pct:+.1f}% ({pre_pct:.1f}% -> {post_pct:.1f}%)")
            rows.append([ev_label,t,emo,pre,post,post-pre,pre_pct,post_pct,diff_pct,change_type])
            printed_any=True
        if not printed_any:
            print("  変化が検出されませんでした（有意差・データ不足なし）")
        print()
    out_csv=os.path.join(out_dir,f"{name}_event_changes.csv")
    with open(out_csv,"w",newline="",encoding="utf-8")as f:
        w=csv.writer(f)
        w.writerow([
            "event_label","event_time_sec",
            "emotion",
            "mean_pre","mean_post","mean_diff",
            "percent_pre","percent_post","percent_diff","change_type"
        ])
        w.writerows(rows)
    print("保存:",out_csv)

def main():
    Path(LOG_DIR).mkdir(parents=True,exist_ok=True)
    name=input("名前を入力してください（例: Mimura）: ").strip() or "User"
    face_csv,voice_csv,out_dir=detect_inputs(name)
    if not face_csv or not voice_csv:
        print("入力CSVが見つかりません:",face_csv,voice_csv)
        sys.exit(1)
    voice_scores=read_ratio_scores(voice_csv)
    face_scores=read_ratio_scores(face_csv)
    top_voice=to_top_labels(voice_scores)
    top_face=to_top_labels(face_scores)
    times=sorted(set(face_scores.keys())|set(voice_scores.keys()))
    if not times:
        print("start_sec が見つかりません。")
        sys.exit(1)
    slot=(times[1]-times[0]) if len(times)>=2 else 5
    stage_inputs=[]
    for i in range(1,6):
        stage_inputs.append(input(f"ステージ{i}のクリア時間（秒）空Enterでスキップ: ").strip())
    global STAGE_EVENTS
    STAGE_EVENTS=[]
    labels={1:"ステージ1",2:"ステージ2",3:"ステージ3",4:"ステージ4",5:"ステージ5"}
    for i,s in enumerate(stage_inputs,start=1):
        if s:
            STAGE_EVENTS.append({"time":s,"label":labels[i],"color":"red"})
    plot_top_emotion(name,out_dir,times,top_voice,top_face)
    out_v=os.path.join(out_dir,f"{name}_voice_ratio_emotions.png")
    plot_ratio_lines(name,out_dir,times,voice_scores,VOICE_EMOS,VOICE_JA,"感情の割合（音声）",out_v)
    out_f=os.path.join(out_dir,f"{name}_face_ratio_emotions.png")
    plot_ratio_lines(name,out_dir,times,face_scores,FACE_EMOS,FACE_JA,"感情の割合（表情）",out_f)
    unified_scores=build_unified_scores(times,voice_scores,face_scores)
    plot_unified_ratio_lines(name,out_dir,times,unified_scores,"感情の割合（音声＋表情）")
    plot_unified_stacked_bars(name,out_dir,times,unified_scores)
    v_voice=valence_series(times,voice_scores)
    v_face=valence_series(times,face_scores)
    plot_emotion_score(name,out_dir,times,v_voice,v_face,window_sec=15,slot=slot)
    analyze_event_changes(name,out_dir,times,voice_scores,face_scores,STAGE_EVENTS,window_sec=5.0,threshold=0.03)

if __name__=="__main__":
    main()