-- AetherGuide_Campaign/Group.lua
-- "Leveling with friends": the campaign's group routes (AetherGuide_Campaign_Group,
-- tools/packs/group.py) for players who level together. Turning it on swaps the
-- campaign guide you're on for its group twin (campaign_alliance_westfall_12_20
-- <-> group_alliance_westfall_12_20) and picks up where your quests show you are;
-- turning it off swaps back. /ag group on|off, or the setting under Party.
-- Group routes can also be picked in the guide menu like any other route.
local E = AetherGuide
if not E or not E.RegisterSetting or not E.SelectGuide then return end

local KEY = "campaignGroup"

-- The other family's twin of a guide id, or nil when it isn't a 12-60 route guide.
local function Twin(id, toGroup)
    if type(id) ~= "string" then return nil end
    if toGroup then
        local rest = id:match("^campaign_(.+)$")
        return rest and ("group_" .. rest)
    end
    local rest = id:match("^group_(.+)$")
    return rest and ("campaign_" .. rest)
end

local function Say(msg)
    local head = "|cff66d9ffAetherGuide:|r "
    if E.ThemeText then head = E:ThemeText(head) end
    print(head .. msg)
end

-- Move to the twin of the active guide, at the first step you haven't done.
local function Switch(toGroup, quiet)
    local db = AetherGuideCharDB
    local active = db and db.activeGuideId
    local twin = Twin(active, toGroup)
    if not twin then return false end
    if not (E.EnsureGuideLoaded and E:EnsureGuideLoaded(twin)) and not E:GetGuide(twin) then return false end
    local guide = E:GetGuide(twin)
    if not guide then return false end
    db.guideProgress = db.guideProgress or {}
    if not db.guideProgress[twin] and E.StartAnywhere and E.StartAnywhere.ResumeIndex then
        local ok, idx = pcall(E.StartAnywhere.ResumeIndex, E.StartAnywhere, guide)
        if ok and type(idx) == "number" then db.guideProgress[twin] = idx end
    end
    local ok = E:SelectGuide(twin)
    if ok and not quiet then
        Say(toGroup and ("Leveling with friends: now on the group route, " .. (guide.title or twin) .. ".")
            or ("Back on the solo route, " .. (guide.title or twin) .. "."))
    end
    return ok
end

E:RegisterSetting({
    key = KEY, section = "party", default = false,
    label = "Leveling with friends",
    tooltip = "Use the campaign's group routes: group quests and dungeons on the way, with how many players each needs. Turn it off to go back to the solo route.",
    onChange = function(on) Switch(on and true or false) end,
})

if E.RegisterSlash then
    E:RegisterSlash("group", function(rest)
        local arg = (rest or ""):lower():match("^%s*(%S*)")
        if arg == "on" or arg == "off" then
            E:SetSetting(KEY, arg == "on")
        elseif arg == "" then
            E:SetSetting(KEY, not E:GetSetting(KEY))
        else
            Say("/ag group on, /ag group off, or /ag group to switch.")
            return
        end
        Say(E:GetSetting(KEY) and "Leveling with friends is on." or "Leveling with friends is off.")
    end, "leveling with friends: the campaign's group routes (on/off)")
end

-- At login: if the setting and the route you're on disagree (a route picked
-- before the setting changed, or on another character), follow the setting.
local function Reconcile()
    local on = E:GetSetting(KEY) and true or false
    local active = AetherGuideCharDB and AetherGuideCharDB.activeGuideId
    if Twin(active, on) then Switch(on, true) end
end
if E.RegisterCallback then E:RegisterCallback("ENGINE_READY", Reconcile) end

-- For tests.
E.CampaignGroup = { Twin = Twin, Switch = Switch, Reconcile = Reconcile }
