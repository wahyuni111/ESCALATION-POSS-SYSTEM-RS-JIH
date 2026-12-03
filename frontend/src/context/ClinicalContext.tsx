import React, { createContext, useContext, useState, ReactNode, useEffect, useCallback } from 'react';
import { LabTestRecord, WardRoom, RiskLevel } from '../types/clinical';
import {
  MLMetricsReport,
  checkBackendHealth,
  clearNormalRoomsFromBackend,
  deleteLabRecordFromBackend,
  deleteRoomFromBackend,
  fetchLabReportsFromBackend,
  fetchMLMetricsFromBackend,
  fetchRoomsFromBackend,
  normalizeRoomInBackend,
  resetBackendData,
  syncLabDispatchToBackend
} from '../services/apiClient';

export type { LabTestRecord } from '../types/clinical';

export interface UiPreferences {
  fontSize: 'standard' | 'large';
  highContrast: boolean;
  soundAlerts: boolean;
}

export interface DispatchLabPayload {
  patientRoomId: string;
  rm: string;
  eps: string;
  noLab: string;
  layanan: string;
  flagKritis: string;
  pemeriksaan: string;
  hasil: string;
  satuan: string;
  jamTemu: string;
  jamDilapor: string;
  dilaporOleh: string;
  namaPerawat: string;
  dokter: string;
  referenceRange: string;
  isCritical: boolean;
  riskLevel: RiskLevel;
  autoClassify?: boolean;
  clinicalNote: string;
  urgentActionNeeded: string;
  independentActionAllowed: string;
}

interface ClinicalContextType {
  rooms: WardRoom[];
  labRecords: LabTestRecord[];
  mlMetrics: MLMetricsReport | null;
  selectedRoomId: string | null;
  setSelectedRoomId: (roomId: string | null) => void;
  uiPrefs: UiPreferences;
  updateUiPrefs: (patch: Partial<UiPreferences>) => void;
  isLoading: boolean;
  backendConnected: boolean;
  mlConnected: boolean;
  backendError: string | null;
  refreshData: () => Promise<void>;
  dispatchLabResult: (data: DispatchLabPayload) => Promise<void>;
  deleteLabRecord: (recordId: string, resetRoom?: boolean) => Promise<void>;
  deleteRoom: (roomId: string) => Promise<void>;
  clearNormalRooms: () => Promise<void>;
  resetPatientRoomStatus: (roomId: string) => Promise<void>;
  lastNotification: string | null;
  clearNotification: () => void;
  resetAllData: () => Promise<void>;
}

const ClinicalContext = createContext<ClinicalContextType | undefined>(undefined);

const LEGACY_STORAGE_KEYS = ['jih_careguide_rooms_v3', 'jih_careguide_labs_v3'];
const UI_PREFS_STORAGE_KEY = 'jih_careguide_ui_prefs_v1';

const DEFAULT_UI_PREFS: UiPreferences = {
  fontSize: 'standard',
  highContrast: false,
  soundAlerts: true
};

