-- AetherGuide_Campaign/EngineCheck.lua
-- The campaign's routes use pickup requirements, route choices and other fields
-- that older versions of the free AetherGuide add-on ignore. Ask the player to update.
local NEEDED = 11601 -- AetherGuide 1.16.1

if not AetherGuide then return end

-- Route choices ("choice" on a step) need an AetherGuide that filters them;
-- without it every option's steps show one after another.
local function KnowsChoices()
    return type(AetherGuide.stepConditions) == "table" and AetherGuide.stepConditions.choice ~= nil
end

local function Warn()
    if (AetherGuide.ENGINE_VERSION or 0) < NEEDED then
        print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to 1.16.1 or newer. "
            .. "The campaign still loads, but it can send you to quests you can't take. "
            .. "Get it from CurseForge or aetherguide.fantasyglassui.com/install.html.")
    elseif not KnowsChoices() then
        print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to 2.0 or newer. "
            .. "Some parts of the campaign let you pick where to level, and this version shows every choice one "
            .. "after another. Get it from CurseForge or aetherguide.fantasyglassui.com/install.html.")
    end
end
if C_Timer and C_Timer.After then
    C_Timer.After(8, Warn) -- after the login messages (and after every add-on has loaded), so it isn't missed
else
    Warn()
end
