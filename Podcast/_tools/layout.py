"""Read the documented layout as data only. No shell expansion or Markdown execution."""
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
KEYS = set("sources scripts audio review publish archive references templates".split())

def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate layout key: {key}")
        result[key] = value
    return result

def read_layout(root):
    readme = (root / "README.md").read_text(encoding="utf-8-sig")
    blocks = re.findall(r"^~~~icm-layout[ \t]*\n(.*?)^~~~[ \t]*$", readme, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("Expected one icm-layout block in README.md")
    spec = json.loads(blocks[0], object_pairs_hook=unique)
    if not isinstance(spec, dict) or set(spec) != KEYS:
        raise ValueError("README layout must define all nine stages")
    local = root / "Podcast/_config/layout.local.json"
    if local.exists():
        overrides = json.loads(local.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        if not isinstance(overrides, dict) or set(overrides) - KEYS:
            raise ValueError("Use only documented layout keys in layout.local.json")
        spec.update(overrides)
    return spec

def resolve_layout(root, spec):
    result = {}
    protected = [root / name for name in ("voiceLab", "Podcast/_config", "Podcast/_runtime", "Podcast/_tools", ".git", ".codex", ".agents")]
    def overlaps(a,b):
        return a == b or a in b.parents or b in a.parents
    for key, raw in spec.items():
        if not isinstance(raw, str) or not raw or any(c in raw for c in ':*?"<>|'):
            raise ValueError(f"Invalid folder for {key}")
        parts = raw.replace("\\","/").split("/")
        if any(not x or x.startswith(".") or x != x.strip() or x.endswith(".") or PureWindowsPath(x).is_reserved() or any(ord(c)<32 for c in x) for x in parts):
            raise ValueError(f"Use a plain project-relative path for {key}: {raw}")
        path = root
        for part in parts:
            path /= part
            if path.is_symlink() or path.is_junction() or (path.exists() and not path.is_dir()):
                raise ValueError(f"Expected an ordinary directory: {path}")
        if key != "sources" and overlaps(path, root/"sources"):
            raise ValueError("The sources tree is reserved for input")
        if any(overlaps(path, other) for other in [*protected, *result.values()]):
            raise ValueError(f"Overlapping or reserved folder for {key}: {raw}")
        result[key] = path
    return result

def ensure(mapping):
    for path in mapping.values():
        path.mkdir(parents=True, exist_ok=True)

try:
    for folder in ('Podcast','Podcast/_config','Podcast/_runtime'):
        d=ROOT/folder
        if d.is_symlink() or d.is_junction():
            raise ValueError(f'Unexpected directory link: {d}')
        d.mkdir(exist_ok=True)
    paths = resolve_layout(ROOT, read_layout(ROOT))
    ensure(paths)
    if __name__ == "__main__":
        print(json.dumps({key:str(value) for key,value in paths.items()}))
except (OSError, ValueError) as error:
    raise SystemExit(f"Layout error: {error}") from error

local=ROOT/'Podcast/_config/runtime.local.txt'
if not local.exists():local=ROOT/'runtime.local.txt'
config=local.read_text(encoding='utf-8-sig').splitlines() if local.exists() else []
LAB=Path(config[0]) if config else (ROOT/'voiceLab' if (ROOT/'voiceLab').exists() else ROOT/'Podcast/_runtime/voiceLab')

def claim(folder, role):
    # Windows releases the one-byte lock when the process exits, even after a crash.
    import errno
    import msvcrt
    handle = (folder / (role + '.lock')).open('a+b')
    handle.seek(0)
    try:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        handle.close()
        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return None
    return handle