export const ClinicalProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [rooms, setRooms] = useState<WardRoom[]>([]);
  const [labRecords, setLabRecords] = useState<LabTestRecord[]>([]);
  const [mlMetrics, setMlMetrics] = useState<MLMetricsReport | null>(null);
  const [selectedRoomId, setSelectedRoomId] = useState<string | null>(null);
  const [uiPrefs, setUiPrefs] = useState<UiPreferences>(() => {
    try {
      const saved = localStorage.getItem(UI_PREFS_STORAGE_KEY);
      if (saved) {
        return { ...DEFAULT_UI_PREFS, ...JSON.parse(saved) };
      }
    } catch {
      // Abaikan jika localStorage tidak tersedia
    }
    return DEFAULT_UI_PREFS;
  });
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [backendConnected, setBackendConnected] = useState<boolean>(false);
  const [mlConnected, setMlConnected] = useState<boolean>(false);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [lastNotification, setLastNotification] = useState<string | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('jih-text-large', uiPrefs.fontSize === 'large');
    root.classList.toggle('jih-high-contrast', uiPrefs.highContrast);
    try {
      localStorage.setItem(UI_PREFS_STORAGE_KEY, JSON.stringify(uiPrefs));
    } catch {
      // Abaikan
    }
  }, [uiPrefs]);

  const updateUiPrefs = (patch: Partial<UiPreferences>) => {
    setUiPrefs((prev) => ({ ...prev, ...patch }));
  };

  const loadFromBackend = useCallback(async () => {
    setIsLoading(true);
    setBackendError(null);
    try {
      const [health, fetchedRooms, fetchedLabs, fetchedMetrics] = await Promise.all([
        checkBackendHealth(),
        fetchRoomsFromBackend(),
        fetchLabReportsFromBackend(),
        fetchMLMetricsFromBackend()
      ]);
      setRooms(fetchedRooms);
      setLabRecords(fetchedLabs);
      setMlMetrics(fetchedMetrics);
      setBackendConnected(true);
      setMlConnected(health.mlConnected);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Gagal menghubungi server API.';
      setRooms([]);
      setLabRecords([]);
      setBackendConnected(false);
      setMlConnected(false);
      setBackendError(
        `Tidak dapat memuat data MIMIC-IV dari Backend Golang (http://localhost:8080): ${msg}. Pastikan terminal "npm run ml" dan "npm run backend" sudah berjalan.`
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    try {
      LEGACY_STORAGE_KEYS.forEach((key) => localStorage.removeItem(key));
    } catch {
      // Abaikan jika localStorage tidak tersedia
    }
    void loadFromBackend();
  }, [loadFromBackend]);

  const dispatchLabResult = async (data: DispatchLabPayload) => {
    const targetRoom = rooms.find((r) => r.id === data.patientRoomId);
    const roomName = targetRoom ? targetRoom.roomNumber : 'Ruangan Pasien';
    const wardName = targetRoom ? targetRoom.wardName : 'Bangsal Rawat';
    const patientName = targetRoom
      ? `${targetRoom.patientInitials} (${targetRoom.ageGender})`
      : 'Pasien';

    const payload = {
      patientRoomId: data.patientRoomId,
      rm: data.rm || targetRoom?.rmNumber || '',
      eps: data.eps || targetRoom?.episodeNumber || '',
      patientName,
      roomNumber: roomName,
      wardName,
      noLab: data.noLab || `LIS-${Date.now().toString().slice(-6)}`,
      layanan: data.layanan,
      flagKritis: data.flagKritis || '**',
      pemeriksaan: data.pemeriksaan,
      hasil: data.hasil,
      satuan: data.satuan,
      referenceRange: data.referenceRange,
      jamTemu: data.jamTemu,
      jamDilapor: data.jamDilapor,
      dilaporOleh: data.dilaporOleh,
      terimaOleh: data.namaPerawat.split(',')[0] || data.namaPerawat,
      namaPerawat: data.namaPerawat,
      dokter: data.dokter || targetRoom?.doctorInCharge || '',
      riskLevel: data.riskLevel,
      autoClassify: data.autoClassify ?? false,
      clinicalNote: data.clinicalNote,
      urgentActionNeeded: data.urgentActionNeeded,
      independentActionAllowed: data.independentActionAllowed
    };

    const updatedRoom = await syncLabDispatchToBackend(payload);
    if (!updatedRoom) {
      setBackendError(
        'Gagal mengirim hasil lab ke Backend Golang (:8080). Periksa apakah server backend masih aktif.'
      );
      return;
    }

    await loadFromBackend();
    const modelNote = updatedRoom.mlModelUsed
      ? ` (Klasifikasi ML: ${updatedRoom.mlModelUsed}, Level ${updatedRoom.riskLevel})`
      : '';
    setLastNotification(
      `Hasil lab ${data.pemeriksaan} (${data.hasil} ${data.satuan}) untuk ${updatedRoom.roomNumber} (RM ${payload.rm}) berhasil disimpan di backend dan dikirim ke ${wardName}${modelNote}.`
    );
  };

  const deleteLabRecord = async (recordId: string, resetRoom: boolean = true) => {
    const targetRecord = labRecords.find((r) => r.id === recordId);
    if (!targetRecord) return;

    const ok = await deleteLabRecordFromBackend(recordId, resetRoom);
    if (!ok) {
      setBackendError('Gagal menghapus log laboratorium di Backend Golang.');
      return;
    }

    await loadFromBackend();
    setLastNotification(
      `Data hasil lab ${targetRecord.pemeriksaan} untuk ${targetRecord.roomNumber} (RM ${targetRecord.rm}) berhasil dihapus dari backend.`
    );
  };

  const deleteRoom = async (roomId: string) => {
    const targetRoom = rooms.find((r) => r.id === roomId);
    const roomName = targetRoom ? targetRoom.roomNumber : 'Kamar Pasien';

    const ok = await deleteRoomFromBackend(roomId);
    if (!ok) {
      setBackendError('Gagal menghapus kamar dari Backend Golang.');
      return;
    }

    setRooms((prevRooms) => prevRooms.filter((room) => room.id !== roomId));
    setLastNotification(`Kamar ${roomName} telah dihapus dari papan pantau bangsal.`);
  };

  const clearNormalRooms = async () => {
    const removed = await clearNormalRoomsFromBackend();
    await loadFromBackend();
    setLastNotification(
      `${removed} kamar dengan status stabil/normal telah dibersihkan dari papan kendali.`
    );
  };

  const resetPatientRoomStatus = async (roomId: string) => {
    const targetRoom = rooms.find((r) => r.id === roomId);
    const roomName = targetRoom ? targetRoom.roomNumber : 'Kamar Pasien';

    const updated = await normalizeRoomInBackend(roomId);
    if (!updated) {
      setBackendError('Gagal memperbarui status normal pasien di Backend Golang.');
      return;
    }

    await loadFromBackend();
    setLastNotification(
      `Status pasien di ${roomName} berhasil dinormalkan kembali ke Level 1 (Stabil).`
    );
  };

  const clearNotification = () => setLastNotification(null);

  const resetAllData = async () => {
    const resetResult = await resetBackendData();
    if (!resetResult) {
      setBackendError('Gagal mereset data MIMIC-IV di Backend Golang.');
      return;
    }
    setRooms(resetResult.rooms);
    setLabRecords(resetResult.labRecords);
    setLastNotification(
      'Seluruh data pasien MIMIC-IV dan hasil prediksi ML berhasil dimuat ulang ke kondisi awal backend.'
    );
  };

  return (
    <ClinicalContext.Provider
      value={{
        rooms,
        labRecords,
        mlMetrics,
        selectedRoomId,
        setSelectedRoomId,
        uiPrefs,
        updateUiPrefs,
        isLoading,
        backendConnected,
        mlConnected,
        backendError,
        refreshData: loadFromBackend,
        dispatchLabResult,
        deleteLabRecord,
        deleteRoom,
        clearNormalRooms,
        resetPatientRoomStatus,
        lastNotification,
        clearNotification,
        resetAllData
      }}
    >
      {children}
    </ClinicalContext.Provider>
  );
};

export const useClinical = () => {
  const context = useContext(ClinicalContext);
  if (!context) {
    throw new Error('useClinical must be used within a ClinicalProvider');
  }
  return context;
};
