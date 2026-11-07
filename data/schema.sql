-- ========================================================
-- RS JIH Purwokerto - Clinical Decision Support System (CDSS)
-- Schema Database PostgreSQL / Supabase
-- ========================================================

-- 1. Tabel Ruangan Pasien Aktif (Ward Action Board)
CREATE TABLE IF NOT EXISTS patient_rooms (
    id VARCHAR(64) PRIMARY KEY,
    room_number VARCHAR(32) NOT NULL,
    ward_name VARCHAR(64) NOT NULL,
    patient_initials VARCHAR(64) NOT NULL,
    age_gender VARCHAR(32) NOT NULL,
    current_diagnosis TEXT NOT NULL,
    scenario_id VARCHAR(64) NOT NULL,
    risk_level INT NOT NULL CHECK (risk_level BETWEEN 1 AND 4),
    critical_flag TEXT NOT NULL,
    urgent_action_needed TEXT NOT NULL,
    doctor_status VARCHAR(64) NOT NULL,
    independent_action_allowed TEXT NOT NULL,
    time_elapsed_minutes INT DEFAULT 0,
    no_lab VARCHAR(64),
    assigned_nurse VARCHAR(128),
    reported_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Tabel Laporan Nilai Kritis Laboratorium (Format LAB009)
CREATE TABLE IF NOT EXISTS lab_reports (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    rm VARCHAR(32) NOT NULL,
    eps VARCHAR(32),
    patient_name VARCHAR(128) NOT NULL,
    room_number VARCHAR(32) NOT NULL,
    ward_name VARCHAR(64) NOT NULL,
    no_lab VARCHAR(64) NOT NULL,
    layanan VARCHAR(128),
    flag_kritis VARCHAR(8) DEFAULT '**',
    pemeriksaan VARCHAR(64) NOT NULL,
    hasil VARCHAR(32) NOT NULL,
    satuan VARCHAR(32),
    reference_range VARCHAR(64),
    jam_temu VARCHAR(16),
    jam_dilapor VARCHAR(32),
    dilapor_oleh VARCHAR(128),
    nama_perawat VARCHAR(128),
    dokter VARCHAR(128),
    risk_level INT NOT NULL CHECK (risk_level BETWEEN 1 AND 4),
    clinical_note TEXT,
    urgent_action_needed TEXT,
    independent_action_allowed TEXT,
    status VARCHAR(32) DEFAULT 'Terkirim ke Bangsal'
);

-- 3. Tabel Skenario Klinis & Nilai Pustaka
CREATE TABLE IF NOT EXISTS clinical_scenarios (
    id VARCHAR(64) PRIMARY KEY,
    code VARCHAR(32) NOT NULL,
    title VARCHAR(128) NOT NULL,
    category VARCHAR(64) NOT NULL,
    department VARCHAR(64) NOT NULL,
    risk_level INT NOT NULL CHECK (risk_level BETWEEN 1 AND 4),
    critical_lab_trigger TEXT NOT NULL,
    lab_threshold_example TEXT NOT NULL,
    summary TEXT NOT NULL,
    doctor_in_charge VARCHAR(128) NOT NULL,
    approval_date VARCHAR(32),
    document_ref VARCHAR(64) NOT NULL
);

-- 4. Aktifkan Fitur Realtime Supabase (Opsional)
ALTER PUBLICATION supabase_realtime ADD TABLE patient_rooms;
ALTER PUBLICATION supabase_realtime ADD TABLE lab_reports;
