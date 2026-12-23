#!/usr/bin/env python3
"""Runs driver tests on the real Bedrock server (test copy only, never the shipped pack).

bench.py [-t test1,test2] [--speed 1] [--world flat|normal] [--seed N] [--time SECONDS]
         [--port N] [--bp DIR] [--rp DIR] [--arg k=v] [--keep] [--quiet] [--world-from DIR] [--dump DIR]
"""
import argparse, base64, json, os, re, shutil, signal, subprocess, sys, threading, time, uuid, zlib
import nbt
from nbt import T

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HERE))
BENCH = os.environ.get("RDP_BENCH", "/tmp/claude-0/s/717415679178/scratchpad/bds")
FLAT = [("bedrock", 1), ("stone", 60), ("dirt", 3), ("grass_block", 1)]  # surface block is y=0, feet at y=1


def make_level(path, world, seed, experiments=True, layers=None):
    ver, root = nbt.load_level(f"{BENCH}/base/worlds/Bedrock level/level.dat")
    r = root.v
    r["Generator"] = T("int", 2 if world == "flat" else 1)
    r["FlatWorldLayers"] = T("string", json.dumps({
        "biome_id": 1, "encoding_version": 6, "structure_options": None, "world_version": "version.post_1_18",
        "block_layers": [{"block_name": f"minecraft:{n}", "count": c} for n, c in (layers or FLAT)]}))
    r["RandomSeed"] = T("long", seed)
    r["cheatsEnabled"] = T("byte", 1)
    r["commandsEnabled"] = T("byte", 1)
    r["domobspawning"] = T("byte", 0)
    r["doweathercycle"] = T("byte", 0)
    r["dodaylightcycle"] = T("byte", 0)
    r["Time"] = T("long", 1000)
    r["SpawnX"], r["SpawnY"], r["SpawnZ"] = T("int", 0), T("int", 80 if world != "flat" else 1), T("int", 0)
    if experiments:
        r["experiments"] = T("compound", {"gametest": T("byte", 1), "experiments_ever_used": T("byte", 1), "saved_with_toggled_experiments": T("byte", 1)})
    nbt.save_level(path, ver, root)


def manifest_id(d):
    return json.load(open(f"{d}/manifest.json"))["header"]


def bridge(scripts):
    """The bridge with every module of the pack as M.<file name>."""
    lines, names = [], []
    for d, _, files in sorted(os.walk(scripts)):
        for f in sorted(files):
            rel = os.path.relpath(f"{d}/{f}", scripts)
            if not f.endswith(".js") or rel in ("main.js", "_bridge.js"):
                continue
            n = f[:-3] if f[:-3] not in names else rel[:-3].replace("/", "_")
            names.append(n)
            lines.append(f'import * as {n} from "./{rel}";')
    return "\n".join(lines) + "\n" + open(f"{HERE}/bridge.js").read().replace("const M = {};", "const M = { " + ", ".join(names) + " };")


def setup(a):
    d = a.dir
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    base = f"{BENCH}/base"
    for n in ("bedrock_server", "behavior_packs", "resource_packs", "definitions", "config", "packetlimitconfig.json", "profanity_filter.wlist"):
        os.symlink(f"{base}/{n}", f"{d}/{n}")
    for n, v in (("allowlist.json", "[]"), ("permissions.json", "[]")):
        open(f"{d}/{n}", "w").write(v)
    props = open(f"{base}/server.properties").read()
    for k, v in {
        "server-port": a.port, "server-portv6": a.port + 1, "level-name": "w", "gamemode": "survival", "difficulty": a.difficulty, "allow-cheats": "true",
        "online-mode": "false", "enable-lan-visibility": "false", "view-distance": a.view, "tick-distance": a.sim, "content-log-file-enabled": "false",
        "max-threads": 2, "level-seed": a.seed,
    }.items():
        props = re.sub(rf"(?m)^{re.escape(k)}=.*$", f"{k}={v}", props)
    props += "\nscript-watchdog-hang-threshold=20000\nscript-watchdog-memory-limit=0\nscript-watchdog-enable-shutdown=false\n"
    open(f"{d}/server.properties", "w").write(props)
    w = f"{d}/worlds/w"
    if a.world_from:
        shutil.copytree(a.world_from, w)
    else:
        os.makedirs(w)
        make_level(f"{w}/level.dat", a.world, a.seed, experiments=not a.no_driver)
        open(f"{w}/levelname.txt", "w").write("w")
    os.makedirs(f"{d}/development_behavior_packs")
    os.makedirs(f"{d}/development_resource_packs")
    bps, rps = [], []
    if a.bp and os.path.exists(f"{a.bp}/manifest.json"):
        t = f"{d}/development_behavior_packs/rdp"
        shutil.copytree(a.bp, t)
        if not a.no_driver:  # test copy: one extra file that answers questions of the driver
            m = json.load(open(f"{t}/manifest.json"))
            m["capabilities"] = ["script_eval"]
            # Scripted players only exist for packs that know this module. Test copy only.
            m["dependencies"].append({"module_name": "@minecraft/server-gametest", "version": "1.0.0-beta"})
            if a.beta:
                for x in m["dependencies"]:
                    if x.get("module_name") == "@minecraft/server":
                        x["version"] = "2.2.0-beta"
            json.dump(m, open(f"{t}/manifest.json", "w"))
            open(f"{t}/scripts/_bridge.js", "w").write(bridge(f"{t}/scripts"))
            s = open(f"{t}/scripts/main.js").read()
            open(f"{t}/scripts/main.js", "w").write('import "./_bridge.js";\n' + s)
        bps.append(manifest_id(a.bp))
    if a.rp and os.path.exists(f"{a.rp}/manifest.json"):
        shutil.copytree(a.rp, f"{d}/development_resource_packs/rdp", ignore=shutil.ignore_patterns("*.ogg"))
        rps.append(manifest_id(a.rp))
    if not a.no_driver:
        t = f"{d}/development_behavior_packs/driver"
        shutil.copytree(f"{HERE}/driver", t)
        plan = {"tests": [x for x in a.tests.split(",") if x], "args": dict(x.split("=", 1) for x in a.arg), "speed": a.speed, "world": a.world}
        open(f"{t}/scripts/plan.js", "w").write("export const PLAN = " + json.dumps(plan) + ";\n")
        bps.append(manifest_id(f"{HERE}/driver"))
    for n, l in (("world_behavior_packs.json", bps), ("world_resource_packs.json", rps)):
        json.dump([{"pack_id": h["uuid"], "version": h["version"]} for h in l], open(f"{w}/{n}", "w"))


