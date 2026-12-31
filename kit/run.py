"""One runner for every Hidden Dot film. Branch make/<name> runs films/<name>/film.json with the locked engine, unchanged.
film.json: job_id, stage (voice | clips | render), mode (live | dry_run), max_usd (the cap the owner approved), and when needed
retakes [{"scene_id":3,"attempt":2,"prompt_en":"..."}], fix_dot [scene ids whose dot came out pale], release "approved" (render only: the owner approved the voice and clips).
dry_run with "stage": "all" runs the three stages for free with made-up voice and clips."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [os.path.join(ROOT, "dot_engine"), HERE]
import engine as E

def approved(store):
    R = store.load("clips.json")["scenes"]; return {"status": "RENDER_HANDOFF_APPROVED", "audio_sha256": store.load("voice.json")["audio_sha256"], "asset_sha256": [R[k]["sha256"] for k in sorted(R, key=int)]}
def fix_dots(store, ids):
    """Works on local copies only; the bought clips in the release stay as they are."""
    import recolor; R = store.load("clips.json")
    for i in ids:
        s = R["scenes"][str(i)]; src = store.get(s["file"]); assert E.sha(src) == s["sha256"], f"clip {i} is not the approved one"
        s["file"] = f"fixed-{s['file']}"; recolor.go(src, store.path(s["file"])); s["sha256"] = E.sha(store.path(s["file"]))
    json.dump(R, open(store.path("clips.json"), "w"), ensure_ascii=False, indent=1)
def main(name, repo):
    assert re.fullmatch(r"[a-z0-9-]+", name), "bad film name"; d = os.path.join(ROOT, "films", name); f = json.load(open(os.path.join(d, "film.json"))); p = json.load(open(os.path.join(d, "package.json"))); mode = f.get("mode", "live")
    if mode == "live":                                            # the science gate stands before the voice, the clips and the render
        import facts; bad = facts.problems(name)
        if bad: print(json.dumps({"status": "failed", "error_code": "SCIENCE", "problems": bad}, ensure_ascii=False)); sys.exit(1)
    store = E.Store(f["job_id"], "work", repo); stages = ["voice", "clips", "render"] if f["stage"] == "all" else [f["stage"]]; assert mode == "dry_run" or len(stages) == 1, "a live film stops after every stage for the owner"
    for st in stages:
        job = {"contract": E.CONTRACT, "job_id": f["job_id"], "stage": st, "mode": mode, "package": p, "authorization": {"approved": True, "scope": st, "max_usd": f.get("max_usd", 0)}, "retakes": f.get("retakes") or []}
        if st == "render":
            assert mode == "dry_run" or f.get("release") == "approved", "render needs release: approved"
            if f.get("fix_dot"): fix_dots(store, f["fix_dot"])
            job["release"] = approved(store)
        out = E.run(job, store); r = out.get("result") or {}
        print(json.dumps({"stage": st, **{k: v for k, v in out.items() if k != "result"}, **{k: r.get(k) for k in ("duration_seconds", "script_match", "quote", "visual_cost_usd", "video_sha256", "cost_usd") if r.get(k) is not None}}, ensure_ascii=False))
        if out["status"] != "success": sys.exit(1)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
