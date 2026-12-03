-- "Leveling with friends" (Group.lua). Run from the engine checkout (it uses the engine's test harness):
--   cd ../Fantasy-Glass-AetherGuide && lua5.1 ../Fantasy-Glass-AetherGuide-Campaign/tests/group_test.lua
local here = (arg and arg[0] or ""):match("^(.*)/tests/[^/]*$") or "."
local H = dofile("tests/harness.lua")({ "RouteAhead.lua", "StartAnywhere.lua", here .. "/Group.lua" })
local test, eq, Engine, at = H.test, H.eq, H.Engine, H.at
local G = Engine.CampaignGroup
print("Leveling with friends tests")

local function guide(id, n)
    local steps = {}
    for i = 1, n do steps[i] = at("ACCEPT", { questId = 9000 + i, note = "step " .. i }) end
    assert(Engine:RegisterGuide({ id = id, title = id, faction = "Alliance", steps = steps }))
end
guide("campaign_alliance_westfall_12_20", 4)
guide("group_alliance_westfall_12_20", 6)

test("twins: campaign <-> group, other guides have none", function()
    eq(G.Twin("campaign_alliance_westfall_12_20", true), "group_alliance_westfall_12_20", "to group")
    eq(G.Twin("group_alliance_westfall_12_20", false), "campaign_alliance_westfall_12_20", "to solo")
    eq(G.Twin("speed_alliance_westfall_12_20", true), nil, "speed route")
    eq(G.Twin("group_alliance_westfall_12_20", true), nil, "already group")
end)

test("turning the setting on and off swaps the route you're on", function()
    Engine:SelectGuide("campaign_alliance_westfall_12_20", 1)
    Engine:SetSetting("campaignGroup", true)
    eq(AetherGuideCharDB.activeGuideId, "group_alliance_westfall_12_20", "on")
    Engine:SetSetting("campaignGroup", false)
    eq(AetherGuideCharDB.activeGuideId, "campaign_alliance_westfall_12_20", "off")
end)

test("/ag group on|off", function()
    Engine.slashCommands.group.fn("on")
    eq(Engine:GetSetting("campaignGroup"), true, "on")
    eq(AetherGuideCharDB.activeGuideId, "group_alliance_westfall_12_20", "switched")
    Engine.slashCommands.group.fn("off")
    eq(Engine:GetSetting("campaignGroup"), false, "off")
end)

test("at login, the route follows the setting", function()
    Engine:SelectGuide("campaign_alliance_westfall_12_20", 1)
    AetherGuideDB.campaignGroup = true
    G.Reconcile()
    eq(AetherGuideCharDB.activeGuideId, "group_alliance_westfall_12_20", "followed")
    AetherGuideDB.campaignGroup = false
end)

test("other guides are left alone", function()
    local g = H.newGuide({ at("ACCEPT", { questId = 1 }) })
    Engine:SelectGuide(g.id)
    Engine:SetSetting("campaignGroup", true)
    eq(AetherGuideCharDB.activeGuideId, g.id, "unchanged")
    Engine:SetSetting("campaignGroup", false)
end)

H.done()
