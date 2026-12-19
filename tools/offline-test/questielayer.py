"""Questie's icons from the Questie that draws them on one shared layer (Map/QuestieLayer.lua, #773): asked for
through Questie.API only, and nothing of Questie's own read, moved or hooked:
python -P tools/offline-test/questielayer.py

Questie's side is a small stand-in with the same calls. To run the same tests against Questie's own code, give
its folder (a checkout of Questie/Questie): QUESTIE_SRC=path python -P tools/offline-test/questielayer.py
"""
import os
from pathlib import Path
import re
import unittest

from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2] / "OpenMap" / "Map"
QUESTIE = os.environ.get("QUESTIE_SRC")

# the game, as far as the files here touch it. The world: zone 1 is 0.4-0.5 across, zone 2 beside it, 0.5-0.6
GAME = r"""
tinsert = table.insert
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
timers = {}
C_Timer = { After = function(_, fn) timers[#timers + 1] = fn end }
clock = 0
function GetTime() return clock end
function debugprofilestop() return clock * 1000 end
function Settle() clock = clock + 1 NextFrame() NextFrame() end
function NextFrame() local now = timers timers = {} for _, fn in ipairs(now) do fn() end end
function hooksecurefunc(t, name, fn)
	local orig = t[name]
	t[name] = function(...) local a = orig(...) fn(...) return a end
end
function InCombatLockdown() return fight end
function Frame(parent)
	local f = { parent = parent, shown = true, level = 1, scale = 1, strata = "MEDIUM", scripts = {}, w = 800, h = 600 }
	function f:GetParent() return self.parent end
	function f:SetParent(p) self.parent = p end
	function f:Show() self.shown = true end
	function f:Hide() self.shown = false end
	function f:IsShown() return self.shown end
	function f:SetScale(s) self.scale = s end
	function f:GetScale() return self.scale end
	function f:GetEffectiveScale() return 1 end
	function f:GetFrameLevel() return self.level end
	function f:SetFrameLevel(l) if not self.fixed then self.level = l end end
	function f:SetFixedFrameLevel(on) self.fixed = on end
	function f:HasFixedFrameLevel() return self.fixed or false end
	function f:GetFrameStrata() return self.strata end
	function f:SetFrameStrata(s) self.strata = s end
	function f:ClearAllPoints() self.point = nil end
	function f:SetPoint(...) self.point = { ... } end
	function f:SetAllPoints() end
	function f:GetWidth() return self.w end
	function f:GetHeight() return self.h end
	function f:GetSize() return self.w, self.h end
	function f:SetSize(w, h) self.w, self.h = w, h end
	function f:SetAlpha() end
	function f:GetChildren() end
	function f:IsMouseOver() return false end
	function f:EnableMouse() end
	function f:EnableMouseWheel() end
	function f:SetClipsChildren() end
	function f:RegisterEvent() end
	function f:UnregisterAllEvents() end
	function f:SetScript(k, fn) self.scripts[k] = fn end
	function f:HookScript(k, fn) local was = self.scripts[k] self.scripts[k] = function(...) if was then was(...) end fn(...) end end
	return f
end
CreateFrame = function(_, _, parent) return Frame(parent) end
UIParent = Frame()
Enum = { UIMapType = { World = 1, Continent = 2, Zone = 3, Dungeon = 4, Micro = 5 } }
C_Map = { GetMapChildrenInfo = function() return { { mapID = 1 }, { mapID = 2 }, { mapID = 3 } } end }
RECT = { [947] = { 0, 1, 0, 1 }, [1] = { 0.4, 0.5, 0.4, 0.5 }, [2] = { 0.5, 0.6, 0.4, 0.5 } }   -- (3: not in the world)

mapID = 1
sc = Frame()
sc.Child = Frame(sc)
sc.zoomLevels = {}
function sc:GetCanvasScale() return 1 end
function sc:GetCurrentScrollX() return 0.5 end
function sc:GetCurrentScrollY() return 0.5 end
map = Frame()
map.ScrollContainer, map.pinPools, map.providers = sc, {}, {}
function map:GetMapID() return mapID end
function map:GetCanvas() return sc.Child end
function map:GetCanvasScale() return 1 end
function map:GetCanvasZoomPercent() return 0 end
function map:GetGlobalPinScale() return 1 end
function map:AddDataProvider(p) self.providers[#self.providers + 1] = p end
function map:OnMapChanged() for _, p in ipairs(self.providers) do p:OnMapChanged() end end
function map:AcquirePin(template)
	acquired = (acquired or 0) + 1
	local pin = Frame(sc.Child)
	for k, v in pairs(lib.worldmapProviderPin) do pin[k] = v end
	function pin:GetMap() return map end
	self.layer = pin
	pin:OnAcquired()
	return pin
end
function map:EnumeratePinsByTemplate(t) return pairs(t == lib.worldmapPinTemplate and self.layer and { [self.layer] = true } or {}) end
function GoTo(id) mapID = id map:OnMapChanged() NextFrame() end
WorldMapFrame = map

S = { WORLD = 947, artTop = 2083, iconLevel = 2091, viewHooks = {}, IsBuilt = function() return true end }
function S.Rect(id) local r = RECT[id] if r then return r[1], r[2], r[3], r[4] end end
art, icons = Frame(sc.Child), Frame(sc.Child)
function S.Roots() return art, icons end
function S.Rehost() end
stitched, view = true, { 0.45, 0.45, 0.05, 0.05 }
mod = { own = { on = false }, db = {}, char = {} }
function mod.IsStitched() return stitched end
function mod.PinView() return view[1], view[2], view[3], view[4] end
function mod.FromWorld(id, u, v) local r = RECT[id] return (u - r[1]) / (r[2] - r[1]), (v - r[3]) / (r[4] - r[3]) end
function mod.OwnInput()
	return { View = function() return 0.45, 0.45, 8 end, PerPx = function() return 1e-4, 1e-4 end,
		CursorOffset = function() return 0, 0 end }
end
ns = { MapStitch = S, GetModule = function() return mod end, Safe = { Finite = function(...)
	for i = 1, select("#", ...) do local n = select(i, ...) if type(n) ~= "number" or n ~= n then return false end end return true end } }
function Look(u, v, hu, hv) view = { u, v, hu, hv } for _, fn in ipairs(S.viewHooks) do fn(u, v, hu, hv, 8) end NextFrame() end
"""

