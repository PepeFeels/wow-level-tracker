-- Synthetic event tests only; not evidence of the target game's Lua/API version.
local scenario = arg[2] or "normal"
local frame = { events = {} }
function frame:RegisterEvent(event)
    if scenario == "health" and event == "PLAYER_LEVEL_UP" then
        error("synthetic registration failure")
    end
    self.events[event] = true
end
function frame:SetScript(name, fn) self[name] = fn end
function CreateFrame() return frame end
local messages = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, message)
    messages[#messages + 1] = message
end }
SlashCmdList = {}
local name, realm, class, level = "Druid", "Test-Realm", "DRUID", 19
function UnitName() return name end
function GetRealmName() return realm end
function UnitClass() return "Localized class", class end
function UnitLevel() return level end
if scenario == "duplicate" then dofile(arg[3]) end
dofile(arg[1])
local function event(kind, argument) frame.OnEvent(frame, kind, argument) end
local function statusContains(text)
    SlashCmdList.WLT("status")
    for _, message in ipairs(messages) do
        if string.find(message, text, 1, true) then return true end
    end
    return false
end

if scenario == "legacy" then
    local extra = { nested = true }
    local record = { name=name, realm=realm, class=class, level=19, xp=123, extra=extra }
    local other = { name="Other", realm=realm, class="MAGE", level=5 }
    GuildLevelTrackerDB = { characters = { Druid=record, Other=other }, note="retained" }
    level = 20
    event("PLAYER_ENTERING_WORLD")
    assert(GuildLevelTrackerDB.characters.Druid == record and record.level == 20)
    assert(record.xp == 123 and record.extra == extra and extra.nested)
    assert(GuildLevelTrackerDB.characters.Other == other and other.level == 5)
    assert(GuildLevelTrackerDB.characters["Test-Realm-Druid"] == nil)
    assert(GuildLevelTrackerDB.note == "retained")
elseif scenario == "duplicate" then
    local chars = GuildLevelTrackerDB.characters
    local first, second = chars.legacy, chars["Test-Realm-Druid"]
    local firstLevel, secondLevel = first.level, second.level
    level = 21
    event("PLAYER_LOGIN")
    assert(chars.legacy == first and chars["Test-Realm-Druid"] == second)
    assert(first.level == firstLevel and second.level == secondLevel)
    assert(first.note == "keep legacy" and second.note == "keep canonical")
    assert(statusContains("multiple records"))
    assert(first.level == firstLevel and second.level == secondLevel)
elseif scenario == "historical" then
    for _, invalid in ipairs({ {}, {value="19"}, {value=false}, {value=0},
                                {value=61}, {value=19.5}, {value=math.huge} }) do
        local record = { name=name, realm=realm, class=class, level=invalid.value, note="keep" }
        GuildLevelTrackerDB = { characters = { Druid=record } }
        level = 20
        event("PLAYER_LOGIN")
        assert(record.level == invalid.value and record.note == "keep")
        assert(GuildLevelTrackerDB.characters.Druid == record)
        messages = {}
        assert(statusContains("Incompatible stored level"))
    end
    local record = { name=name, realm=realm, class=class, level=19, note="keep" }
    GuildLevelTrackerDB = { characters = { Druid=record } }
    event("PLAYER_LEVEL_UP", 20)
    assert(record.level == 20)
    level = 19
    event("PLAYER_LOGIN")
    assert(record.level == 20)
elseif scenario == "health" then
    event("PLAYER_LOGIN")
    assert(statusContains("level 19"))
    messages = {}
    assert(statusContains("Unavailable events: PLAYER_LEVEL_UP"))
    messages = {}
    assert(statusContains("Unavailable events: PLAYER_LEVEL_UP"))
    UnitName = nil
    messages = {}
    assert(statusContains("API health: Unavailable: UnitName"))
    messages = {}
    assert(statusContains("Last successful snapshot: Druid"))
elseif scenario == "malformed" then
    for _, root in ipairs({ "malformed", {characters="malformed"} }) do
        GuildLevelTrackerDB = root
        event("PLAYER_LOGIN")
        assert(GuildLevelTrackerDB == root)
    end
    local occupied = { name="Other", realm=realm, class=class, level=5, note="keep" }
    GuildLevelTrackerDB = { characters = { ["Test-Realm-Druid"]=occupied } }
    event("PLAYER_LOGIN")
    assert(GuildLevelTrackerDB.characters["Test-Realm-Druid"] == occupied)
    assert(occupied.name == "Other" and occupied.note == "keep")
    GuildLevelTrackerDB = nil
    name = nil
    event("PLAYER_LOGIN")
    assert(GuildLevelTrackerDB == nil)
else
    assert(frame.events.PLAYER_LOGIN and frame.events.PLAYER_ENTERING_WORLD)
    assert(frame.events.PLAYER_LEVEL_UP and frame.events.ADDON_LOADED)
    event("ADDON_LOADED", "Unrelated")
    assert(GuildLevelTrackerDB == nil)
    event("PLAYER_LOGIN")
    assert(GuildLevelTrackerDB.characters["Test-Realm-Druid"].level == 19)
    event("PLAYER_LEVEL_UP", 20)
    assert(GuildLevelTrackerDB.characters["Test-Realm-Druid"].level == 20)
    level = 20
    event("PLAYER_ENTERING_WORLD")
    name, realm, class, level = "Éowyn", "Rêalm", "HUNTER", 8
    event("PLAYER_LOGIN")
    assert(GuildLevelTrackerDB.characters["Test-Realm-Druid"].level == 20)
    assert(GuildLevelTrackerDB.characters["Rêalm-Éowyn"].level == 8)
    SlashCmdList.WLT("help")
    local saved = GuildLevelTrackerDB
    level = 999
    event("PLAYER_LEVEL_UP", 999)
    assert(saved.characters["Rêalm-Éowyn"].level == 8)
    UnitName = nil
    event("PLAYER_LOGIN")
    assert(GuildLevelTrackerDB == saved)
    print("GuildLevelTrackerDB = { [\"characters\"] = {")
    for _, key in ipairs({ "Test-Realm-Druid", "Rêalm-Éowyn" }) do
        local char = saved.characters[key]
        print(string.format('[%q] = { ["name"] = %q, ["realm"] = %q, ["class"] = %q, ["level"] = %d },',
            key, char.name, char.realm, char.class, char.level))
    end
    print("} }")
end
