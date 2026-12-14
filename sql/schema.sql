-- Таблицы для хранения данных о странах и воздушных судах.

CREATE TABLE IF NOT EXISTS countries (
    country_id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    south DOUBLE PRECISION NOT NULL,
    north DOUBLE PRECISION NOT NULL,
    west DOUBLE PRECISION NOT NULL,
    east DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS aeroplanes (
    aeroplane_id SERIAL PRIMARY KEY,
    icao24 VARCHAR(16) NOT NULL,
    callsign VARCHAR(20) NOT NULL DEFAULT '',
    country_id INTEGER NOT NULL REFERENCES countries (country_id) ON DELETE CASCADE,
    velocity DOUBLE PRECISION,
    altitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    latitude DOUBLE PRECISION,
    on_ground BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (icao24, country_id)
);

CREATE INDEX IF NOT EXISTS idx_aeroplanes_country_id ON aeroplanes (country_id);
CREATE INDEX IF NOT EXISTS idx_aeroplanes_callsign ON aeroplanes (callsign);
