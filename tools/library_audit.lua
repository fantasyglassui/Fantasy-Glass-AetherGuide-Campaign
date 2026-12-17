-- 9.0 (9021): runs every Lua file the game loads from the campaign (the
-- campaign add-on, each route family, each pack, in TOC order) the way the
-- game would, against a stand-in AetherGuide, and lists what registers:
-- every guide with its step count, every pack with its guide list, and any
-- file that doesn't load or stops with an error. With --engine, each guide
-- is also checked with the engine's own guide rules (GuideFormat.lua).
--
--   lua5.1 tools/library_audit.lua [--engine ../Fantasy-Glass-AetherGuide] [repo root]
--
-- Prints tab-separated lines for tools/library_audit.py:
--   FILE  <path>  ok|error  <message>
--   GUIDE <path>  <id>  <steps>  <faction>  <kind>  <errors>  <warnings>
--   PACK  <path>  <id>  <guides listed>
local engine, root = nil, "."
do
    local i = 1
    while arg and arg[i] do
        if arg[i] == "--engine" then engine = arg[i + 1]; i = i + 1 else root = arg[i] end
        i = i + 1
    end
end

local GF
if engine then
    local E = { L = setmetatable({}, { __index = function(_, k) return k end }) }
    AetherGuide = E
    for _, f in ipairs({ "RouteCodec.lua", "GuideFormat.lua" }) do
        local chunk = loadfile(engine .. "/" .. f)
        if chunk then pcall(chunk, "AetherGuide", {}) end
    end
    GF = E.GuideFormat
    AetherGuide = nil
end

local function Lines(path)
    local f = io.open(path, "r")
    if not f then return nil end
    local out = {}
    for line in f:lines() do out[#out + 1] = line end
    f:close()
    return out
end

local function TocFiles(dir, toc)
    local out = {}
    for _, line in ipairs(Lines(dir .. "/" .. toc) or {}) do
        line = line:gsub("\r", ""):gsub("^%s+", ""):gsub("%s+$", "")
        if line ~= "" and not line:find("^#") and line:lower():find("%.lua$") then out[#out + 1] = dir .. "/" .. line end
    end
    return out
end

local function Dirs(pattern)
    local out = {}
    local p = io.popen('ls -d ' .. pattern .. ' 2>/dev/null')
    if p then for d in p:lines() do out[#out + 1] = d end; p:close() end
    table.sort(out)
    return out
end

-- The add-ons, in the order a player would get them.
local addons = { { root, "AetherGuide_Campaign.toc" } }
for _, d in ipairs(Dirs(root .. "/AetherGuide_Campaign_*")) do addons[#addons + 1] = { d, d:match("[^/]+$") .. ".toc" } end
for _, d in ipairs(Dirs(root .. "/packs/AetherGuide_*")) do addons[#addons + 1] = { d, d:match("[^/]+$") .. ".toc" } end

local function Rel(path) return (path:gsub("^" .. root:gsub("%p", "%%%0") .. "/", "")) end
local function Out(...) print(table.concat({ ... }, "\t")) end

-- A stand-in for the game: any AetherGuide call or unknown global does nothing.
local function Nothing() return nil end
local quiet
quiet = setmetatable({}, { __index = function() return quiet end, __call = Nothing })
for _, a in ipairs(addons) do
    for _, path in ipairs(TocFiles(a[1], a[2])) do
        local found, packs = {}, {}
        local stand = setmetatable({ API_VERSION = 1, ENGINE_VERSION = 99999, L = setmetatable({}, { __index = function(_, k) return k end }),
            stepConditions = { choice = true } }, { __index = function() return quiet end })
        function stand:RegisterGuide(g) found[#found + 1] = g; return true end
        function stand:RegisterPack(p) packs[#packs + 1] = p; return true end
        local env = setmetatable({ AetherGuide = stand, print = Nothing }, { __index = function(_, k)
            local v = _G[k]
            if v ~= nil and k ~= "io" and k ~= "os" and k ~= "require" and k ~= "dofile" and k ~= "loadfile" then return v end
            return quiet
        end })
        local chunk, err = loadfile(path)
        if not chunk then
            Out("FILE", Rel(path), "error", tostring(err))
        else
            setfenv(chunk, env)
            local ok, runErr = pcall(chunk, a[2]:gsub("%.toc$", ""), {})
            Out("FILE", Rel(path), ok and "ok" or "error", ok and "" or tostring(runErr):gsub("[\t\n]", " "))
        end
        for _, g in ipairs(found) do
            local errors, warnings = "-", "-"
            if GF and GF.Validate then
                local okV, report = pcall(GF.Validate, g)
                if okV and type(report) == "table" then
                    errors, warnings = tostring(report.errors or 0), tostring(report.warnings or 0)
                    local first
                    for _, p in ipairs(report.problems or {}) do
                        if p.severity and p.severity >= 2 then first = p; break end
                    end
                    if first then
                        Out("FINDING", Rel(path), tostring(g.id), tostring(first.step or "-"), first.severity == 3 and "error" or "warning",
                            (tostring(first.text):gsub("[\t\n]", " ")))
                    end
                end
            end
            Out("GUIDE", Rel(path), tostring(g.id), tostring(type(g.steps) == "table" and #g.steps or 0), tostring(g.faction or "-"),
                tostring(g.kind or "-"), errors, warnings)
        end
        for _, p in ipairs(packs) do
            Out("PACK", Rel(path), tostring(p.id), table.concat(type(p.guides) == "table" and p.guides or {}, ","))
        end
    end
end
