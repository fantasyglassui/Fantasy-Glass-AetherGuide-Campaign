-- From AetherGuide/: lua ../DevelopmentChecks/test2-walkthrough.lua
-- To test a mixed install, run in the older core folder and pass the path
-- to the patched AetherGuide_Content directory as the first argument.
local content = (arg and arg[1]) or "../AetherGuide_Content"
local function noop() end
local function frame()
    return {RegisterEvent=noop, UnregisterEvent=noop, RegisterUnitEvent=noop,
        SetScript=function(self, name, fn) self[name]=fn end}
end
CreateFrame=frame
local now, instance, floor, combat = 1000, nil, nil, false
time=function() return now end
GetTime=time
GetServerTime=time
UnitFactionGroup=function() return "Alliance" end
UnitLevel=function() return 60 end
IsInInstance=function() return instance~=nil, instance and "party" or "none" end
InCombatLockdown=function() return combat end
GetInstanceInfo=function() return "", "party", 1, nil, nil, nil, nil, instance end
C_Map={
    GetBestMapForUnit=function() return floor end,
    GetPlayerMapPosition=function() return {x=.5,y=.5} end,
    GetWorldPosFromMapPos=function(map, xy)
        return map==floor and (instance or 0) or 0, {x=xy.x*10000,y=xy.y*10000}
    end,
}
C_QuestLog={IsOnQuest=function() return false end, IsQuestFlaggedCompleted=function() return false end}
AetherGuideDB={autoWaypoint=false}
AetherGuideCharDB={guideProgress={},skippedSteps={}}

local function registrations(toc, folder, addon)
    local count=0
    local ns={}
    for line in io.lines(toc) do
        local file=line:gsub("\r","")
        if file:match("^Modules/") or file:match("^AetherGuide_Starter/") or file=="Check.lua" then
            assert(loadfile(folder..file))(addon,ns)
            if file:match("^Modules/") then count=count+1 end
        end
    end
    return count
end

