-- The campaign's catalog (Manifest.lua) against the family add-ons it names:
-- loading each family's TOC files registers exactly the guides the catalog
-- lists for that family, and EngineCheck.lua asks older engines to update.
-- Run from the repo root: lua5.1 tests/manifest_test.lua   (tests/check.sh runs it)
local failures = 0
local realPrint = print
local function check(ok, msg)
    if not ok then
        failures = failures + 1
        realPrint("FAIL: " .. msg)
    end
end

local function readLines(path)
    local f = assert(io.open(path, "r"), "can't open " .. path)
    local lines = {}
    for line in f:lines() do lines[#lines + 1] = (line:gsub("\r$", "")) end
    f:close()
    return lines
end

-- A stand-in engine that records guides and packs.
local registered, packs, printed, guides
local function NewEngine(fields)
    registered, packs, printed, guides = {}, {}, {}, {}
    AetherGuide = { API_VERSION = 1, ENGINE_VERSION = 11602, stepConditions = { choice = function() end } }
    for k, v in pairs(fields or {}) do AetherGuide[k] = v end
    function AetherGuide:RegisterGuide(g) registered[#registered + 1] = g.id; guides[g.id] = g end
    function AetherGuide:RegisterPack(meta) packs[#packs + 1] = meta end
    print = function(msg) printed[#printed + 1] = msg end
    C_Timer = nil
end

-- The catalog.
NewEngine()
dofile("Manifest.lua")
local catalog = AetherGuide.CampaignCatalog
check(type(catalog) == "table", "Manifest.lua sets AetherGuide.CampaignCatalog")
check(#registered == 0, "Manifest.lua registers no guides itself")
check(#packs == 1 and packs[1].id == "campaign" and packs[1].addon == "AetherGuide_Campaign",
    "Manifest.lua registers the campaign pack once")
local tocVersion
for _, line in ipairs(readLines("AetherGuide_Campaign.toc")) do
    tocVersion = tocVersion or line:match("^## Version:%s*(%S+)")
end
check(packs[1] and packs[1].version == tocVersion, "pack version is AetherGuide_Campaign.toc's")

local total = 0
for _, family in ipairs(catalog.order) do
    local addon = catalog.addons[family]
    check(addon == "AetherGuide_Campaign_" .. family:sub(1, 1):upper() .. family:sub(2), family .. ": add-on name")
    -- Load the family's add-on the way the game would: its TOC's files, in order.
    local fields, files = {}, {}
    for _, line in ipairs(readLines(addon .. "/" .. addon .. ".toc")) do
        local k, v = line:match("^## ([%w%-]+):%s*(.-)%s*$")
        if k then fields[k] = v
        elseif line ~= "" and not line:match("^#") then files[#files + 1] = line end
    end
    check(fields["X-AetherGuide-Family"] == family, addon .. ": TOC family")
    check(fields["LoadOnDemand"] == "1", addon .. ": load on demand")
    check(fields["Dependencies"] == "AetherGuide, AetherGuide_Campaign", addon .. ": dependencies")
    registered = {}
    for _, f in ipairs(files) do dofile(addon .. "/" .. f) end
    local want, got = {}, {}
    for _, id in ipairs(catalog.families[family] or {}) do want[id] = true end
    for _, id in ipairs(registered) do
        got[id] = true
        check(want[id], addon .. " registers " .. id .. ", which the catalog doesn't list for " .. family)
        check(catalog.byId[id] == family, id .. ": byId says " .. tostring(catalog.byId[id]))
    end
    for id in pairs(want) do check(got[id], "catalog lists " .. id .. " but " .. addon .. " doesn't register it") end
    check(#registered > 0, addon .. " registers guides")
    total = total + #registered
end
-- Each catalog entry carries the guide's own menu fields, so a chapter whose
-- family isn't loaded shows the same name (shortTitle), detail text
-- (description), category, faction and levels as a loaded one.
local FIELDS = { "title", "shortTitle", "description", "category", "faction", "minLevel", "maxLevel" }
local withShort, withDescription = 0, 0
for id, g in pairs(guides) do
    local entry = catalog.guides[id]
    check(type(entry) == "table", id .. ": no catalog.guides entry")
    if type(entry) == "table" then
        for _, k in ipairs(FIELDS) do
            check(entry[k] == g[k], id .. ": catalog " .. k .. " is " .. tostring(entry[k]) .. ", the guide's is " .. tostring(g[k]))
        end
        if entry.shortTitle then withShort = withShort + 1 end
        if entry.description then withDescription = withDescription + 1 end
    end
end
check(withShort > 0 and withDescription > 0, "the catalog carries short titles and descriptions")
for id in pairs(catalog.guides) do check(guides[id] ~= nil, "catalog.guides has " .. id .. ", which no family registers") end

check(#packs[1].guides == total, "the pack lists every guide (" .. #packs[1].guides .. " of " .. total .. ")")

-- An engine without API_VERSION 1 gets nothing.
NewEngine({ API_VERSION = 2 })
dofile("Manifest.lua")
check(AetherGuide.CampaignCatalog == nil and #packs == 0, "Manifest.lua stops on another API version")

-- EngineCheck: older engines are asked to update; one that loads on demand isn't.
local function EngineCheck(fields)
    NewEngine(fields)
    dofile("EngineCheck.lua")
    return printed[1]
end
check(EngineCheck({ ENGINE_VERSION = 11500 }) ~= nil, "EngineCheck: 1.15 is asked to update")
check(EngineCheck({ stepConditions = {} }) ~= nil, "EngineCheck: no route choices is asked to update")
local msg = EngineCheck({})
check(msg ~= nil and msg:find("update", 1, true) ~= nil, "EngineCheck: an engine that can't load families on demand is asked to update")
check(EngineCheck({ EnsureGuideLoaded = function() end, LoadCampaignCatalog = function() end }) == nil,
    "EngineCheck: an engine that loads families on demand gets no message")

print = realPrint
if failures > 0 then
    print(failures .. " manifest checks failed")
    os.exit(1)
end
print("Manifest and family add-ons: " .. #catalog.order .. " families, " .. total .. " guides, all match")
