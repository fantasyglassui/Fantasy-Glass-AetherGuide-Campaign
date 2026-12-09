-- AetherGuide_Campaign/ShortSessions.lua
-- Short sessions (part of the campaign since 3.2; in 3.0 it was its own pack):
-- plays any route in pieces of about an hour (or the length you pick), each
-- ending at an inn so you log out rested. Off until you turn it on in settings
-- (Quests) or with /ag short on.
--
-- It doesn't copy the routes. While you play, it looks at the steps ahead on
-- your route (only the ones for your class, race and route choices), works
-- out roughly how long each takes, and picks the first step near an inn that
-- falls close to the end of your hour. The tracker says where you'll stop and
-- how long is left; when you finish that step, the arrow points at the inn.
--
--   /ag short            where this session stops
--   /ag short 45         sessions of 45 minutes (20-180)
--   /ag short new        start a new session now (the timer starts at login)
--   /ag short on|off     turn it on or off
if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterSetting then return end
local Engine = AetherGuide
local L = Engine.L or setmetatable({}, { __index = function(_, k) return k end })

local SS = {}
Engine.ShortSessions = SS

SS.DEFAULT_MINUTES = 60
SS.EARLY = 15         -- a stop may come this many minutes before the hour
SS.LATE = 20          -- or this many after, when no inn is closer
SS.INN_RANGE = 250    -- yards from the step to the inn
SS.LOOK_AHEAD = 500   -- steps

-- Minutes per step, the same simple model the route generators use
-- (tools/packs/estimate.py): talking 0.3, kill or collect 4, a dungeon
-- objective 6, anything else 1.5; a flight 3, the hearthstone 0.5.
local TALK = { ACCEPT = true, TURNIN = true, HANDIN = true, TRAIN = true, SETHEARTH = true, FLIGHTPATH = true, BUY = true, LEARN = true }
function SS.ActionMinutes(step)
    local a = step.action
    if a == "TRAVEL" then return 0 end
    if a == "FLY" then return step.learn and 0.3 or 3 end
    if a == "HEARTH" then return step.hearth == "SET" and 0.3 or 0.5 end
    if TALK[a] then return 0.3 end
    if a == "COMPLETE" or a == "KILL" or a == "COLLECT" or a == "GRIND" then return step.dungeon and 6 or 4 end
    return 1.5
end

-- AetherGuide 4.0 learns how fast your class really goes against this model
-- (ClassTime.lua); with it, session stops are tuned to your class.
function SS.ClassFactor()
    local CT = Engine.ClassTime
    local f = CT and CT.Factor and CT:Factor()
    return tonumber(f) or 1
end

-- Running speed in yards a second: on foot, mounted from 40.
local function Speed(level) return (level or 1) >= 40 and 11 or 7 end
local PATH = 1.3       -- paths aren't straight lines
local ZONE_HOP = 6     -- minutes to cross to another continent or an unknown spot

-- A step's world position as { cont, x, y } (yards), or nil.
local function World(step)
    local c, x, y = Engine:GetStepWorldPos(step)
    if not x then return nil end
    return { cont = c, x = x, y = y }
end

-- Minutes from one step's spot to the next.
function SS.TravelMinutes(from, to, level, afterJump)
    if afterJump then return 0 end -- a flight or the hearthstone took you there
    if not (from and to) then return 0 end
    if from.cont ~= to.cont then return ZONE_HOP end
    local yards = math.sqrt((from.x - to.x) ^ 2 + (from.y - to.y) ^ 2)
    return yards * PATH / Speed(level) / 60
end

function SS:Minutes()
    local m = AetherGuideDB and tonumber(AetherGuideDB.shortSessionMinutes)
    return m and math.max(20, math.min(180, m)) or self.DEFAULT_MINUTES
end

SS.KEY = "shortSessions"
function SS:On() return Engine:GetSetting(SS.KEY) and true or false end

-- Session clock: since login, or since /ag short new.
local startedAt
local function Now() return (GetTime and GetTime()) or os.clock() end
function SS:Elapsed()
    if not startedAt then startedAt = Now() end
    return (Now() - startedAt) / 60
