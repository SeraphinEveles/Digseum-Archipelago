"""Builds dist/: digseum.apworld and Digseum-Archipelago-Mod.zip. Usage: python tools/build.py"""
import json, re, shutil, struct, sys, types, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORLD, MOD, DIST = ROOT / "digseum", ROOT / "mod", ROOT / "dist"
sys.path.insert(0, str(ROOT))
pkg = types.ModuleType("digseum"); pkg.__path__ = [str(WORLD)]; sys.modules["digseum"] = pkg
from digseum.game_data import SHOP, SITES  # noqa: E402
from digseum.names import ITEMS, LOCATIONS  # noqa: E402


def write_pck(target: Path, files: dict[str, bytes]) -> None:
    names = sorted(files)
    paths = [("res://" + n).encode() for n in names]
    paths = [p + b"\0" * (-len(p) % 4) for p in paths]
    header = 4 + 16 + 12 + 64 + 4
    base = header + sum(4 + len(p) + 8 + 8 + 16 + 4 for p in paths)
    base += -base % 32
    with target.open("wb") as f:
        f.write(b"GDPC" + struct.pack("<4I", 2, 4, 2, 2) + struct.pack("<IQ", 0, base) + b"\0" * 64)
        f.write(struct.pack("<I", len(names)))
        offset = 0
        for n, p in zip(names, paths):
            size = len(files[n])
            f.write(struct.pack("<I", len(p)) + p + struct.pack("<QQ", offset, size) + b"\0" * 16 + struct.pack("<I", 0))
            offset += size + -size % 32
        f.write(b"\0" * (base - f.tell()))
        for n in names:
            f.write(files[n] + b"\0" * (-len(files[n]) % 32))


shutil.rmtree(DIST, ignore_errors=True)
(DIST / "mod/ap_mod").mkdir(parents=True)

with zipfile.ZipFile(DIST / "digseum.apworld", "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(WORLD.rglob("*")):
        rel = path.relative_to(WORLD)
        if path.is_file() and "__pycache__" not in rel.parts and rel.parts[0] != "test":
            data = path.read_bytes()
            if rel.name == "archipelago.json":
                data = json.dumps({**json.loads(data), "version": 7, "compatible_version": 7}, indent=1).encode()
            z.writestr(f"digseum/{rel.as_posix()}", data)

GODOT_AP = MOD / "godot_ap_src"
files = {p.relative_to(GODOT_AP).as_posix(): p.read_bytes() for p in (GODOT_AP / "godot_ap").rglob("*.gd")}
with zipfile.ZipFile(GODOT_AP / "assets.zip") as z:
    files |= {name: z.read(name) for name in z.namelist()}
files |= {f"digseum_ap/{n}.gd": (MOD / f"src/{n}.gd").read_bytes() for n in ("mod", "ui", "patcher")}
files["digseum_ap/data.json"] = json.dumps({"items": {k: v[1] for k, v in ITEMS.items()},
                                            "locations": {k: v[1] for k, v in LOCATIONS.items()},
                                            "shop_prices": {u[0]: u[2] for u in SHOP},
                                            "site_prices": {s[0]: s[2:4] for s in SITES[1:13]}}).encode()
write_pck(DIST / "mod/ap_mod/digseum_ap.pck", files)
shutil.copy(MOD / "src/boot.gd", DIST / "mod/ap_mod/boot.gd")
shutil.copy(MOD / "godot_ap_src/LICENSE-GodotAP.md", DIST / "mod/ap_mod/LICENSE-GodotAP.md")
shutil.copy(MOD / "godot_ap_src/licenses/OF-LICENSE.txt", DIST / "mod/ap_mod/LICENSE-Noto-fonts.txt")

classes = (MOD / "godot_ap_src/classes.cfg").read_text().removeprefix("list=").strip()
classes = re.sub(r"\s*\n\s*", " ", classes)
(DIST / "mod/ap_mod/override.template.cfg").write_text(
    f'''_global_script_classes={classes}

[autoload]

APBoot="*@MOD_DIR@/boot.gd"
Archipelago="*res://godot_ap/autoloads/archipelago.tscn"
APMod="*res://digseum_ap/mod.gd"
''', newline="\n")
(DIST / "mod/Install Archipelago.bat").write_text(r'''@echo off
rem Writes override.cfg, which makes Digseum load the Archipelago mod. Run again if you move the game.
cd /d "%~dp0"
if not exist Digseum.exe (
  echo Put this file and the ap_mod folder next to Digseum.exe, then run it again.
  pause
  exit /b 1
)
powershell -NoProfile -Command "$d=(Get-Location).Path.Replace('\','/').TrimEnd('/')+'/ap_mod'; $t=[IO.File]::ReadAllText($d+'/override.template.cfg').Replace('@MOD_DIR@',$d); [IO.File]::WriteAllText((Get-Location).Path+'\override.cfg',$t)"
if errorlevel 1 (echo Something went wrong. & pause & exit /b 1)
echo Archipelago mod turned on.
pause
''', newline="\r\n")
(DIST / "mod/Uninstall Archipelago.bat").write_text('''@echo off
rem Turns the mod off. Your Archipelago saves and the normal save are both kept.
cd /d "%~dp0"
if exist override.cfg del override.cfg
echo Archipelago mod turned off.
pause
''', newline="\r\n")
with zipfile.ZipFile(DIST / "Digseum-Archipelago-Mod.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted((DIST / "mod").rglob("*")):
        if path.is_file():
            z.write(path, path.relative_to(DIST / "mod").as_posix())
print({p.relative_to(DIST).as_posix(): p.stat().st_size for p in DIST.rglob("*") if p.is_file()})
