-- AetherGuide_Campaign/EngineCheck.lua
-- The campaign's routes use pickup requirements and other fields that older
-- versions of the free AetherGuide add-on ignore. Ask the player to update.
local NEEDED = 11601 -- AetherGuide 1.16.1

if not AetherGuide then return end
if (AetherGuide.ENGINE_VERSION or 0) >= NEEDED then return end

local function Warn()
    print("|cff66d9ffAetherGuide Campaign:|r please update the free |cffffd966AetherGuide|r add-on to 1.16.1 or newer. "
        .. "The campaign still loads, but it can send you to quests you can't take. "
        .. "Get it from CurseForge or aetherguide.fantasyglassui.com/install.html.")
end
if C_Timer and C_Timer.After then
    C_Timer.After(8, Warn) -- after the login messages, so it isn't missed
else
    Warn()
end
