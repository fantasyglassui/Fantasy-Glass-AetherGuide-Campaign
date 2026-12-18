-- The engine's guide-format check on every guide this repo ships (10.0, 10-805).
--
--   ENGINE=../Fantasy-Glass-AetherGuide lua5.1 tools/guide_format.lua [files ...]
--
-- Loads the engine's own RouteCodec.lua and GuideFormat.lua from ENGINE (a
-- checkout of the engine's matching branch) and runs GF.Validate, the check
-- the game runs, on each guide registered by the route families
-- (AetherGuide_Campaign_*/) and the packs (packs/*/), or by the files given.
-- Each file runs in a closed box that keeps what it hands to RegisterGuide
-- (everything else it calls on AetherGuide does nothing).
--
-- Fails (exit 1) on any error or warning (a bad value: a section name that's
-- too long, an unknown class, a map ID that isn't a number...) and on any field
-- the engine doesn't read (a typo, or a field the engine dropped: data of the
-- route's own goes under a name starting with x_). Softer notes (a quest step
-- without a note) are counted, not failed. Exit 2: ENGINE isn't set or a file
-- doesn't load.
local engine = os.getenv("ENGINE")
if not engine or engine == "" then
    io.stderr:write("ENGINE isn't set: point it at a checkout of the engine repo (its matching branch)\n")
    os.exit(2)
end

local E = { L = setmetatable({}, { __index = function(_, k) return k end }) }
AetherGuide = E
for _, f in ipairs({ "RouteCodec.lua", "GuideFormat.lua" }) do
    local chunk, err = loadfile(engine .. "/" .. f)
    if not chunk then io.stderr:write("can't load the engine's " .. f .. ": " .. tostring(err) .. "\n"); os.exit(2) end
    chunk("AetherGuide", {})
end
local GF = assert(E.GuideFormat, "the engine's GuideFormat.lua didn't load")
AetherGuide = nil

local files = {}
for _, a in ipairs(arg or {}) do files[#files + 1] = a end
if #files == 0 then
    local p = io.popen("git ls-files 'AetherGuide_Campaign_*/*.lua' 'packs/*.lua'")
    for line in p:lines() do files[#files + 1] = line end
    p:close()
end

local function Box(found)
    local stand = setmetatable({ API_VERSION = 1, L = E.L }, { __index = function() return function() end end })
    function stand:RegisterGuide(g) found[#found + 1] = g; return true end
    return { AetherGuide = stand, string = string, table = table, math = math, pairs = pairs, ipairs = ipairs,
        type = type, tostring = tostring, tonumber = tonumber, select = select, unpack = unpack, next = next,
        setmetatable = setmetatable, getmetatable = getmetatable, rawget = rawget, rawset = rawset,
        assert = assert, error = error, pcall = pcall, print = function() end }
end

-- A note about a field the engine doesn't read (GF's own field lists say which).
local function Unknown(p, isStep)
    if p.severity ~= 1 or type(p.field) ~= "string" or p.field:match("^x_") then return false end
    if isStep then return not GF.STEP_FIELDS[p.field] and not p.field:match("^note_%a%a%a%a$") end
    return not GF.GUIDE_FIELDS[p.field] and not p.field:match("^notes_%a%a%a%a$")
end

local guides, bad, notes, exit = 0, 0, 0, 0
for _, path in ipairs(files) do
    local chunk, err = loadfile(path)
    if not chunk then
        print(("%s: doesn't load: %s"):format(path, tostring(err))); exit = 2
    else
        local found = {}
        setfenv(chunk, Box(found))
        local ok, runErr = pcall(chunk, "AetherGuide_Campaign", {})
        if not ok then
            print(("%s: stopped with an error: %s"):format(path, tostring(runErr))); exit = 2
        end
        for _, g in ipairs(found) do
            guides = guides + 1
            local report = GF.Validate(g)
            local lines = GF.Lines(report, 1000)
            local shown = 0
            for i, p in ipairs(report.problems) do
                if p.severity >= 2 or Unknown(p, p.step ~= nil) then
                    if shown == 0 then print(("%s: %s"):format(path, tostring(g.id))) end
                    shown = shown + 1
                    if shown <= 20 then print("  " .. (lines[i] or p.text)) end
                else
                    notes = notes + 1
                end
            end
            if shown > 20 then print(("  ... and %d more"):format(shown - 20)) end
            if shown > 0 then bad = bad + 1; if exit == 0 then exit = 1 end end
        end
    end
end
print(("Guide format (the engine's GuideFormat.lua): %d guides in %d files, %d with problems, %d softer notes."):format(
    guides, #files, bad, notes))
if guides == 0 and exit == 0 then print("FAIL: no guides found"); exit = 1 end
os.exit(exit)
