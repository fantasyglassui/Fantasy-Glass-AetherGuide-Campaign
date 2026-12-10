"""Gathering routes (12-60): the campaign with Mining or Herbalism worked in, so
you reach 60 with your skill high. Rules are in tools/README.md ("Gathering
route rules").

The campaign's own route (routes.Variant: same zones, quests and order), then,
along each path through the route choices (routes.per_path):

1. At the start, learn the profession from the trainer nearest the first step
   (and, for Mining, buy a Mining Pick).
2. For each skill range of the Professions pack's plan (professions.py MINING_PLAN,
   HERB_PLAN: which nodes, and the character levels each range suits), a gathering
   loop in the zone the route visits at those levels with the most nodes of that
   range (QuestieDB's spawn points), at the end of that visit: up to 8 stops at the
   busiest groups of nodes, in a short closed loop, round again until the skill
   reaches the top of the range (GATHER_LOOP steps; the add-on reads your skill).
3. Each rank (Journeyman, Expert, Artisan) is trained after the loop that reaches
   the skill it needs, once the character has the level for it (Forever's 10, 20,
   35), at the nearest trainer.
4. On the first step of every zone visit after that, a line saying which nodes to
   gather on the way at your skill.

Profession steps carry `profession`, so a character without the profession sees
the campaign as it is. The skill each node needs and the rank levels are the
game's rules (professions.py NODE_SKILL, RANKS).

    python3 tools/packs/gather.py --questiedb ../QuestieDB --starter ../Fantasy-Glass-AetherGuide/AetherGuide_Starter

Writes Mining_<Faction>.lua and Herbalism_<Faction>.lua in AetherGuide_Campaign_Gather/ (tools/layout.py).
"""
import sys

import routes as rt
from routes import br, estimate, gen, layout, qd
import common as C
import professions as P

MIN_NODES = 12          # spawn points of a range's nodes for a zone to get its loop
LOOP_STOPS, STOP_RADIUS, STOP_MIN = 8, 4.0, 3
ON_THE_WAY = 6          # spawn points of a node for the "on the way" line to name it
TRAINER_LOOKAHEAD = 6   # zone stays to look ahead for one with a trainer