end
function SS:NewSession() startedAt = Now(); self.plan = nil end

-- Inns on a map for your faction (the engine's reference data), cached.
local innCache = {}
local function Inns(mapId)
    if innCache[mapId] then return innCache[mapId] end
    local R = Engine.ReferenceWorld
    local side = UnitFactionGroup and UnitFactionGroup("player") or nil
    local list = {}
    for _, s in ipairs((R and R.Services and R:Services(mapId, "inn", side)) or {}) do
        list[#list + 1] = { name = s[2], mapId = mapId, x = s[5], y = s[6] }
    end
    innCache[mapId] = list
    return list
end
SS.Inns = Inns

-- The inn within reach of a step, or nil.
function SS:InnNear(step)
    local mid = tonumber(step and step.zoneMapId)
    if not mid then return nil end
    local here = World(step)
    if not here then return nil end
    local best, bestYards
    for _, inn in ipairs(Inns(mid)) do
        local w = World({ zoneMapId = inn.mapId, x = inn.x, y = inn.y })
        if w and w.cont == here.cont then
            local yards = math.sqrt((w.x - here.x) ^ 2 + (w.y - here.y) ^ 2)
            if yards <= self.INN_RANGE and (not bestYards or yards < bestYards) then best, bestYards = inn, yards end
        end
    end
    return best
end

-- Where this session stops: { idx, step, inn, minutes = minutes from now }.
function SS:Plan()
    local guide = Engine:GetActiveGuide()
    if not (guide and guide.steps) or guide.repeatable or not Engine.GetUpcomingSteps then return nil end
    local idx = (AetherGuideCharDB and AetherGuideCharDB.stepIndex) or 1
    local level = UnitLevel and UnitLevel("player") or 1
    local target = self:Minutes() - self:Elapsed()
    local upcoming = Engine:GetUpcomingSteps(guide, idx, self.LOOK_AHEAD, self.LOOK_AHEAD * 2)
    local pc, px, py = Engine:GetPlayerWorldPos()
    local prev = px and { cont = pc, x = px, y = py } or nil
    local total, jumped, last = 0, false, nil
    for _, i in ipairs(upcoming) do
        local step = guide.steps[i]
        local w = World(step)
        total = total + (self.TravelMinutes(prev, w, level, jumped) + self.ActionMinutes(step)) * self.ClassFactor()
        jumped = step.action == "FLY" and not step.learn or (step.action == "HEARTH" and step.hearth ~= "SET")
        if w then prev = w end
        local inn = self:InnNear(step)
        if inn then
            if total >= target - self.EARLY then
                -- The first inn stop near the hour; past the late limit, the last one before it.
                if total <= target + self.LATE or not last then
                    return { idx = i, step = step, inn = inn, minutes = total }
                end
                return last
            end
            last = { idx = i, step = step, inn = inn, minutes = total }
        end
        if total > target + self.LATE and last then return last end
    end
    return last
end

local function InnPlace(inn)
    local zone = C_Map and C_Map.GetMapInfo and C_Map.GetMapInfo(inn.mapId)
    zone = zone and zone.name
    return zone and (L["%s's inn in %s"]):format(inn.name, zone) or (L["%s's inn"]):format(inn.name)
end

local function Say(msg) print(AetherGuide:ThemeText("|cff66d9ffAetherGuide:|r ") .. msg) end

local function T(minutes)
    minutes = math.max(1, math.floor(minutes + 0.5))
    if minutes < 60 then return (L["%d min"]):format(minutes) end
    return (L["%dh %02dm"]):format(math.floor(minutes / 60), minutes % 60)
end

local announced -- the stop already pointed at
function SS:Refresh()
    if not self:On() then self.plan = nil; return end
    local idx = (AetherGuideCharDB and AetherGuideCharDB.stepIndex) or 1
    -- Finished the stop step: point at the inn once.
    if self.plan and idx > self.plan.idx and announced ~= self.plan then
        announced = self.plan
        local inn = self.plan.inn
        Say((L["that's a good place to stop: %s is close. The arrow points there; log out inside to come back rested. /ag short new starts the next session."]):format(InnPlace(inn)))
        Engine:SetWaypoint({ action = "TRAVEL", zoneMapId = inn.mapId, x = inn.x, y = inn.y, note = InnPlace(inn) }, true)
        self.done = true
        return
    end
    if self.done then return end
    self.plan = self:Plan()
end

function SS:Line()
    if not (self:On() and self.plan) then return nil end
    local p = self.plan
    local desc = Engine.DescribeStep and Engine:DescribeStep(p.step) or ""
    return (L["Short session: %s in. Stop after \"%s\" at %s, in about %s."]):format(T(self:Elapsed()), desc, InnPlace(p.inn), T(p.minutes))
end

SS.noteFn = function()
    local line = SS:Line()
    return line and AetherGuide:ThemeText("|cff8899aa" .. line .. "|r") or nil
end
Engine:RegisterNoteLine("shortSession", SS.noteFn, 95)

Engine:RegisterSetting({
    key = SS.KEY, section = "quests", default = false,
    label = "Short sessions",
    tooltip = "Play in pieces of about an hour, each ending near an inn so you log out rested. The tracker says where this session stops. /ag short 45 changes the length.",
    onChange = function() SS.plan, SS.done = nil, false; SS:Refresh() end,
})

-- The 3.0 Short sessions pack (AetherGuide_ShortSessions) may still be installed.
-- It loads after the campaign and would add a second, always-on tracker line:
-- turn it off for next login and keep only this one.
local OLD_PACK = "AetherGuide_ShortSessions"
function SS:RetireOldPack()
    local mine = SS.noteFn
    if Engine.noteProviders then
        for i = #Engine.noteProviders, 1, -1 do
            local p = Engine.noteProviders[i]
            if p.id == "shortSession" and p.fn ~= mine then table.remove(Engine.noteProviders, i) end
        end
    end
    Engine.ShortSessions = SS
    if Engine.slashCommands and SS.slash then Engine.slashCommands.short = SS.slash end
    local loaded = C_AddOns and C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded(OLD_PACK)
    if loaded and C_AddOns.DisableAddOn then
        pcall(C_AddOns.DisableAddOn, OLD_PACK)
        Say(L["Short sessions are part of the campaign now. The old Short sessions pack is turned off; you can delete its AetherGuide_ShortSessions folder."])
    end
    return loaded and true or false
end

Engine:RegisterCallback("STEP_CHANGED", function() SS:Refresh() end)
Engine:RegisterCallback("ENGINE_READY", function() SS:RetireOldPack(); SS:NewSession(); SS:Refresh() end)

Engine:RegisterSlash("short", function(rest)
    rest = (rest or ""):lower():match("^%s*(.-)%s*$")
    local n = tonumber(rest)
    if n then
        AetherGuideDB.shortSessionMinutes = math.max(20, math.min(180, math.floor(n)))
        SS.plan, SS.done = nil, false
        SS:Refresh()
        Say((L["sessions are now %d minutes."]):format(SS:Minutes()))
    elseif rest == "new" then
        SS:NewSession(); SS.done = false; SS:Refresh()
        Say(L["new session started."])
    elseif rest == "off" or rest == "on" then
        Engine:SetSetting(SS.KEY, rest == "on")
        SS.done = false; SS:Refresh()
        Say(rest == "off" and L["short sessions are off."] or L["short sessions are on."])
    end
    if not SS:On() and rest ~= "off" then
        Say(L["short sessions are off. /ag short on turns them on."])
    elseif rest == "" or n or rest == "new" or rest == "on" then
        local line = SS:Line()
        Say(line or L["no inn stop found ahead on this route yet. Keep going and check again."])
    end
end, "short sessions: where this one stops; /ag short <minutes>, new, off, on")
SS.slash = Engine.slashCommands and Engine.slashCommands.short
