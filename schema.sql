-- =============================================================================
-- AgriMesh Database Schema (SQLite)
-- Note: Enable `PRAGMA foreign_keys = ON;` per connection so ON DELETE CASCADE
--       runs (app.py already does this in db()).
--       Dates are stored as ISO-8601 strings (YYYY-MM-DD).
-- =============================================================================

-- Registered farmer and admin accounts
CREATE TABLE IF NOT EXISTS farmers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    mobile TEXT NOT NULL UNIQUE,                          -- 10-digit mobile number used for login
    village TEXT NOT NULL,
    password_hash TEXT NOT NULL,                          -- Werkzeug salted password hash
    is_admin INTEGER NOT NULL DEFAULT 0,                  -- 0 = farmer, 1 = admin
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP    -- UTC timestamp (YYYY-MM-DD HH:MM:SS)
);

-- Crop records owned by a farmer
CREATE TABLE IF NOT EXISTS crops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    area REAL NOT NULL CHECK (area > 0),                  -- Cultivated area in acres (app also caps at 100000)
    sowing_date TEXT NOT NULL,                            -- ISO date (YYYY-MM-DD)
    harvest_date TEXT NOT NULL,                           -- Expected harvest date (>= sowing_date in app.py)
    status TEXT NOT NULL                                  -- Allowed in app.py: 'Sown', 'Growing', 'Harvested'
);

-- Agricultural resources shared or tracked by a farmer
CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,                               -- Allowed in app.py: Equipment, Seeds, Fertilizer, Water, Labour, Other
    quantity TEXT NOT NULL,                               -- Free-text amount/unit (e.g., "2", "50 kg")
    status TEXT NOT NULL                                  -- Allowed in app.py: 'Available', 'In use', 'Unavailable'
);

-- Resource or supply requests posted by a farmer
CREATE TABLE IF NOT EXISTS requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    quantity TEXT NOT NULL,                               -- Free-text amount/unit
    needed_by TEXT NOT NULL,                              -- ISO date (YYYY-MM-DD)
    status TEXT NOT NULL                                  -- Allowed in app.py: 'Open', 'Fulfilled'
);