def run(a):
    env = dict(os.environ, LD_LIBRARY_PATH=".", LD_PRELOAD=f"{BENCH}/shim/shim.so", RDP_SPEED=str(a.speed))
    p = subprocess.Popen(["./bedrock_server"], cwd=a.dir, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    t0, res, dumps, log, done = time.time(), [], {}, open(f"{a.dir}/log.txt", "w"), False

    def killer():
        time.sleep(a.time)
        if p.poll() is None:
            print(f"!! time limit {a.time}s reached, stopping server", flush=True)
            os.killpg(p.pid, signal.SIGKILL)

    threading.Thread(target=killer, daemon=True).start()
    for raw in p.stdout:
        line = raw.decode("utf8", "replace").rstrip("\n")
        log.write(line + "\n")
        i = line.find("##")
        if i >= 0 and line[i : i + 4] in ("##T ", "##D "):
            body = line[i + 4 :]
            if line[i : i + 4] == "##D ":  # region dump piece: name part total data
                name, part, total, data = body.split(" ", 3)
                dumps.setdefault(name, {})[int(part)] = data
                if len(dumps[name]) == int(total):
                    os.makedirs(a.dump, exist_ok=True)
                    open(f"{a.dump}/{name}.json", "w").write("".join(dumps[name][k] for k in sorted(dumps[name])))
                    print(f"   dump {name} saved", flush=True)
                continue
            try:
                m = json.loads(body)
            except Exception:
                print("   ?", body[:300], flush=True)
                continue
            if m["k"] == "log":
                print(f"   {time.time()-t0:6.1f}s {m['m']}", flush=True)
            elif m["k"] == "check":
                res.append(m)
                if not (a.quiet and m["ok"]):
                    print(f"   {'PASS' if m['ok'] else 'FAIL'} [{m['t']}] {m['m']}", flush=True)
            elif m["k"] == "done":
                done = True
                p.stdin.write(b"stop\n")
                p.stdin.flush()
        elif not re.search(r" INFO\]", line) or "[Scripting]" in line:
            if "NO LOG FILE" not in line and "AuthHelper" not in line and line.strip():
                print("   |", line[:600], flush=True)
    p.wait()
    bad = [m for m in res if not m["ok"]]
    print(f"== {len(res)-len(bad)} passed, {len(bad)} failed, {'finished' if done else 'NOT FINISHED'}, {time.time()-t0:.1f}s", flush=True)
    return 0 if done and not bad else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-t", "--tests", default="")
    ap.add_argument("--speed", type=float, default=1)
    ap.add_argument("--world", default="flat")
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--time", type=float, default=100)
    ap.add_argument("--port", type=int, default=19500)
    ap.add_argument("--view", type=int, default=10)
    ap.add_argument("--sim", type=int, default=6)
    ap.add_argument("--difficulty", default="normal")
    ap.add_argument("--bp", default=f"{PROJ}/BP")
    ap.add_argument("--rp", default=f"{PROJ}/RP")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--dir")
    ap.add_argument("--dump", default=f"{BENCH}/dumps")
    ap.add_argument("--world-from")
    ap.add_argument("--no-driver", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--beta", action="store_true", help="run the test copy on the beta script module")
    a = ap.parse_args()
    a.dir = a.dir or f"{BENCH}/run{a.port}"
    setup(a)
    sys.exit(run(a))
