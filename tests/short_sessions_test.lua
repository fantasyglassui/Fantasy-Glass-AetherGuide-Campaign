-- Short sessions (ShortSessions.lua, part of the campaign). Run from the engine checkout (it uses the engine's test harness):
--   cd ../Fantasy-Glass-AetherGuide && lua5.1 ../Fantasy-Glass-AetherGuide-Campaign/tests/short_sessions_test.lua
local here = (arg and arg[0] or ""):match("^(.*)/tests/[^/]*$") or "."
local H = dofile("tests/harness.lua")({ "RouteAhead.lua", here .. "/ShortSessions.lua" })
local test, eq, Engine = H.test, H.eq, H.Engine
local SS = Engine.ShortSessions
print("Short sessions tests")

test("off until you turn it on", function()
    eq(Engine:GetSetting("shortSessions"), false, "default")
    eq(SS:On(), false, "off")
    Engine:SetSetting("shortSessions", true)
    eq(SS:On(), true, "on")
end)

-- 10 yards per map percent on one continent; an inn at 50,50 and one at 90,50.
Engine.GetStepWorldPos = function(_, s) return 0, (s.x or 0) * 10, (s.y or 0) * 10 end
Engine.GetPlayerWorldPos = function() return 0, 0, 0 end
Engine.ReferenceWorld = { Services = function(_, mid, kind)
    if mid == 1429 and kind == "inn" then return { { 1, "Innkeeper Near", "inn", "Alliance", 50, 50 }, { 2, "Innkeeper Far", "inn", "Alliance", 90, 50 } } end
    return {}
end }
UnitFactionGroup = function() return "Alliance" end
UnitLevel = function() return 20 end
local clock = 0
GetTime = function() return clock end

-- Kill steps of 4 minutes each, all at 0,0 except two near the inns.
-- Plays the steps from the first (the stand-in quest log has none of these quests).
local function start(steps)
    Engine:SelectGuide(H.newGuide(steps).id)
    AetherGuideCharDB.stepIndex = 1
end
local function route(nearInnAt, farInnAt, n)
    local steps = {}
    for i = 1, n do
        local s = H.at("COMPLETE", { questId = 100 + i, x = 0, y = 0 })
        if i == nearInnAt then s.x, s.y = 51, 50 end
        if i == farInnAt then s.x, s.y = 90, 51 end
        steps[i] = s
    end
    return steps
end

test("action minutes follow the shared model", function()
    eq(SS.ActionMinutes({ action = "ACCEPT" }), 0.3, "talk")
    eq(SS.ActionMinutes({ action = "COMPLETE" }), 4, "kill")
    eq(SS.ActionMinutes({ action = "COMPLETE", dungeon = "Deadmines" }), 6, "dungeon")
    eq(SS.ActionMinutes({ action = "FLY" }), 3, "flight")
    eq(SS.ActionMinutes({ action = "HEARTH" }), 0.5, "hearth")
end)

test("travel is distance over running speed, nothing after a flight", function()
    eq(math.floor(SS.TravelMinutes({ cont = 0, x = 0, y = 0 }, { cont = 0, x = 420, y = 0 }, 20) * 100 + 0.5), 130, "420 yd on foot")
    eq(SS.TravelMinutes({ cont = 0, x = 0, y = 0 }, { cont = 0, x = 420, y = 0 }, 20, true), 0, "after a flight")
    eq(SS.TravelMinutes({ cont = 0, x = 0, y = 0 }, { cont = 1, x = 0, y = 0 }, 20), 6, "another continent")
end)

test("only steps near an inn can end a session", function()
    eq(SS:InnNear({ zoneMapId = 1429, x = 51, y = 50 }).name, "Innkeeper Near", "10 yards")
    eq(SS:InnNear({ zoneMapId = 1429, x = 0, y = 0 }), nil, "far from any inn")
end)

test("the stop is the inn step near the hour, not an early one", function()
    -- Inn steps at step 3 (about 12 min) and step 15 (about 60 min).
    start(route(3, 15, 30))
    SS:NewSession()
    local p = SS:Plan()
    eq(p.idx, 15, "the one near the hour")
    eq(p.inn.name, "Innkeeper Far", "its inn")
end)

test("with no inn near the hour, the last inn before it", function()
    start(route(3, nil, 40))
    SS:NewSession()
    eq(SS:Plan().idx, 3, "the earlier inn")
end)

test("time already played counts toward the hour", function()
    start(route(3, 15, 30))
    SS:NewSession()
    clock = 50 * 60 -- 50 minutes in
    eq(SS:Plan().idx, 3, "the near one, 12 min ahead, ends the session")
    clock = 0
end)

test("a shorter session length moves the stop", function()
    AetherGuideDB.shortSessionMinutes = 20
    start(route(3, 15, 30))
    SS:NewSession()
    eq(SS:Plan().idx, 3, "20 minute sessions stop at the first inn")
    AetherGuideDB.shortSessionMinutes = nil
end)

test("finishing the stop step points at the inn once", function()
    start(route(3, 15, 30))
    SS:NewSession(); SS.done = false
    SS:Refresh()
    local wp
    Engine.SetWaypoint = function(_, s) wp = s end
    AetherGuideCharDB.stepIndex = 16
    local said = {}
    local real = print; print = function(s) said[#said + 1] = s end
    SS:Refresh()
    print = real
    eq(wp and wp.x, 90, "arrow at the inn")
    eq(#said, 1, "said once")
end)

test("an old Short sessions pack is turned off, with one tracker line left", function()
    -- The 3.0 pack loading after the campaign: its own line and command.
    Engine:RegisterNoteLine("shortSession", function() return "old pack line" end, 95)
    Engine.ShortSessions = {}
    Engine.slashCommands.short = { fn = function() end }
    local disabled
    C_AddOns = { IsAddOnLoaded = function(n) return n == "AetherGuide_ShortSessions" end,
                 DisableAddOn = function(n) disabled = n end }
    local said = {}
    local real = print; print = function(s) said[#said + 1] = s end
    eq(SS:RetireOldPack(), true, "found it")
    print = real
    eq(disabled, "AetherGuide_ShortSessions", "turned off for next login")
    eq(#said, 1, "told once")
    local n = 0
    for _, p in ipairs(Engine.noteProviders) do if p.id == "shortSession" then n = n + 1; eq(p.fn, SS.noteFn, "ours") end end
    eq(n, 1, "one tracker line")
    eq(Engine.ShortSessions, SS, "ours again")
    eq(Engine.slashCommands.short, SS.slash, "our /ag short")
    C_AddOns = nil
end)

H.done()