# Questie, as far as OpenMap asks it
STAND_IN = r"""
Questie = { API = { isReady = true }, db = { profile = {} } }
lib = { worldmapPinTemplate = "Questie-WorldMapLayer", worldmapProviderPin = {}, worldmapProvider = { forceUpdate = false } }
local list, on, rects, boxes, layer, last = {}, {}, {}, {}, nil, nil
local provider = lib.worldmapProvider
function lib.worldmapProviderPin:OnAcquired() layer = self end
local function Release(icon) on[icon] = nil icon:Hide() icon:ClearAllPoints() icon:SetParent(UIParent) icon:SetScale(1) end
local function Update(icon, d)
	local of = rects[mapID] and rects[mapID][d.uiMapID]
	local x, y
	if of then x, y = of[1] + d.mapX * of[3], of[2] + d.mapY * of[4] elseif d.uiMapID == mapID then x, y = d.mapX, d.mapY
	elseif mapID == 947 and RECT[d.uiMapID] then   -- (the world's own map: where the zone lies on it, as HBD has it)
		local r = RECT[d.uiMapID] x, y = r[1] + d.mapX * (r[2] - r[1]), r[3] + d.mapY * (r[4] - r[3]) end
	local b = boxes[mapID] or { 0, 0, 1, 1 }
	if not (x and x >= b[1] and x <= b[3] and y >= b[2] and y <= b[4]) then if on[icon] then Release(icon) end return end
	if not layer then map:AcquirePin() end
	d.layerX, d.layerY = x, y
	if on[icon] then return end
	on[icon] = layer
	icon:SetParent(layer) icon:SetScale(1.1) icon:SetPoint("CENTER", layer, "TOPLEFT", x, -y) icon:Show()
end
local function Soon() C_Timer.After(0, function() scans = (scans or 0) + 1 for icon, d in pairs(list) do Update(icon, d) end end) end
function provider:RefreshAllData()
	if last == mapID and not self.forceUpdate then return end
	for icon, d in pairs(list) do Update(icon, d) end
	last, self.forceUpdate = mapID, false
end
provider.OnMapChanged = function(self) self:RefreshAllData() end
function provider:RemovePinByIcon(icon) if on[icon] then Release(icon) end end
function provider:RemoveAllData() for icon in pairs(on) do Release(icon) end self.forceUpdate = true end
function lib.EnumerateWorldMapIcons() return pairs(on) end
function lib.EnumerateRegisteredWorldMapIcons() return pairs(list) end
function lib:AddWorldMapIconMap(_, icon, id, x, y, flag)
	list[icon] = { uiMapID = id, mapX = x, mapY = y, worldMapShowFlag = flag or 0 }
	Update(icon, list[icon])
end
function Questie.API.SetWorldMapZoneTransform(from, to, l, t, w, h) rects[to] = rects[to] or {} rects[to][from] = { l, t, w, h } Soon() return true end
function Questie.API.SetWorldMapViewport(id, a, b, c, d) boxes[id] = { a, b, c, d } Soon() return true end
function Questie.API.ClearWorldMapViewport(id) local was = boxes[id] boxes[id] = nil Soon() return was ~= nil end
map:AddDataProvider(provider)
"""

