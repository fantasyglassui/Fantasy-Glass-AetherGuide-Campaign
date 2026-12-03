-- AetherGuide_Campaign/EngineCheck.lua
-- The campaign's routes use pickup requirements, route choices and other fields
-- that older versions of the free AetherGuide add-on ignore, and the routes now
-- come in separate add-ons (AetherGuide_Campaign_Campaign, _Speed, _Alt,
-- _Hardcore, _Dungeon) that AetherGuide 2.0 loads only when you need them.
-- Ask the player to update when their AetherGuide can't do all of that.
local NEEDED = 11601 -- AetherGuide 1.16.1

if not AetherGuide then return end

-- Route choices ("choice" on a step) need an AetherGuide that filters them;
-- without it every option's steps show one after another.
local function KnowsChoices()
    return type(AetherGuide.stepConditions) == "table" and AetherGuide.stepConditions.choice ~= nil
end

-- Loading a route family only when it's needed (Manifest.lua's catalog).
-- Older versions load every family at login, which works but is slower.
local function LoadsOnDemand()
    return type(AetherGuide.EnsureGuideLoaded) == "function" and type(AetherGuide.LoadCampaignCatalog) == "function"
end

local GET_IT = "Get it from CurseForge or aetherguide.fantasyglassui.com/install.html."

local function Warn()
    if (AetherGuide.ENGINE_VERSION or 0) < NEEDED then
        print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to 1.16.1 or newer. "
            .. "The campaign still loads, but it can send you to quests you can't take. " .. GET_IT)
    elseif not KnowsChoices() then
        print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to 2.0 or newer. "
            .. "Some parts of the campaign let you pick where to level, and this version shows every choice one "
            .. "after another. " .. GET_IT)
    elseif not LoadsOnDemand() then
        print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to the latest version. "
            .. "This version loads every campaign route when you log in, which makes logging in slower. " .. GET_IT)
    end
end
if C_Timer and C_Timer.After then
    C_Timer.After(8, Warn) -- after the login messages (and after every add-on has loaded), so it isn't missed
else
    Warn()
end
