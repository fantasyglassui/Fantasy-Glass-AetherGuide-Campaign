"""Build AetherGuide_Content: the campaign and every guide pack as one add-on folder.

Players used to install the campaign as seven folders and each pack as one
more. From AetherGuide 3.2 everything they buy is one folder,
AetherGuide_Content, holding one module per former folder (the engine's
Modules.lua): AetherGuide_Campaign and its route families, and each pack.
A module's files stay as text until the engine needs them.

Nobody gets every module: the download service (worker/ in the engine repo)
builds each buyer's AetherGuide_Content zip from the modules they own. So
this script writes, besides a full folder for testing:

  content-parts-<version>.bin   every module file as a ready zip entry
                                (local header + deflated data), back to back
  content-parts-<version>.json  where each entry is (offset, length, CRC,
                                sizes) and which module it belongs to, plus
                                the TOC's header lines

The service fetches the .json, then the byte ranges of the modules a buyer
owns from the .bin, writes the TOC and the zip's central directory, and
streams the result. It never compresses anything itself.

    python3 tools/build_content.py --version 4.0.0 --out dist
    python3 tools/build_content.py --version 4.0.0 --out dist --zip   # also a full zip, for testing
"""
import argparse
import json
import pathlib
import re
import struct
import time
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOLDER = "AetherGuide_Content"
MIN_ENGINE = 50000            # AetherGuide 5.0: pack translations, walkthrough wings, side panel and travel data; 4.x shows "update AetherGuide"
KEEP_META = ("Version", "X-Part-Of", "X-AetherGuide-Family", "X-AetherGuide-MinEngine", "X-AetherGuide-Data")
TOC_HEADER = [
    "## Interface: 16001",
    "## Title: AetherGuide - Content",
    "## Notes: The AetherGuide campaign and guide packs you own.",
    "## Author: Jon",
    "## Version: {version}",
    "## Dependencies: AetherGuide",
    "## IconTexture: Interface\\AddOns\\AetherGuide\\Art\\AetherGuideIcon",
    "## Category: Quests & Leveling",
    "## X-AetherGuide-MinEngine: {min_engine}",
    "Check.lua",
]
CHECK_LUA = """-- AetherGuide_Content/Check.lua: the content needs AetherGuide @VERSION@ or newer.
local E = AetherGuide
if not E then return end
-- Each content module checks this result before registering any chunks.
E.contentCoreCompatible = type(E.RegisterModule) == "function" and (tonumber(E.ENGINE_VERSION) or 0) >= @MIN@
if not E.contentCoreCompatible then
    local function say()
        print("|cff66d9ffAetherGuide:|r your campaign and packs need a newer AetherGuide. Update the free AetherGuide add-on (@VERSION@ or newer).")
    end
    if C_Timer and C_Timer.After then C_Timer.After(5, say) else say() end
end
""".replace("@MIN@", str(MIN_ENGINE)).replace("@VERSION@", f"{MIN_ENGINE // 10000}.{MIN_ENGINE // 100 % 100}")


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def long_str(text):
    n = 0
    while ("]" + "=" * n + "]") in text:
        n += 1
    eq = "=" * n
    return f"[{eq}[\n{text}]{eq}]"


def read_toc(path):
    meta, files = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("##"):
            k, _, v = line[2:].partition(":")
            meta[k.strip()] = v.strip()
        elif line and not line.startswith("#"):
            files.append(line.replace("\\", "/"))
    return meta, files


def sources():
    """(module name, folder, toc path, item) for every module, in load order."""
    out = [("AetherGuide_Campaign", ROOT, ROOT / "AetherGuide_Campaign.toc", "campaign")]
    for d in sorted(ROOT.glob("AetherGuide_Campaign_*")):
        if (d / f"{d.name}.toc").exists():
            out.append((d.name, d, d / f"{d.name}.toc", "campaign"))
    for d in sorted((ROOT / "packs").iterdir()):
        if d.is_dir() and (d / f"{d.name}.toc").exists():
            out.append((d.name, d, d / f"{d.name}.toc", d.name))
    return out