# Questie's own files: the modules they import, as far as they call them
OWN = r"""
Questie = { API = { isReady = true }, db = { profile = {} } }
local modules = {}
QuestieLoader = { _modules = modules }
function QuestieLoader:ImportModule(n) modules[n] = modules[n] or { private = {} } return modules[n] end
QuestieLoader.CreateModule = QuestieLoader.ImportModule
local HBD = QuestieLoader:ImportModule("HBD")
HBD.mapData = { [1] = { mapType = 3 }, [2] = { mapType = 3 } }
function HBD.RegisterCallback() end
function HBD:GetWorldCoordinatesFromZone(x, y, id) local r = RECT[id] return r[1] + x * 0.1, r[3] + y * 0.1, 0 end
function HBD:GetZoneCoordinatesFromWorldInstance(x, y, _, id) local r = RECT[id] return (x - r[1]) / 0.1, (y - r[3]) / 0.1 end
function HBD:GetAzerothWorldMapCoordinatesFromWorld() return 0.5, 0.5 end
QuestieLoader:ImportModule("TaintWatch").Note = function() end
QuestieLoader:ImportModule("QuestieMap").utils = { MAX_ICON_BASE_FRAME_LEVEL = 8992 }
function CreateFromMixins(m) local t = {} for k, v in pairs(m) do t[k] = v end return t end
MapCanvasDataProviderMixin = { GetMap = function() return map end, OnMapChanged = function(self) self:RefreshAllData() end }
MapCanvasPinMixin = {}
function CreateFramePool() return {} end
Minimap = Frame()
function Minimap:GetZoom() return 0 end
function GetCVar() return "0" end
WOW_PROJECT_ID = 99
"""

LEVELS = r"""
levels = {}
local set = function(l, low) levels[#levels + 1] = l or "none" lowLevel = low return true end
"""


EXTRAS = (ROOT / "Extras.lua").read_text(encoding="utf-8")
QUESTIE_MODULE = re.search(r"\nlocal function QuestieModule\(\).*?\nend\n", EXTRAS, re.S).group(0)


