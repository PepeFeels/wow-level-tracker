-- Candidate APIs/events only; WoW Forever Lua/build compatibility is unverified.
local VERSION = "0.1.0-beta"
local lastSnapshot = "No successful capture."
local captureProblem = "Waiting for character data."
local apiHealth = "Not checked."
local eventHealth = "Not initialized."

local function say(message)
    if DEFAULT_CHAT_FRAME and type(DEFAULT_CHAT_FRAME.AddMessage) == "function" then
        DEFAULT_CHAT_FRAME:AddMessage("WLT " .. VERSION .. ": " .. message)
    end
end

local function validText(value, maximum)
    return type(value) == "string" and #value > 0 and #value <= (maximum or 80)
        and not string.find(value, '[%c{}"\\|]')
end

local function validLevel(value)
    return type(value) == "number" and value >= 1 and value <= 60
        and value == math.floor(value)
end

local function database()
    if GuildLevelTrackerDB == nil then
        GuildLevelTrackerDB = { characters = {} }
    end
    if type(GuildLevelTrackerDB) ~= "table" then
        return nil, "SavedVariables root is malformed; existing data left untouched."
    end
    if GuildLevelTrackerDB.characters == nil then
        GuildLevelTrackerDB.characters = {}
    end
    if type(GuildLevelTrackerDB.characters) ~= "table" then
        return nil, "Character table is malformed; existing data left untouched."
    end
    return GuildLevelTrackerDB
end

local function capture(levelHint)
    local missing = {}
    for _, api in ipairs({ "UnitName", "GetRealmName", "UnitClass", "UnitLevel" }) do
        if type(_G[api]) ~= "function" then
            missing[#missing + 1] = api
        end
    end
    if #missing > 0 then
        apiHealth = "Unavailable: " .. table.concat(missing, ", ")
        captureProblem = "Required character API unavailable; nothing saved."
        return false
    end
    local ok, name, realm, class, level = pcall(function()
        local _, classToken = UnitClass("player")
        return UnitName("player"), GetRealmName(), classToken,
            levelHint or UnitLevel("player")
    end)
    if not ok then
        apiHealth = "Character API call failed."
        captureProblem = "Character API error; existing data left untouched."
        return false
    end
    apiHealth = "Candidate APIs callable; game compatibility unverified."
    if not validText(name) or not validText(realm) or not validText(class)
        or not validLevel(level) then
        captureProblem = "Character data unavailable or unsupported; nothing saved."
        return false
    end
    local db, problem = database()
    if not db then
        captureProblem = problem
        return false
    end
    local record, storageKey, matches = nil, nil, 0
    for key, value in pairs(db.characters) do
        if type(value) == "table" and value.name == name and value.realm == realm then
            matches = matches + 1
            record, storageKey = value, key
        end
    end
    if matches > 1 then
        captureProblem = "Incompatible SavedVariables: multiple records match this name/realm; "
            .. "all preserved. Back up and resolve conflicts; see README-BETA.md."
        return false
    end
    if matches == 1 then
        if not validText(storageKey, 161) then
            captureProblem = "Incompatible storage key; existing record preserved."
            return false
        end
        if not validLevel(record.level) then
            captureProblem = "Incompatible stored level (expected integer 1-60); "
                .. "record preserved. Back up and review it; see README-BETA.md."
            return false
        end
        if record.level > level then
            captureProblem = "Lower level ignored; existing snapshot preserved."
            return false
        end
    else
        storageKey = realm .. "-" .. name
        if db.characters[storageKey] ~= nil then
            captureProblem = "Incompatible occupied storage key; existing data preserved."
            return false
        end
        record = {}
        db.characters[storageKey] = record
    end
    -- Update the four managed fields in place; retain key, extras and other records.
    record.name, record.realm, record.class, record.level = name, realm, class, level
    lastSnapshot = name .. " @ " .. realm .. ", " .. class .. ", level " .. level
    captureProblem = nil
    return true
end

local function slash(message)
    message = string.lower(string.match(message or "", "^%s*(.-)%s*$"))
    if message == "status" then
        capture()
        say("Last successful snapshot: " .. lastSnapshot)
        say("Capture: " .. (captureProblem or "OK; disk persistence timing unverified."))
        say("Automatic updates: " .. eventHealth)
        say("API health: " .. apiHealth)
    else
        say("/wlt status - refresh and show snapshot plus update health; /wlt help - help.")
        say("No Discord login, tokens, upload or game-ownership verification.")
    end
end

if type(SlashCmdList) == "table" then
    SLASH_WLT1 = "/wlt"
    SlashCmdList.WLT = slash
end

if type(CreateFrame) == "function" then
    local ok, frame = pcall(CreateFrame, "Frame")
    if ok and frame and type(frame.SetScript) == "function"
        and type(frame.RegisterEvent) == "function" then
        local handlerOK = pcall(frame.SetScript, frame, "OnEvent", function(_, event, argument)
            if event == "ADDON_LOADED" then
                if argument == "GuildLevelTracker" then capture() end
            elseif event == "PLAYER_LOGIN" or event == "PLAYER_ENTERING_WORLD" then
                capture()
            elseif event == "PLAYER_LEVEL_UP" then
                capture(tonumber(argument))
            end
        end)
        if handlerOK then
            local failed = {}
            for _, event in ipairs({
                "ADDON_LOADED", "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD", "PLAYER_LEVEL_UP",
            }) do
                local registered, result = pcall(frame.RegisterEvent, frame, event)
                if not registered or result == false then
                    failed[#failed + 1] = event
                end
            end
            if #failed > 0 then
                eventHealth = "Unavailable events: " .. table.concat(failed, ", ")
            else
                eventHealth = "Candidate events registered; game compatibility unverified."
            end
        else
            eventHealth = "Event handler setup failed; automatic updates unavailable."
        end
    else
        eventHealth = "Event frame unavailable; automatic updates unavailable."
    end
else
    eventHealth = "CreateFrame unavailable; automatic updates unavailable."
end
