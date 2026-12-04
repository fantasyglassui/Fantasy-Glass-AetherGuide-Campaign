"""Reference stitcher: builds one buyer's AetherGuide_Content zip from the parts.

The download service (worker/src/content.js in the engine repo) does the same
in JavaScript; this copy is for tests and for building a zip by hand.

    python3 tools/stitch_content.py dist/content-parts-3.5.1 out.zip campaign AetherGuide_Gold
"""
import json
import pathlib
import struct
import sys
import zlib


def stitch(parts_prefix, items):
    m = json.loads(pathlib.Path(parts_prefix + ".json").read_text(encoding="utf-8"))
    blob = pathlib.Path(parts_prefix + ".bin").read_bytes()
    mods = [x for x in m["modules"] if x["item"] in items]
    out, central = bytearray(), bytearray()

    def add(raw, info):
        off = len(out)
        out.extend(raw)
        name = info["path"].encode("utf-8")
        central.extend(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, 0x0800, info["method"],
                                   info["time"], info["date"], info["crc"], info["csize"], info["usize"],
                                   len(name), 0, 0, 0, 0, 0, off) + name)

    for e in m["base"] + [e for x in mods for e in x["entries"]]:
        add(blob[e["offset"]:e["offset"] + e["length"]], e)
    # The TOC: stored (method 0), written fresh for this buyer.
    toc = ("\n".join(m["tocHeader"] + [x["toc"] for x in mods]) + "\n").encode("utf-8")
    name = f"{m['folder']}/{m['folder']}.toc".encode("utf-8")
    crc = zlib.crc32(toc) & 0xFFFFFFFF
    info = {"path": name.decode(), "crc": crc, "csize": len(toc), "usize": len(toc), "method": 0,
            "time": m["tocTime"], "date": m["tocDate"]}
    add(struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0x0800, 0, info["time"], info["date"], crc,
                    len(toc), len(toc), len(name), 0) + name + toc, info)
    count = len(m["base"]) + sum(len(x["entries"]) for x in mods) + 1
    cd_off = len(out)
    out.extend(central)
    out.extend(struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, count, count, len(central), cd_off, 0))
    return bytes(out)


if __name__ == "__main__":
    pathlib.Path(sys.argv[2]).write_bytes(stitch(sys.argv[1], set(sys.argv[3:])))
