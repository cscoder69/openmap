--------------------------------------------------------------------------------
-- Questie's icons from the Questie that draws them all on one shared layer (its PRs 8769, 8770, 8772 and
-- 8791, #773), through Questie.API only.
--
-- Until then each icon was a pin of its own on Blizzard's map, placed by a HandlePin Extras.lua wraps. Now
-- OpenMap asks Questie for what the stitched map needs: where each zone lies on the map underneath, how far
-- round it icons show, and the levels they're drawn at. The icons themselves, their list and the module that
-- keeps them are Questie's own: its makers asked that other addons leave them alone (a frame taken by OpenMap
-- could be one Questie was using again elsewhere). So nothing here reads, moves or hooks them, and the own view
-- in a fight and the controller's view, which aren't on Blizzard's map, show none of Questie's icons while
-- Questie.API has nothing for them.
--------------------------------------------------------------------------------

local _, ns = ...
local S = ns.MapStitch
local mod = ns:GetModule("worldmap")

local NEAR = 0.5                -- how far round the map underneath (its widths) icons show (Extras.lua's)
local VIEW_NEAR = 1.5           -- ... and round the view, out to this many times its half-size (Extras.lua's)
local VIEW_BOX = 2              -- but never past this many times the view's size: zoomed in, the whole zone and half
                                --  its width round it was hundreds of Questie's icons off the screen, every one laid
                                --  out again on every frame of a pan or zoom (/openmap bench: "every addon's map pins")
local REBOX = 2                 -- a box this many times wider than VIEW_BOX views (zoomed in since): asked for anew ...
local SETTLE = 0.5              -- ... once the view has held still this many seconds: asked at once, zooming to and fro
                                --  had Questie look at every icon again each time, all in one frame (/openmap bench's
                                --  1x zoom, 26 -> 36 ms). A view leaving the box is asked for at once, as before
local FAR = 2.5                 -- a view this many times the map underneath's width (or height), or more: its own
local OWN = 0.05                --  icons only, and this much of its width round it (zoomed in again: asked anew)
local ICONS_ABOVE = 5           -- OpenMap's icon sets' levels over S.iconLevel, at the most (Extras.lua's)
local QUEST_OVER = 4            -- Questie's quest icons start this many levels over the base, its townsfolk on it
local MOST_LEVEL = 8992         -- the highest base Questie takes

local map                       -- Blizzard's map, once set up
local zones                     -- every map under the world's: { mapID ... }
local placed = {}               -- the maps the zones have been placed on: mapID -> true
local host, box                 -- the map the box is set on, and the box: { x0, y0, x1, y1 }
local level, lowLevel           -- the base levels asked for (quest icons', townsfolk's), or nil
local failed                    -- Questie.API raised an error: left alone till the next reload
local settle = { at = 0 }       -- the last Sync's time (the view moving calls it every frame), and a shrink waiting

local CALLS = { "SetWorldMapZoneTransform", "SetWorldMapViewport", "ClearWorldMapViewport", "SetWorldMapIconBaseFrameLevel" }
local found                     -- Questie.API, once it has them all
local function Api()
	if found then return found end
	local api = type(_G.Questie) == "table" and _G.Questie.API
	if type(api) ~= "table" then return end
	for _, name in ipairs(CALLS) do
		if type(api[name]) ~= "function" then return end
	end
	found = api
	return api
end

-- Questie.API, if it's the Questie with the shared layer: it came with these calls
mod.QuestieApi = Api

local function Ask(fn, ...)
	local ok, done = pcall(fn, ...)
	if not ok then failed = true end
	return ok and done
end

local function Zones()
	if zones then return zones end
	local list = C_Map.GetMapChildrenInfo(S.WORLD, nil, true)
	if type(list) ~= "table" or #list == 0 then return {} end
	zones = {}
	for _, info in ipairs(list) do zones[#zones + 1] = info.mapID end
	return zones
end

-- where each zone lies on map `id`, from the client's own map rectangles: asked once for each map
local function PlaceZones(api, id)
	if placed[id] then return end
	local l, r, t, b = S.Rect(id)
	if not l or r <= l or b <= t then return end
	local list = Zones()
	if #list == 0 then return end
	for _, zone in ipairs(list) do
		local zl, zr, zt, zb = S.Rect(zone)
		if zl and zr > zl and zb > zt then
			Ask(api.SetWorldMapZoneTransform, zone, id, (zl - l) / (r - l), (zt - t) / (b - t), (zr - zl) / (r - l), (zb - zt) / (b - t))
			if failed then return end
		end
	end
	placed[id] = true
end

-- the view on map `id`, `k` times its half-size each way
local function ViewBox(id, k)
	local u, v, hu, hv = mod.PinView()
	if not u then return end
	local x0, y0 = mod.FromWorld(id, u - hu * k, v - hv * k)
	local x1, y1 = mod.FromWorld(id, u + hu * k, v + hv * k)
	if ns.Safe.Finite(x0, y0, x1, y1) then return x0, y0, x1, y1 end
end

local function ClearBox(api)
	if host then Ask(api.ClearWorldMapViewport, host) end
	host, box = nil, nil
end

-- Questie told what the map shows now. Each new box has Questie look at every icon it has, so one is asked for
-- only as the map underneath changes or the view leaves the last one, which has room round it
local function Sync()
	settle.at = GetTime()
	if failed or not map then return end
	local api = Api()
	if not api or api.isReady == false then return end
	if (mod.OwnViewOn and mod.OwnViewOn()) or (mod.PadViewOn and mod.PadViewOn()) then return end
	if not (mod.IsStitched() and S.iconLevel) then
		if host then ClearBox(api) end
		if level then level = nil Ask(api.SetWorldMapIconBaseFrameLevel, nil) end
		return
	end
	-- (its quest icons over every icon of OpenMap's, #92 #393; its townsfolk under them all, over the art: a
	-- second level, Questie's PR 8791. A Questie without it takes the first for both)
	local want = math.min(MOST_LEVEL, math.max((S.artTop or 0) + 1, S.iconLevel + ICONS_ABOVE + 1 - QUEST_OVER))
	local low = math.min(want, (S.artTop or S.iconLevel) + 1)
	if (want ~= level or low ~= lowLevel) and Ask(api.SetWorldMapIconBaseFrameLevel, want, low) then level, lowLevel = want, low end
	local id = map:GetMapID()
	if not id then return end
	if id == S.WORLD then                                    -- (the whole world: Questie's own places are right)
		if host then ClearBox(api) end
		return
	end
	PlaceZones(api, id)
	if failed then return end
	local x0, y0, x1, y1 = ViewBox(id, 1)
	-- (zoomed out till the view is FAR maps wide: the map underneath's own icons only, as on Blizzard's map. Its
	-- neighbours' were every icon round it, 695 in Thousand Needles, the most costly part of a pan or zoom there)
	local far = x0 and not mod.db.abOfficial and (x1 - x0 >= FAR or y1 - y0 >= FAR)
	if host == id and box and far then
		if box.far then return end
	elseif host == id and box and not box.far and (not x0 or (x0 >= box[1] and y0 >= box[2] and x1 <= box[3] and y1 <= box[4])) then
		-- (zoomed in since: a smaller box once the view holds still, settle.Shrink)
		if x0 and not mod.db.abOfficial and box[3] - box[1] > (x1 - x0) * VIEW_BOX * REBOX and not settle.waiting then
			settle.waiting = true
			C_Timer.After(SETTLE, settle.Shrink)
		end
		return
	end
	if host and host ~= id then ClearBox(api) end
	x0, y0, x1, y1 = ViewBox(id, VIEW_NEAR)
	local b = { math.min(-NEAR, x0 or 0), math.min(-NEAR, y0 or 0), math.max(1 + NEAR, x1 or 1), math.max(1 + NEAR, y1 or 1) }
	-- (the map and half its width round it, or the view and half again round it, whichever is more; then no more
	-- than VIEW_BOX views: the same box as before zoomed out, the view and some room to pan zoomed in)
	x0, y0, x1, y1 = ViewBox(id, VIEW_BOX)
	if x0 and not mod.db.abOfficial then b = { math.max(b[1], x0), math.max(b[2], y0), math.min(b[3], x1), math.min(b[4], y1) } end
	if far then b = { -OWN, -OWN, 1 + OWN, 1 + OWN, far = true } end
	if Ask(api.SetWorldMapViewport, id, b[1], b[2], b[3], b[4]) then host, box = id, b end
end
mod.SyncQuestieLayer = Sync
function settle.Shrink()
	local still = GetTime() - settle.at
	if still < SETTLE * 0.9 then C_Timer.After(SETTLE - still, settle.Shrink) return end
	settle.waiting = false
	if box then box = nil Sync() end                         -- (asked for anew, as the view is now)
end

-- Extras.lua's, as it looks for the copies of the pins library
function mod.SetUpQuestieLayer(worldMap)
	local api = Api()
	if not api then return end
	if not map then
		map = worldMap
		map:HookScript("OnShow", function() Sync() C_Timer.After(0, Sync) C_Timer.After(0.5, Sync) end)
		hooksecurefunc(map, "OnMapChanged", Sync)
		tinsert(S.viewHooks, Sync)
		if type(api.RegisterOnReady) == "function" then pcall(api.RegisterOnReady, function() Sync() end) end
	end
	Sync()
end
