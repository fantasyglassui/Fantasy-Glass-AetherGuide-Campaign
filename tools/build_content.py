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
    python3 tools/build_content.py --version 4.0.0 --out dist --verify dist-old/content-lock-4.0.0.json

9.0 adds three files and two checks:

  content-lock-<version>.json      (9113) every input the build read and the
                                   tools that read it, each with its SHA-256,
                                   and every file it wrote with its SHA-256.
                                   --verify LOCK builds again and compares: the
                                   same inputs must give the same outputs byte
                                   for byte (exit 1 when not), and inputs that
                                   changed since LOCK are listed (exit 2).
  guide-manifest-<version>.json    (9111) every packaged guide with stable step
                                   ids, hashes and dependencies
                                   (tools/content_release.py compares two).
  content-licenses-<version>.json  (9114) each module's datasets with their
                                   redistribution terms and attribution, from
                                   tools/data/content_licenses.json. A module
                                   that isn't listed, or uses a dataset whose
                                   licence is unknown (and wasn't shipped
                                   before the list, pendingReview), is not
                                   packaged: the build stops.
"""
import argparse
import hashlib
import json
import pathlib
import platform
import re
import struct
import sys
import time
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOLDER = "AetherGuide_Content"
MIN_ENGINE = 50000            # AetherGuide 5.0: pack translations, walkthrough wings, side panel and travel data; 4.x shows "update AetherGuide"
KEEP_META = ("Version", "X-Part-Of", "X-AetherGuide-Family", "X-AetherGuide-MinEngine", "X-AetherGuide-Data")
TOC_HEADER = [
    "## Interface: 16001",
    "## Title: AetherGuide - Content",
    "## Notes: The AetherGuide 12-60 campaign and every guide pack, free.",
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


# -- 9114: licences ---------------------------------------------------------------
LICENSES = ROOT / "tools" / "data" / "content_licenses.json"


class LicenseBlocked(Exception):
    pass


def notices_text(name, folder):
    """The module's own notices, or its parent's (the route families use the campaign's)."""
    texts = [p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.txt"))] if folder != ROOT else []
    if folder == ROOT or name.startswith("AetherGuide_Campaign"):
        texts.append((ROOT / "THIRD_PARTY_NOTICES.txt").read_text(encoding="utf-8"))
    return "\n".join(texts)


def check_licenses(mods, licenses=None):
    """(record, warnings): each module's datasets and their terms. Raises
    LicenseBlocked for a module that isn't listed, a dataset that isn't, a
    dataset whose licence is unknown (unless pendingReview), and a missing
    attribution for a known licence."""
    lic = licenses if licenses is not None else json.loads(LICENSES.read_text(encoding="utf-8"))
    datasets, listed = lic.get("datasets", {}), lic.get("modules", {})
    blocked, pending, record = [], {}, {}
    for name, folder in mods:
        uses = listed.get(name)
        if not uses:
            blocked.append(f"{name}: not in tools/data/content_licenses.json (which datasets does it use?)")
            continue
        text = notices_text(name, folder)
        record[name] = []
        for d in uses:
            info = datasets.get(d)
            if info is None:
                blocked.append(f"{name}: dataset {d} isn't described in tools/data/content_licenses.json")
                continue
            if not info.get("license") or info["license"] == "unknown":
                if info.get("pendingReview"):
                    pending.setdefault(d, []).append(name)
                else:
                    blocked.append(f"{name}: dataset {d} has an unknown licence")
                    continue
            elif info.get("mention") and info["mention"] not in text:
                blocked.append(f"{name}: its notices don't credit {info['name']} ({info.get('attribution')})")
            record[name].append({"dataset": d, "name": info.get("name"), "license": info.get("license"),
                                 "redistribution": info.get("redistribution"), "attribution": info.get("attribution")})
    if blocked:
        raise LicenseBlocked("\n".join(blocked))
    warnings = [f"{d} has no recorded licence yet, in {len(m)} module{'s' if len(m) != 1 else ''} "
                f"({', '.join(x.replace('AetherGuide_', '') for x in m)}): {datasets[d]['pendingReview']}"
                for d, m in sorted(pending.items())]
    return record, warnings


# -- 9113: what went in, what came out --------------------------------------------
def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def inputs_of(mods_files):
    """Every file the build reads, relative to the repo, with its hash, plus the tools."""
    paths = set(mods_files)
    for tool in ("tools/build_content.py", "tools/content_release.py", "tools/data/content_licenses.json"):
        paths.add(ROOT / tool)
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(paths) if p.exists()}


def toolchain():
    return {"python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION}


def compare_locks(old, new):
    """(changed inputs, outputs that differ although the inputs are the same, toolchain differences)."""
    a, b = old.get("inputs", {}), new.get("inputs", {})
    changed_inputs = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    oa, ob = old.get("outputs", {}), new.get("outputs", {})
    differ = [] if changed_inputs else sorted(k for k in set(oa) | set(ob) if oa.get(k) != ob.get(k))
    tools = sorted(k for k in set(old.get("toolchain", {})) | set(new.get("toolchain", {}))
                   if old.get("toolchain", {}).get(k) != new.get("toolchain", {}).get(k))
    return changed_inputs, differ, tools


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


def build(version, out, full_zip=False, licenses=None):
    out = pathlib.Path(out)
    folder = out / FOLDER
    when = dos_time()
    files = {"Check.lua": CHECK_LUA}           # path inside the folder -> text
    modules = []
    srcs = sources()
    # Nothing is packaged with data we may not ship (9114).
    lic_record, lic_warnings = check_licenses([(n, f) for n, f, _, _ in srcs], licenses)
    for w in lic_warnings:
        print("warning: " + w, file=sys.stderr)
    read = []
    for name, src, toc, item in srcs:
        _, listed = read_toc(toc)
        read += [toc] + [src / f for f in listed]
        read += sorted(src.glob("*.txt")) if src != ROOT else [ROOT / "THIRD_PARTY_NOTICES.txt"]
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
    written = {}

    def emit(name, data):
        data = data if isinstance(data, bytes) else data.encode("utf-8")
        (out / name).write_bytes(data)
        written[name] = sha(data)
    emit(f"content-parts-{version}.bin", bytes(blob))
    emit(f"content-parts-{version}.json", json.dumps(manifest, indent=1))
    emit(f"content-licenses-{version}.json", json.dumps({"version": version, "modules": lic_record}, indent=1,
                                                         sort_keys=True, ensure_ascii=False) + "\n")
    import content_release        # here: it imports this file
    guides = content_release.manifest(ROOT, version)
    emit(f"guide-manifest-{version}.json", json.dumps(guides, sort_keys=True, separators=(",", ":"),
                                                      ensure_ascii=False) + "\n")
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
        written[f"{FOLDER}-{version}-full.zip"] = sha((out / f"{FOLDER}-{version}-full.zip").read_bytes())
    for rel in sorted(files):
        written[f"{FOLDER}/{rel}"] = sha(files[rel])
    written[f"{FOLDER}/{FOLDER}.toc"] = sha(toc_full)
    lock = {"version": version, "inputs": inputs_of(read), "toolchain": toolchain(),
            "outputs": dict(sorted(written.items()))}
    (out / f"content-lock-{version}.json").write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n",
                                                      encoding="utf-8")
    manifest["lock"] = lock
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", default="dist")
    ap.add_argument("--zip", action="store_true", help="also write the full folder as a zip")
    ap.add_argument("--verify", metavar="LOCK", help="a content-lock-<version>.json to build the same bytes as")
    args = ap.parse_args()
    try:
        m = build(args.version.lstrip("v"), args.out, args.zip)
    except LicenseBlocked as e:
        print("BLOCKED: not packaged, the licences aren't clear:\n" + str(e), file=sys.stderr)
        return 3
    print(f"{len(m['modules'])} modules: " + ", ".join(x["name"] for x in m["modules"]))
    if args.verify:
        old = json.loads(pathlib.Path(args.verify).read_text(encoding="utf-8"))
        if old.get("version") != m["lock"]["version"]:
            print(f"note: the lock is for version {old.get('version')}; build with --version {old.get('version')}")
        inputs, differ, tools = compare_locks(old, m["lock"])
        for t in tools:
            print(f"note: {t} differs from the pinned build ({old['toolchain'].get(t)} -> {m['lock']['toolchain'].get(t)})")
        if inputs:
            print(f"{len(inputs)} inputs differ from the pinned ones, so the outputs can't be compared:")
            for k in inputs[:40]:
                print("  " + k)
            return 2
        if differ:
            print(f"NOT REPRODUCIBLE: the same inputs gave {len(differ)} different outputs:")
            for k in differ[:40]:
                print("  " + k)
            return 1
        print(f"Reproduced: {len(m['lock']['outputs'])} outputs match the pinned build byte for byte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
