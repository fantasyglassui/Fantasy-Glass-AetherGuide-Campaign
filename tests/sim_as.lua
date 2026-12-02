-- Load this before the pack files when running the engine's route simulator, to
-- play the routes as another class, race or faction (the simulator always plays
-- a Human or Orc warrior). Not part of any add-on.
--
--   SIM_CLASS=MAGE SIM_RACE_ALLIANCE=Gnome SIM_RACE_HORDE=Troll \
--     lua5.1 tests/simulate.lua path/to/tests/sim_as.lua path/to/pack/*.lua
-- SIM_FACTION=Horde plays guides for both factions as Horde.
local cls = os.getenv("SIM_CLASS")
local raceA = os.getenv("SIM_RACE_ALLIANCE")
local raceH = os.getenv("SIM_RACE_HORDE")
local faction = os.getenv("SIM_FACTION")

local baseFaction = UnitFactionGroup
if faction and faction ~= "" then
    UnitFactionGroup = function() return faction end
end
if cls and cls ~= "" then
    UnitClass = function() return cls, cls end
end
if (raceA and raceA ~= "") or (raceH and raceH ~= "") then
    local baseRace = UnitRace
    UnitRace = function(unit)
        local f = UnitFactionGroup(unit)
        local r = (f == "Horde") and raceH or raceA
        if r and r ~= "" then return r, r end
        return baseRace(unit)
    end
end
local _ = baseFaction
