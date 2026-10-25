-- SYNTHETIC invalid values/incomplete fields, all rejected by the client.
GuildLevelTrackerDB = {
    ["characters"] = {
        ["missing"] = { ["name"] = "Incomplete", ["level"] = 5 },
        ["badlevel"] = { ["name"] = "Bad", ["realm"] = "Realm", ["class"] = "DRUID", ["level"] = 999 },
        ["badclass"] = { ["name"] = "Bad", ["realm"] = "Realm", ["class"] = "", ["level"] = 5 },
    },
}
