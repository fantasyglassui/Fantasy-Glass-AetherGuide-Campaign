-- Route choices and reputation for the engine's route simulator.
--
-- The simulator plays every step it's given. Load this file with the campaign
-- files to play one path through the route choices, the way the add-on's choice
-- and reputation filters will:
--
--   SIM_CHOICES=darkshore,eastern SIM_REP=92:6 \
--     lua5.1 tests/simulate.lua <campaign>/tests/sim_choices.lua <campaign>/AetherGuide_Campaign_Campaign/*_Campaign_12_60.lua
--
-- SIM_CHOICES: option ids to take (any stage not named takes its first option).
-- SIM_REP: factionId:standing pairs the pretend character has (none by default).
-- Not part of the add-on (tests/ isn't in the TOC).
if not AetherGuide or not AetherGuide.RegisterStepCondition then return end

local function split(s)
    local out = {}
    for word in (s or ""):gmatch("[^,%s]+") do out[#out + 1] = word end
    return out
end

local wanted = {}
for _, id in ipairs(split(os.getenv("SIM_CHOICES"))) do wanted[id] = true end
local rep = {}
for _, pair in ipairs(split(os.getenv("SIM_REP"))) do
    local f, st = pair:match("^(%d+):(%d+)$")
    if f then rep[tonumber(f)] = tonumber(st) end
end

local picked
local function Picked()
    if picked then return picked end
    picked = {}
    for _, g in pairs(AetherGuide:GetAllGuides()) do
        for _, c in ipairs(g.choices or {}) do
            local chosen
            for _, o in ipairs(c.options or {}) do
                if wanted[o.id] then chosen = o.id end
            end
            chosen = chosen or (c.options and c.options[1] and c.options[1].id)
            if chosen then picked[chosen] = true end
        end
    end
    return picked
end

AetherGuide:RegisterStepCondition("choice", function(value) return Picked()[value] == true end)
AetherGuide:RegisterStepCondition("rep", function(value)
    return type(value) == "table" and (rep[value.factionId] or 0) >= (tonumber(value.standing) or 9)
end)
