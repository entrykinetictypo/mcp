"""Register the local stdio server in Codex without overwriting other settings."""
import argparse, os, shutil, sys, tempfile
from pathlib import Path
import tomlkit
def register(root, python, home, replace=False):
    root=Path(root).resolve(); python=Path(python).absolute(); home=Path(home).expanduser().resolve()
    server=root/"mcp_server.py"
    if not python.is_file() or not server.is_file():raise ValueError("Python or server missing")
    home.mkdir(parents=True,exist_ok=True); config=home/"config.toml"
    original=config.read_bytes() if config.exists() else None
    doc=tomlkit.parse(original.decode("utf-8-sig")) if original is not None else tomlkit.document()
    if "mcp_servers" not in doc:doc.add("mcp_servers",tomlkit.table())
    servers=doc["mcp_servers"]
    entry={"command":str(python),"args":[str(server)],"tool_timeout_sec":900,"env":{"ENTRY_WORKSPACE":str(root)}}
    if "entry_typography" in servers:
        existing=servers["entry_typography"].unwrap()
        if existing==entry:return "Already registered: "+str(config)
        if not replace:raise ValueError("entry_typography exists; review it and use -Replace only if intended")
    servers["entry_typography"]=entry
    result=tomlkit.dumps(doc);tomlkit.parse(result)
    if original is not None:
        backup=home/"config.toml.entry-typography.bak";i=1
        while backup.exists():backup=home/f"config.toml.entry-typography.{i}.bak";i+=1
        with backup.open("xb") as f:f.write(original)
    fd,name=tempfile.mkstemp(prefix=".entry-typography-",dir=home)
    try:
        with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as f:f.write(result)
        if (config.read_bytes() if config.exists() else None)!=original:raise RuntimeError("Config changed concurrently; retry after reviewing")
        os.replace(name,config)
    finally:
        if os.path.exists(name):os.unlink(name)
    return "Registered entry_typography: "+str(config)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--replace",action="store_true");p.add_argument("--home",default=os.environ.get("CODEX_HOME",str(Path.home()/".codex")));a=p.parse_args()
    print(register(Path(__file__).parent,sys.executable,a.home,a.replace))