class Layer(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(GAME)
        if QUESTIE:
            self.lua.execute(OWN)
            self.run_file(Path(QUESTIE) / "Libs/HereBeDragons/HereBeDragons-Pins-2.0.lua", "'Questie'")
            self.lua.execute("lib = QuestieLoader:ImportModule('HBDPins')"
                             " lib.worldmapProviderPin.UseFrameLevelType = function() end"
                             " lib.worldmapProviderPin.SetScalingLimits = function() end")
            self.run_file(Path(QUESTIE) / "Public/WorldMapIcons.lua", "'Questie'")
            self.lua.execute(LEVELS + "QuestieLoader:ImportModule('QuestieMap').SetWorldMapIconBaseFrameLevel = set")
        else:
            self.lua.execute(STAND_IN + LEVELS + "Questie.API.SetWorldMapIconBaseFrameLevel = set")
        self.run_file(ROOT / "QuestieLayer.lua", "'OpenMap', ns")
        self.run_file(ROOT / "OwnView.lua", "'OpenMap', ns")
        self.lua.execute("""
            mod:SetupOwnView(map)
            mod.QUESTIE_MODULE = "Questie's HBDPins"
            QuestieLoader = QuestieLoader or { _modules = { HBDPins = lib } }
        """ + QUESTIE_MODULE + """
            mod.QuestieModule = QuestieModule
            local function Icon(id, x, y)
                local icon = Frame(UIParent)
                icon:Hide() icon.level, icon.fixed = 2097, true
                icon.UiMapID, icon.x, icon.y = id, x * 100, y * 100
                lib:AddWorldMapIconMap("Questie", icon, id, x, y, 3)
                return icon
            end
            here, next_, far = Icon(1, 0.5, 0.5), Icon(2, 0.2, 0.5), Icon(2, 0.9, 0.5)
            function On(icon) return icon.parent == map.layer and icon.shown end
        """)

    def run_file(self, path, args):
        self.lua.execute("local f = assert(loadstring(..., '%s')) f(%s)" % (Path(path).name, args), Path(path).read_text(encoding="utf-8"))

    def set_up(self):
        self.lua.execute("mod.SetUpQuestieLayer(map) NextFrame()")

    def check(self, code, msg=None):
        self.assertTrue(self.lua.eval(code), msg or code)

    def test_the_next_zones_icons_show_where_they_are(self):
        self.lua.execute("GoTo(1)")
        self.check("not On(next_)")                         # (Questie alone: this zone's own map only)
        self.set_up()
        self.check("On(here) and On(next_)")
        self.lua.execute("for icon, d in lib.EnumerateRegisteredWorldMapIcons() do if icon == next_ then nextX = d.layerX end end")
        x = self.lua.eval("nextX")
        self.assertAlmostEqual(x, 1.2)                      # (a fifth into the zone to the right)
        self.check("not On(far)", "1.9 widths over: past the half width kept round the map")

    def test_looked_at_again_only_as_the_view_leaves_the_box(self):
        self.lua.execute("calls = 0 local f = Questie.API.SetWorldMapViewport"
                         " Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end")
        self.set_up()
        self.lua.execute("calls = 0 for i = 1, 20 do Look(0.45 + i * 0.002, 0.45, 0.05, 0.05) end")
        self.assertEqual(self.lua.eval("calls"), 0, "a pan inside the box asked Questie again")
        self.lua.execute("Look(0.5, 0.45, 0.1, 0.1)")       # (zoomed out: the next zone's far side in view)
        self.assertEqual(self.lua.eval("calls"), 1)
        self.check("On(far)")

    def test_zoomed_in_only_the_icons_round_the_view(self):
        self.lua.execute("GoTo(1)")
        self.set_up()
        self.check("On(here) and On(next_)")                # (the whole zone in view: as before)
        self.lua.execute("Look(0.45, 0.45, 0.002, 0.002)")  # (zoomed in on its middle: 25x)
        self.check("On(next_)", "zooming still: the box as it was")
        self.lua.execute("Settle()")
        self.check("On(here)")
        self.check("not On(next_)", "the next zone's icon, 0.7 widths off a view of 0.04, still laid out")
        self.lua.execute("Look(0.4995, 0.45, 0.002, 0.002)")   # (panned to the zone's edge: the next one's near)
        self.lua.execute("Look(0.5195, 0.45, 0.002, 0.002)")   # (... and onto it)
        self.check("On(next_)")
        self.check("not On(here)")

    def test_zooming_in_asks_once_held_still(self):
        self.lua.execute("calls = 0 local f = Questie.API.SetWorldMapViewport"
                         " Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end")
        self.set_up()
        self.lua.execute("calls = 0 for i = 1, 40 do Look(0.45, 0.45, 0.05 * 0.9 ^ i, 0.05 * 0.9 ^ i) end")
        self.assertEqual(self.lua.eval("calls"), 0, "asked while zooming in, the view still in the box")
        self.lua.execute("Settle()")
        self.assertEqual(self.lua.eval("calls"), 1, "held still, zoomed in 70x: one smaller box")
        self.lua.execute("Settle() Settle()")
        self.assertEqual(self.lua.eval("calls"), 1)

    def test_zooming_to_and_fro_near_the_zone_asks_nothing(self):
        self.lua.execute("calls = 0 local f = Questie.API.SetWorldMapViewport"
                         " Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end")
        self.set_up()
        self.lua.execute("calls = 0 for k = 1, 5 do for i = 0, 8 do local h = 0.05 / (1 + i * 0.19) Look(0.45, 0.45, h, h) end"
                         " for i = 8, 0, -1 do local h = 0.05 / (1 + i * 0.19) Look(0.45, 0.45, h, h) end end")
        self.assertEqual(self.lua.eval("calls"), 0, "zooming between the whole zone and 2.5x of it asked Questie again")

    def test_zoomed_far_out_only_the_zones_own_icons(self):
        self.lua.execute("calls = 0 local f = Questie.API.SetWorldMapViewport"
                         " Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end")
        self.lua.execute("GoTo(1)")
        self.set_up()
        self.check("On(here) and On(next_)")                # (the whole zone in view: its neighbours' icons too)
        self.lua.execute("Look(0.45, 0.45, 0.15, 0.15)")    # (zoomed out: 3 zones wide)
        self.check("On(here)")
        self.check("not On(next_)", "zoomed far out, the next zone's icons still laid out")
        self.lua.execute("calls = 0 for i = 1, 20 do Look(0.45 + i * 0.01, 0.45, 0.15 + i * 0.01, 0.15 + i * 0.01) end")
        self.assertEqual(self.lua.eval("calls"), 0, "panning and zooming far out asked Questie again")
        self.lua.execute("Look(0.45, 0.45, 0.05, 0.05)")    # (back to the whole zone)
        self.check("On(here) and On(next_)", "zoomed in again, the next zone's icons not back")

    def test_zooming_to_and_fro_over_the_far_line_asks_once(self):
        self.lua.execute("calls = 0 local f = Questie.API.SetWorldMapViewport"
                         " Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end")
        self.lua.execute("GoTo(1)")
        self.set_up()
        self.lua.execute("Look(0.45, 0.45, 0.15, 0.15)")    # (far out: 3 zones wide)
        self.lua.execute("calls = 0 for i = 1, 10 do Look(0.45, 0.45, 0.12, 0.12) Look(0.45, 0.45, 0.13, 0.13) end")
        self.assertEqual(self.lua.eval("calls"), 0, "zooming to and fro over the far line asked Questie each time")
        self.check("not On(next_)")
        self.lua.execute("Look(0.45, 0.45, 0.05, 0.05)")    # (well in: the icons round it again)
        self.check("On(here) and On(next_)", "zoomed in past the line back, the next zone's icons not back")

    def test_the_worlds_map_zoomed_out_only_your_zones_icons(self):
        if QUESTIE:
            self.skipTest("the stand-in's world projection")
        self.lua.execute("""
            player = 1
            C_Map.GetBestMapForUnit = function() return player end
            C_Map.GetMapInfo = function(id) return { mapType = (id == 1 or id == 2) and 3 or 2, parentMapID = 947 } end
            ns.Safe.Value = function(v) return v end
            calls = 0 local f = Questie.API.SetWorldMapViewport
            Questie.API.SetWorldMapViewport = function(...) calls = calls + 1 return f(...) end
        """)
        self.lua.execute("GoTo(947) Look(0.5, 0.5, 0.5, 0.5)")
        self.set_up()
        self.check("On(here)")
        self.check("not On(next_)", "the whole world in view: a zone you're not in laid out")
        self.lua.execute("calls = 0 for i = 1, 10 do Look(0.5 + i * 0.01, 0.5, 0.5 - i * 0.01, 0.5 - i * 0.01) end")
        self.assertEqual(self.lua.eval("calls"), 0, "panning and zooming far out on the world's map asked Questie again")
        self.lua.execute("Look(0.49, 0.45, 0.03, 0.03)")    # (zoomed in where the two zones meet)
        self.check("On(here) and On(next_)", "zoomed in: the icons round the view")

    def test_quest_icons_over_openmaps(self):
        self.set_up()
        level = self.lua.eval("levels[#levels]")
        self.assertEqual(level + 4, 2091 + 5 + 1)           # (Questie's quest icons: 4 over the base, #393)
        if self.lua.eval("lowLevel"):                       # (nil: a Questie from before its PR 8791)
            low = self.lua.eval("lowLevel")
            self.assertGreater(low, 2083)                   # its townsfolk: over the art ...
            self.assertLess(low + 3, 2091)                  # ... and under OpenMap's icons, all four levels of them
        else:
            self.assertTrue(QUESTIE, "the townsfolk's own level never asked for")

    def test_the_games_own_map_as_questie_has_it(self):
        self.set_up()
        self.lua.execute("stitched = false GoTo(1)")
        self.assertEqual(self.lua.eval("levels[#levels]"), "none")
        self.check("On(here) and not On(next_)")

    def test_not_ready_yet_then_asked_again(self):
        self.lua.execute("Questie.API.isReady = false")
        self.set_up()
        self.check("#levels == 0")
        self.lua.execute("Questie.API.isReady = true Look(0.45, 0.45, 0.05, 0.05)")
        self.check("On(next_)")

    def test_an_error_from_questie_stops_the_asking(self):
        self.lua.execute("tries = 0 Questie.API.SetWorldMapViewport = function() tries = tries + 1 error('changed') end")
        self.set_up()
        self.lua.execute("for i = 1, 5 do Look(0.3, 0.3, 0.2, 0.2) end")
        self.assertEqual(self.lua.eval("tries"), 1)

    def test_nothing_of_questies_own_touched(self):
        """its icons, their list and its module left alone, in a fight too (its makers' wish, #773)"""
        self.lua.execute("""
            touched = {}
            before = {}
            for _, t in ipairs({ lib, lib.worldmapProvider }) do
                for k, v in pairs(t) do if type(v) == "function" then before[#before + 1] = { t, k, v } end end
            end
        """)
        self.set_up()
        self.lua.execute("for _, b in ipairs(before) do if b[1][b[2]] ~= b[3] then touched[#touched + 1] = b[2] end end")
        self.assertEqual(self.lua.eval("table.concat(touched, ' ')"), "", "a function of Questie's replaced")
        self.lua.execute("""
            for _, name in ipairs({ "EnumerateWorldMapIcons", "EnumerateRegisteredWorldMapIcons" }) do
                local was = lib[name]
                lib[name] = function(...) touched[#touched + 1] = name return was(...) end
            end
            for _, name in ipairs({ "RemovePinByIcon", "RemoveAllData", "RefreshAllData" }) do
                local was = lib.worldmapProvider[name]
                lib.worldmapProvider[name] = function(...) touched[#touched + 1] = name return was(...) end
            end
            for _, icon in ipairs({ here, next_, far }) do
                for _, name in ipairs({ "SetParent", "Hide", "Show", "SetPoint", "SetFrameLevel", "SetFrameStrata", "SetScale" }) do
                    icon[name] = function() touched[#touched + 1] = "icon:" .. name end
                end
            end
            fight = true
            assert(mod.OwnViewStart())
            mod.OwnScanIcons() mod.OwnPlaceIcons() NextFrame()
            fight = false
            mod.OwnViewStop(false)
        """)
        self.assertEqual(self.lua.eval("table.concat(touched, ' ')"), "")
        self.check("On(here) and On(next_)")

    def test_an_older_questie_as_before(self):
        self.lua.execute("Questie.API.SetWorldMapViewport = nil")    # (none of the map calls, or not all)
        self.check("mod.QuestieApi() == nil and mod.QuestieModule() == lib")
        self.lua.execute("mod.SetUpQuestieLayer(map) NextFrame()")
        self.check("#levels == 0")

    def test_the_new_one_not_taken_for_a_library_to_take_over(self):
        self.check("mod.QuestieModule() == nil")
        self.check("next(mod.OwnPinLibs()) == nil")


class Reused(unittest.TestCase):
    """An older Questie's icon let go since the last look at the list, its frame the minimap's now: not taken"""

    def test_controller_view(self):
        src = (ROOT / "PadView.lua").read_text(encoding="utf-8")
        fn = re.search(r"\nfunction PlaceQuestie\(\).*?\nend\n", src, re.S).group(0)
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute(GAME + """
            questieLayer, view, questieShown = Frame(), Frame(), {}
            zoom, u, v, QUESTIE_FROM, SHOW_CONTINENT = 8, 0.5, 0.5, 3, 2
            S.Size = function() return 1000, 1000 end
            function FitPx() return 1 end
            kept, gone, minimap = Frame(UIParent), Frame(UIParent), Frame()
            local pins = { [kept] = {}, [gone] = {} }
            questieAt = { [kept] = { 0.5, 0.5, true, 0, pins }, [gone] = { 0.5, 0.5, true, 0, pins } }
            pins[gone] = nil
            gone:SetParent(minimap)
        """ + fn + "\nPlaceQuestie()")
        self.assertTrue(lua.eval("kept.parent == questieLayer and gone.parent == minimap and gone.shown"))


if __name__ == "__main__":
    unittest.main()