local function boot(version)
    AetherGuide=nil
    SlashCmdList={}
    for _,file in ipairs({"Locales","Registry","Modules","Core","CampaignLoader","GuideCatalog",
        "AdaptiveCatalog","Development","RouteCodec","GuideQuality","AdaptiveProgress","Walkthrough",
        "Repeatable","EndgameProgress","ReferenceWorld","Branches"}) do
        assert(loadfile(file..".lua"))("AetherGuide",{})
    end
    local E=AetherGuide
    if version then E.ENGINE_VERSION=version end
    registrations("AetherGuide.toc","","AetherGuide")
    local free=#E.moduleOrder
    local modules=registrations(content.."/AetherGuide_Content.toc",content.."/","AetherGuide_Content")
    assert(modules==17)
    if E.ENGINE_VERSION<30600 then
        assert(#E.moduleOrder==free,"incompatible content registered modules")
        assert(not E:LoadModule("AetherGuide_DungeonsAndClasses"))
        assert(not E:GetGuide("pack_dc_dungeon_hall_of_thanes"))
        print("All 17 content registrations rejected on core "..E.ENGINE_VERSION)
    else
        assert(#E.moduleOrder==free+modules)
    end
    return E
end

local E=boot()
if E.ENGINE_VERSION<30600 then return end
local W=E.Walkthrough
local function world(id, map)
    instance,floor=id,map
    W.frame:OnEvent("ZONE_CHANGED_NEW_AREA")
end
local function kill(id)
    W.frame:OnEvent("ENCOUNTER_END",id,"localized",1,5,1)
end
local function focus(i,action)
    local s,index,g=E:GetActiveStep()
    assert(g and g.id=="pack_dc_dungeon_hall_of_thanes" and index==i and s.action==action,
        "unexpected focus "..tostring(index).." "..tostring(s and s.action))
end

world(3065,7000)
local hall=assert(E:GetActiveGuide())
focus(2,"BOSS")
kill(3493);focus(3,"BOSS")
world(nil,nil);world(3065,7000)
assert(W:IsKilled(hall,1),"brief absence lost a partial run")
focus(3,"BOSS")
for _,id in ipairs({3495,3494,3496}) do kill(id) end
for i=1,4 do assert(W:IsKilled(hall,i)) end
local endIndex=AetherGuideCharDB.stepIndex
W:Check();W.frame:OnEvent("PLAYER_ENTERING_WORLD",false,false)
assert(W:IsKilled(hall,4) and AetherGuideCharDB.stepIndex==endIndex)
-- Reload all addon code with the original SavedVariables while still inside.
E=boot();W=E.Walkthrough
assert(E:EnsureGuideLoaded(hall.id))
hall=E:GetGuide(hall.id)
W.frame:OnEvent("PLAYER_ENTERING_WORLD",false,true)
assert(W:IsKilled(hall,4) and AetherGuideCharDB.stepIndex==endIndex)
world(nil,nil);world(3065,7000)
for i=1,4 do assert(not W:IsKilled(hall,i),"completed run retained boss "..i) end
focus(2,"BOSS")
-- An expired partial run resets before the first new encounter event.
kill(3493)
world(nil,nil);now=now+W.NEW_RUN_AFTER+1;combat=true;world(3065,7000)
assert(not W:IsKilled(hall,1))
kill(3493);combat=false;W.frame:OnEvent("PLAYER_REGEN_ENABLED")
assert(W:IsKilled(hall,1))
focus(3,"BOSS")
-- Kill / zone notifications during the same visit cannot reset a completed run.
for _,id in ipairs({3495,3494,3496}) do kill(id) end
kill(3496);world(3065,7001);assert(W:IsKilled(hall,4))

-- All published entrances, including those after a quest pickup, plus a
-- return trip to the same coordinates. Interior travel keeps its own checks.
local guides,firstSteps=0,0
for _,g in pairs(E:GetAllGuides()) do
    if g.kind=="walkthrough" then
        guides=guides+1
        instance,floor=g.instanceId,nil
        local count=0
        for i,s in ipairs(g.steps) do
            if W:ReachedEntrance(g,s,i) then
                count=count+1
                if i==1 then firstSteps=firstSteps+1 end
                assert(s.action=="TRAVEL" and s.optional and s.zoneMapId==g.entrance.zoneMapId)
                instance=nil;assert(not W:ReachedEntrance(g,s,i))
                instance,floor=999999,(g.mapIds or {})[1]
                assert(not W:ReachedEntrance(g,s,i),"wrong instance accepted")
                instance=g.instanceId
                local repeatGuide={kind=g.kind,instanceId=instance,entrance=g.entrance,steps={s,s}}
                assert(not W:ReachedEntrance(repeatGuide,s,2),"later return outdoors was skipped")
            end
        end
        assert(count==1,g.id)
    end
end
assert(guides==28 and firstSteps==9)
local gnom=assert(W:FindFor(90))
local savedInfo=GetInstanceInfo
GetInstanceInfo=nil;instance=90;floor=gnom.mapIds[1]
local matched=0
for i,s in ipairs(gnom.steps) do if W:ReachedEntrance(gnom,s,i) then matched=matched+1 end end
assert(matched==1,"floor fallback failed");GetInstanceInfo=savedInfo

-- Prompt mode leaves the current guide alone until accepted. A manual return
-- to the original route should persist for the remainder of the visit.
local route=assert(E:GetGuide("starter_alliance_elwynn_1_12"))
world(nil,nil)
assert(E:SelectGuide(route.id,2))
local returnIndex=AetherGuideCharDB.guideProgress[route.id]
AetherGuideDB.walkthroughSwitch=false
local offer
E.ShowRouteNotice=function(_,notice) offer=notice end
world(3065,7000)
assert(E:GetActiveGuide()==route and offer)
offer.buttons[2].fn();assert(E:GetActiveGuide()==hall)
assert(W:Return() and E:GetActiveGuide()==route)
assert(AetherGuideCharDB.guideProgress[route.id]==returnIndex)
W:Check();assert(E:GetActiveGuide()==route)
world(nil,nil);world(3065,7000);local stale=offer
world(nil,nil);stale.buttons[2].fn();assert(E:GetActiveGuide()==route)

for _,name in ipairs(E.moduleOrder) do assert(E:LoadModule(name),name) end
local count,steps=0,0
for _,g in pairs(E:GetAllGuides()) do count=count+1;steps=steps+#g.steps end
assert(#E.moduleOrder==33 and count==333 and steps==62255)
print("Passed all 28 entrances, room changes, UI reload, repeat runs, combat entry, prompt and route return")
print("Loaded 33 modules, 333 guides and 62,255 steps")
-- Exercise the package rejection on a single checkout as well.
boot(30500)
