-- AetherGuide_ShortSessions/Pack.lua
if not AetherGuide or AetherGuide.API_VERSION ~= 1 or not AetherGuide.RegisterPack then return end

AetherGuide:RegisterPack({
    id = "short_sessions",
    title = "Short sessions",
    version = "1.0.0",
    kind = "pack",
    addon = "AetherGuide_ShortSessions",
    routeSchema = 2,
    -- No guides of its own: it plans inn stops on whichever route you play.
    guides = {},
})
