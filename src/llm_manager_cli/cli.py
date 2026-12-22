from __future__ import annotations
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

APP_DIR = Path(os.environ.get("LLM_MANAGER_HOME", Path.home() / ".llm-manager"))
CONFIG = APP_DIR / "config.json"
DEFAULTS = {"default_endpoint": "local", "endpoints": {"local": {"base_url": "http://127.0.0.1:8080/v1", "api_key_env": "LLAMA_API_KEY"}}, "models": []}

def load_config():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        save_config(DEFAULTS)
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        if not isinstance(data.get("endpoints"), dict) or not isinstance(data.get("models"), list):
            raise ValueError("Invalid config schema")
        return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Cannot read {CONFIG}: {exc}") from exc

def save_config(data):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(CONFIG)

def request_json(url, method="GET", payload=None, headers=None, timeout=20):
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=body, method=method, headers={"Accept":"application/json", **({"Content-Type":"application/json"} if body else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {exc.code} for {url}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Cannot reach {url}: {exc}") from exc

def endpoint(config, name=None):
    key = name or config.get("default_endpoint", "local")
    item = config["endpoints"].get(key)
    if not item:
        raise RuntimeError(f"Unknown endpoint '{key}'. Configure it in {CONFIG}.")
    base = item["base_url"].rstrip("/")
    env_name = item.get("api_key_env")
    token = os.environ.get(env_name, "") if env_name else ""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return key, base, headers

def cmd_health(args):
    cfg = load_config(); name, base, headers = endpoint(cfg, args.endpoint)
    root = base[:-3] if base.endswith("/v1") else base
    data = request_json(root + "/health", headers=headers)
    print(json.dumps({"endpoint":name,"health":data}, indent=2))

def cmd_models(args):
    cfg=load_config(); name, base, headers=endpoint(cfg,args.endpoint)
    data=request_json(base+"/models",headers=headers)
    items=data.get("data", data if isinstance(data,list) else [])
    if not items:
        print("No models returned by endpoint.")
    for item in items:
        print(f"{item.get('id','?')}\t{item.get('object','model')}")

def cmd_search(args):
    q=urllib.parse.urlencode({"search":args.query,"filter":"gguf","sort":"downloads","direction":"-1","limit":args.limit})
    data=request_json("https://huggingface.co/api/models?"+q)
    for m in data:
        print(f"{m.get('id','?')}\t downloads={m.get('downloads',0)}\t likes={m.get('likes',0)}")

def cmd_files(args):
    repo=urllib.parse.quote(args.repo, safe="/")
    data=request_json(f"https://huggingface.co/api/models/{repo}/tree/main?recursive=true&expand=true")
    rows=[]
    for f in data:
        name=f.get("path","")
        if name.lower().endswith(".gguf"):
            size=f.get("size",0)
            rows.append((name,size))
    for name,size in rows:
        print(f"{name}\t{size/1024**3:.2f} GiB")
    if not rows: print("No GGUF files found.")

def cmd_pull(args):
    cfg=load_config()
    repo=args.repo
    filename=args.file
    if filename.startswith("/") or ".." in Path(filename).parts:
        raise RuntimeError("Unsafe model filename.")
    repo_dir=APP_DIR/"models"/repo.replace("/","--")
    repo_dir.mkdir(parents=True,exist_ok=True)
    target=repo_dir/Path(filename).name
    url="https://huggingface.co/"+urllib.parse.quote(repo,safe="/")+"/resolve/main/"+urllib.parse.quote(filename,safe="/")+"?download=true"
    part=target.with_suffix(target.suffix+".part")
    offset=part.stat().st_size if part.exists() else 0
    headers={"Range":f"bytes={offset}-"} if offset else {}
    req=urllib.request.Request(url,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            append=offset>0 and response.status==206
            if offset and not append:
                offset=0
            with part.open("ab" if append else "wb") as out:
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk: break
                    out.write(chunk)
    except Exception as exc:
        print(f"Download incomplete; resumable data kept at {part}: {exc}",file=sys.stderr)
        raise
    part.replace(target)
    alias=args.alias or Path(filename).stem.lower().replace("_","-")
    cfg["models"]=[m for m in cfg["models"] if m.get("alias")!=alias]
    cfg["models"].append({"alias":alias,"repo":repo,"file":str(target),"endpoint":args.endpoint,"auto_load":False})
    save_config(cfg)
    print(f"Downloaded {target}\nRegistered alias: {alias} (auto_load=false)")

def cmd_chat(args):
    cfg=load_config(); name,base,headers=endpoint(cfg,args.endpoint)
    payload={"model":args.model,"messages":[{"role":"user","content":args.prompt}],"temperature":args.temperature}
    data=request_json(base+"/chat/completions",method="POST",payload=payload,headers=headers,timeout=args.timeout)
    try: print(data["choices"][0]["message"]["content"])
    except (KeyError,IndexError,TypeError): print(json.dumps(data,indent=2))

def cmd_config(args):
    cfg=load_config()
    print(json.dumps(cfg,indent=2))
    print(f"Config: {CONFIG}")

def build_parser():
    p=argparse.ArgumentParser(prog="llmctl",description="Cross-platform llama.cpp manager")
    sub=p.add_subparsers(dest="command",required=True)
    for command,fn in [("health",cmd_health),("models",cmd_models)]:
        s=sub.add_parser(command); s.add_argument("--endpoint"); s.set_defaults(func=fn)
    s=sub.add_parser("search",help="Search Hugging Face GGUF repositories"); s.add_argument("query"); s.add_argument("--limit",type=int,default=10); s.set_defaults(func=cmd_search)
    s=sub.add_parser("files",help="List GGUF files in a Hugging Face repository"); s.add_argument("repo"); s.set_defaults(func=cmd_files)
    s=sub.add_parser("pull",help="Download and register one GGUF file (does not load it)"); s.add_argument("repo"); s.add_argument("file"); s.add_argument("--alias"); s.add_argument("--endpoint"); s.set_defaults(func=cmd_pull)
    s=sub.add_parser("chat",help="Send one prompt to an OpenAI-compatible llama.cpp endpoint"); s.add_argument("--endpoint"); s.add_argument("--model",required=True); s.add_argument("--temperature",type=float,default=0.7); s.add_argument("--timeout",type=int,default=180); s.add_argument("prompt"); s.set_defaults(func=cmd_chat)
    s=sub.add_parser("config"); s.set_defaults(func=cmd_config)
    return p

def main():
    try:
        args=build_parser().parse_args()
        if getattr(args,"limit",1)<1: raise RuntimeError("--limit must be >= 1")
        args.func(args)
        return 0
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"llmctl: {exc}",file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