class Gather(rt.Variant):
    prof = None
    plan = None

    def __init__(self, db):
        super().__init__(db)
        self.pack = P.Pack(db)
        self.report = {}

    def after_route(self, faction, parts):
        parts = super().after_route(faction, parts)
        return rt.per_path(parts, lambda sub: self.add_gathering(faction, sub))

    # -- data ---------------------------------------------------------------
    def nodes(self, area, names):
        return self.pack.node_points(names, area)

    def area_of(self, s):
        return self.db.map_to_area.get(s["zoneMapId"])

    # -- the pass -------------------------------------------------------------
    def visits(self, flat):
        """[(first index, last index, area, level at the start)] of each stay in a zone,
        on the steps every character of the path sees."""
        race = "Human" if self.faction == "Alliance" else "Orc"
        clock = estimate.Clock(self.db, level=12)
        out = []
        for i, (_, s) in enumerate(flat):
            if not rt.universal(s) or not estimate.applies(s, race=race):
                continue
            area = self.area_of(s)
            if out and out[-1][2] == area:
                out[-1][1] = i
            else:
                out.append([i, i, area, clock.level])
            clock.step(s)
        return out

    def add_gathering(self, faction, parts):
        """One path through the route: the main route, and on its own each side
        branch (a part no other part leads to, such as Horde's Silverpine Forest)."""
        self.faction = faction
        pointed = {m.get("nextGuideId") for m, _ in parts}
        branches = [gi for gi, (m, _) in enumerate(parts) if gi and m["id"] not in pointed]
        out = [list(steps) for _, steps in parts]
        groups = [[gi for gi in range(len(parts)) if gi not in branches]] + [[gi] for gi in branches]
        for k, gis in enumerate(groups):
            flat = [(gi, s) for gi in gis for s in parts[gi][1]]
            if not flat:
                continue
            before = self.gather_flat(faction, flat, report=k == 0)
            for gi in gis:
                out[gi] = []
            for i, (gi, s) in enumerate(flat):
                out[gi].extend(before.get(i, []))
                out[gi].append(s)
        return [(meta, steps) for (meta, _), steps in zip(parts, out)]

    def gather_flat(self, faction, flat, report=True):
        """{index in flat: steps to insert before it} for one stretch of route."""
        visits = self.visits(flat)
        before = {}                                 # flat index -> steps to insert before it

        def put(i, steps):
            # Steps go before a step of the path (routes.per_path keeps them with it).
            before.setdefault(min(i, len(flat) - 1), []).extend(steps)

        # 1. Learn it at the start.
        first_area = self.area_of(flat[0][1])
        learn = self.pack.train_step(self.prof, faction, "Apprentice", first_area)
        for s in learn:
            s["action"], s["skillName"] = "LEARN_PROFESSION", self.prof
            s.pop("profession", None)
            s["note"] = (s["note"].split(". You need level")[0]
                         + ". Already have it? This step ticks itself off.")
        if self.prof == "Mining":
            learn += self.pack.buy_step(P.MINING_PICK, faction, first_area,
                                        "Buy a Mining Pick from {vendor} in {place}: you need one in your bags to mine.",
                                        self.prof)
        put(0, learn)

        # 2 and 3. A loop for each skill range, ranks trained in between.
        brackets = [b for b in self.plan if isinstance(b, dict)]
        ranks_before = {}                           # bracket index -> rank to train before it
        bi = 0
        for item in self.plan:
            if isinstance(item, tuple):
                if item[1] != "Apprentice":
                    ranks_before[bi] = item[1]
            else:
                bi += 1
        pos = 0                                     # visits before this index are used up
        skill_at = []                               # (flat index, skill from there on, names)
        placed = []
        for k, b in enumerate(brackets):
            rank = ranks_before.get(k)
            if rank:
                need_level = P.RANKS[rank][2]
                j = next((j for j in range(pos, len(visits)) if visits[j][3] >= need_level), None)
                if j is None:
                    break
                # A stay in a zone with a trainer of the profession soon after, if there is one.
                here = {t["area"] for t in self.pack.trainers(self.prof, faction)}
                j = next((k for k in range(j, min(j + TRAINER_LOOKAHEAD, len(visits))) if visits[k][2] in here), j)
                t = self.trainer_step(faction, rank, visits[j][2])
                put(visits[j][0], t)
                pos = j
            cand = []
            for j in range(pos, len(visits)):
                lvl, area = visits[j][3], visits[j][2]
                if lvl > b["levels"][1]:
                    break
                if lvl < b["levels"][0] or area not in C.ZONES:
                    continue
                pts = [p for p in self.nodes(area, b["nodes"]) if P.NODE_SKILL[p[2]] <= b["hi"]]
                if len(pts) >= MIN_NODES:
                    # Before 60 if the range can be: the point is to reach 60 with it done.
                    cand.append((lvl < 60, len(pts), -j, j, pts))
            if not cand:
                # Past this range's levels already: the next zone with enough nodes.
                for j in range(pos, len(visits)):
                    area = visits[j][2]
                    if area not in C.ZONES:
                        continue
                    pts = [p for p in self.nodes(area, b["nodes"]) if P.NODE_SKILL[p[2]] <= b["hi"]]
                    if len(pts) >= MIN_NODES:
                        cand.append((False, 0, -j, j, pts))
                        break
            if not cand:
                if report:
                    self.report.setdefault(faction, []).append(f"{self.prof} {b['lo']}-{b['hi']}: no zone on the route")
                continue
            j, pts = max(cand)[-2:]
            area = visits[j][2]
            loop = self.loop(faction, area, b, pts, flat[visits[j][1]][1])
            if not loop:
                continue
            put(visits[j][1] + 1, loop)
            placed.append(f"{self.prof} {b['lo']}-{b['hi']}: {C.zone_name(area)} (level {visits[j][3]})")
            skill_at.append((visits[j][1] + 1, b["hi"]))
            pos = j + 1
        if report:
            rep = self.report.setdefault(faction, [])
            rep.extend(p for p in placed if p not in rep)     # once, though every path is planned

        # 4. What to gather on the way.
        for j, (i0, _, area, _) in enumerate(visits):
            skill = 0
            for idx, sk in skill_at:
                if idx <= i0:
                    skill = sk
            if not skill or area not in C.ZONES:
                continue
            names = self.on_the_way(area, skill)
            if names:
                s = flat[i0][1]
                verb = P.VERB[self.prof]
                s["note"] = (s.get("note") or "").rstrip() + f" {self.prof}: {verb} {C.name_list(names)} on the way."

        return before

    def trainer_step(self, faction, rank, area):
        """Train a rank (TRAIN_RANK, ticked off when your skill cap is the rank's) from a
        trainer in this zone, or the faction's capital on this continent."""
        ts = [t for t in self.pack.trainers(self.prof, faction) if t["area"] == area]
        if ts:
            t = ts[0]
        else:
            t = self.pack.pick_trainer(self.prof, faction, area, rank)
        if not t:
            self.report.setdefault(faction, []).append(f"{self.prof}: no {rank} trainer near {C.zone_name(area)}")
            return []
        need, cap, lvl = P.RANKS[rank]
        note = (f"When your {self.prof} skill is {need}, learn {rank} {self.prof} from {t['name']} in "
                f"{C.zone_name(t['area'])} (any {self.prof} trainer can teach it). It raises your skill cap to {cap}.")
        s = self.pack.step("TRAIN_RANK", t["area"], t["x"], t["y"], note=note)
        s.update(skillName=self.prof, skillCap=cap, profession=self.prof)
        return [s]

    def on_the_way(self, area, skill):
        """Nodes a character with this skill still gets skill from (orange, yellow or
        green: under the node's skill + 100) that spawn in the zone, highest first."""
        kinds = P.ORES if self.prof == "Mining" else P.HERBS
        names = [n for n in kinds if P.NODE_SKILL[n] <= skill < P.NODE_SKILL[n] + 100]
        counts = {n: len(self.nodes(area, [n])) for n in names}
        keep = [n for n in names if counts[n] >= ON_THE_WAY]
        return sorted(keep, key=lambda n: -P.NODE_SKILL[n])[:3]

    def loop(self, faction, area, b, pts, near_step):
        verb = P.VERB[self.prof]
        names = [n for n in b["nodes"] if any(p[2] == n for p in pts)]
        first = (f"{self.prof} {b['lo']}-{b['hi']} in {C.zone_name(area)}: once this stay's quests are done, "
                 f"follow this loop and {verb} every {C.name_list(names)} you pass.")

        def stop_note(i, n, kinds, total):
            top = [k for k, _ in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))][:3]
            return f"Stop {i} of {n}: {C.name_list(top)} spawn around here ({total} spots)."
        last = (f"Go round again from stop 1 until your {self.prof} skill is {b['hi']}; "
                f"it ticks off by itself when you get there.")
        steps = self.pack.loop_steps(pts, area, faction, self.prof, STOP_RADIUS, LOOP_STOPS, STOP_MIN, first,
                                     stop_note, last, start_near=(near_step["x"], near_step["y"]))
        tag = f"{self.prof}-{b['lo']}-{area}"
        for s in steps:
            s["action"], s["skillName"], s["skillTarget"] = "GATHER_LOOP", self.prof, b["hi"]
            s["_loop"] = tag
        return steps

    # -- writing --------------------------------------------------------------
    def lua(self, faction, parts):
        # A loop's last stop goes back to its first one (loopStart, a step number in
        # the guide), set now that no pass moves steps any more.
        for _, steps in parts:
            first = {}
            for i, s in enumerate(steps, 1):
                tag = s.pop("_loop", None)
                if not tag:
                    continue
                first.setdefault(tag, i)
                nxt = steps[i] if i < len(steps) else None
                if not nxt or nxt.get("_loop") != tag:
                    s["loopStart"] = first[tag]
        return super().lua(faction, parts)


class Mining(Gather):
    key, stem, category, title_prefix = "mining", "Mining", "Mining route (12-60)", "Mining: "
    prof, plan = "Mining", P.MINING_PLAN


class Herbalism(Gather):
    key, stem, category, title_prefix = "herbalism", "Herbalism", "Herbalism route (12-60)", "Herbalism: "
    prof, plan = "Herbalism", P.HERB_PLAN


def main(argv):
    import tempfile  # noqa: F401
    for cls in (Mining, Herbalism):
        v, _ = rt.write(cls, argv)
        for faction in ("Alliance", "Horde"):
            print(f"{faction} {cls.prof}: " + "; ".join(v.report.get(faction, [])))


if __name__ == "__main__":
    main(sys.argv[1:])
