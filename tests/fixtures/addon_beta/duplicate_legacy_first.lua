-- SYNTHETIC duplicate identity; differing order must never select a winner.
GuildLevelTrackerDB = {
    ["characters"] = {
        ["legacy"] = { ["name"] = "Druid", ["realm"] = "Test-Realm", ["class"] = "DRUID", ["level"] = 19, ["note"] = "keep legacy" },
        ["Test-Realm-Druid"] = { ["name"] = "Druid", ["realm"] = "Test-Realm", ["class"] = "DRUID", ["level"] = 20, ["note"] = "keep canonical" },
    },
}
