"""Video 6 (the water heater). Unchanged engine, own job id. Stage and approved cap come from heater/stage.json."""
import json, os, sys
sys.path.insert(0, "dot_engine")
import engine as E

def main():
    s = json.load(open("heater/stage.json")); store = E.Store(s["job_id"], "work", os.environ["GITHUB_REPOSITORY"])
    job = {"contract": E.CONTRACT, "job_id": s["job_id"], "stage": s["stage"], "mode": "live", "package": json.load(open("heater/package.json")),
           "authorization": {"approved": True, "scope": s["stage"], "max_usd": s["max_usd"]}, "retakes": s.get("retakes") or [], "release": s.get("release")}
    out = E.run(job, store)
    print(json.dumps({k: v for k, v in out.items() if k == "status" or k.startswith("error")}, ensure_ascii=False))
    if out["status"] != "success": sys.exit(1)

if __name__ == "__main__":
    main()