def module_lua(name, folder, toc):
    meta, files = read_toc(toc)
    deps = [d.strip() for d in meta.get("Dependencies", "").split(",") if d.strip() and d.strip() != "AetherGuide"]
    keep = {k: v for k, v in meta.items() if k in KEEP_META}
    title = re.sub(r"\|c[0-9a-fA-F]{8}|\|r", "", meta.get("Title", name))
    lod = meta.get("LoadOnDemand") == "1"
    lines = [f"-- {name}: built by tools/build_content.py (don't edit)",
             "local E = AetherGuide",
             # Check.lua runs first: on an engine that's too old, no module registers.
             "if not (E and E.contentCoreCompatible) then return end",
             "E:RegisterModule({ name = %s, title = %s, notes = %s, loadOnDemand = %s, deps = { %s }, meta = { %s } })" % (
                 lua_str(name), lua_str(title), lua_str(meta.get("Notes", "")), "true" if lod else "false",
                 ", ".join(lua_str(d) for d in deps),
                 ", ".join(f"[{lua_str(k)}] = {lua_str(v)}" for k, v in sorted(keep.items())))]
    for f in files:
        lines.append(f"E:AddModuleChunk({lua_str(name)}, {lua_str(f)}, {long_str((folder / f).read_text(encoding='utf-8'))})")
    notices = {}
    for extra in sorted(folder.iterdir()) if folder != ROOT else [ROOT / "THIRD_PARTY_NOTICES.txt"]:
        if extra.is_file() and extra.suffix == ".txt":
            notices[f"Modules/{name}/{extra.name}"] = extra.read_text(encoding="utf-8")
    return "\n".join(lines) + "\n", meta.get("Version", ""), notices


# -- zip entries -----------------------------------------------------------------
def dos_time(t=None):
    lt = time.gmtime(t if t is not None else 1_700_000_000)
    return ((lt.tm_hour << 11) | (lt.tm_min << 5) | (lt.tm_sec // 2),
            (((lt.tm_year - 1980) << 9) | (lt.tm_mon << 5) | lt.tm_mday))


def local_entry(path, data, when):
    """A zip local file header plus deflated data, and its central-directory facts."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    comp = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = comp.compress(raw) + comp.flush()
    crc = zlib.crc32(raw) & 0xFFFFFFFF
    name = path.encode("utf-8")
    t, d = when
    head = struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0x0800, 8, t, d, crc, len(body), len(raw), len(name), 0)
    return head + name + body, {"path": path, "crc": crc, "csize": len(body), "usize": len(raw),
                                "method": 8, "time": t, "date": d}


def build(version, out, full_zip=False):
    out = pathlib.Path(out)
    folder = out / FOLDER
    when = dos_time()
    files = {"Check.lua": CHECK_LUA}           # path inside the folder -> text
    modules = []
    for name, src, toc, item in sources():
        text, mver, notices = module_lua(name, src, toc)
        rel = f"Modules/{name}.lua"
        files[rel] = text
        files.update(notices)
        modules.append({"name": name, "item": item, "version": mver, "files": [rel] + sorted(notices)})
    header = [h.format(version=version, min_engine=MIN_ENGINE) for h in TOC_HEADER]
    toc_full = "\n".join(header + [m["files"][0] for m in modules]) + "\n"
    # The full folder (testing, and AetherGuide Complete buyers get the same set).
    for rel, text in list(files.items()) + [(f"{FOLDER}.toc", toc_full)]:
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    # Parts: each file as a ready zip entry, back to back, grouped by module.
    blob = bytearray()
    entries = {}
    for rel in ["Check.lua"] + [f for m in modules for f in m["files"]]:
        data, info = local_entry(f"{FOLDER}/{rel}", files[rel], when)
        info["offset"], info["length"] = len(blob), len(data)
        blob += data
        entries[rel] = info
    manifest = {
        "folder": FOLDER, "version": version, "minEngine": MIN_ENGINE,
        "tocHeader": header, "tocTime": when[0], "tocDate": when[1],
        "base": [entries["Check.lua"]],
        "modules": [dict(m, entries=[entries[f] for f in m["files"]], toc=m["files"][0]) for m in modules],
    }
    (out / f"content-parts-{version}.bin").write_bytes(bytes(blob))
    (out / f"content-parts-{version}.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    if full_zip:
        import zipfile
        with zipfile.ZipFile(out / f"{FOLDER}-{version}-full.zip", "w", zipfile.ZIP_DEFLATED) as z:
            # The same bytes every build (5.0 #145): a fixed time and mode on
            # every entry, not the files' own.
            for p in sorted(folder.rglob("*")):
                if p.is_file():
                    info = zipfile.ZipInfo(p.relative_to(out).as_posix(), date_time=(2023, 11, 14, 22, 13, 20))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o644 << 16
                    z.writestr(info, p.read_bytes())
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", default="dist")
    ap.add_argument("--zip", action="store_true", help="also write the full folder as a zip")
    args = ap.parse_args()
    m = build(args.version.lstrip("v"), args.out, args.zip)
    print(f"{len(m['modules'])} modules: " + ", ".join(x["name"] for x in m["modules"]))


if __name__ == "__main__":
    main()
