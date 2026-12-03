import React, { useState } from 'react';
import {
  AlertTriangle,
  Clock,
  UserCheck,
  Stethoscope,
  ArrowRight,
  Filter,
  ShieldAlert,
  FlaskConical,
  Trash2,
  CheckCircle2,
  Star,
  Sun,
  Sunset,
  Moon,
  Cpu,
  Search,
  X
} from 'lucide-react';
import { useClinical } from '../../context/ClinicalContext';
import { useAuth } from '../../context/AuthContext';
import { RiskLevel, WardRoom } from '../../types/clinical';
import { RiskBadge } from '../common/RiskBadge';

interface WardMonitoringBoardProps {
  onOpenGuideline: (scenarioId: string) => void;
}

export type ShiftFilterKey = 'all' | 'pagi' | 'sore' | 'malam' | 'active';

// Helper deteksi shift berdasarkan jam lapor LIS (format: "DD/MM/YYYY HH:mm:ss" atau "HH:mm")
export const getShiftFromReportedAt = (reportedAt?: string): 'pagi' | 'sore' | 'malam' => {
  if (!reportedAt) return 'pagi';
  const match = reportedAt.match(/(\d{1,2}):(\d{2})/);
  if (!match) return 'pagi';
  const hour = parseInt(match[1], 10);
  if (hour >= 7 && hour < 14) return 'pagi';
  if (hour >= 14 && hour < 21) return 'sore';
  return 'malam';
};

// Helper format tampilan shift dan jam lapor
export const getShiftDisplay = (reportedAt?: string) => {
  const shiftKey = getShiftFromReportedAt(reportedAt);
  let label = 'Shift Pagi';
  let hours = '07.00 - 14.00';
  let badgeClass = 'bg-sky-50 text-sky-800 border-sky-200';

  if (shiftKey === 'sore') {
    label = 'Shift Sore';
    hours = '14.00 - 21.00';
    badgeClass = 'bg-amber-50 text-amber-900 border-amber-200';
  } else if (shiftKey === 'malam') {
    label = 'Shift Malam';
    hours = '21.00 - 07.00';
    badgeClass = 'bg-indigo-50 text-indigo-900 border-indigo-200';
  }

  const match = reportedAt?.match(/(\d{1,2}):(\d{2})/);
  const timeStr = match ? `${match[1].padStart(2, '0')}:${match[2]} WIB` : (reportedAt || '--:--');

  return { shiftKey, label, hours, badgeClass, timeStr };
};

// Helper deteksi key shift dari teks shift user di auth
export const getUserShiftKey = (shiftStr?: string): 'pagi' | 'sore' | 'malam' => {
  if (!shiftStr) return 'sore';
  if (shiftStr.includes('Pagi')) return 'pagi';
  if (shiftStr.includes('Malam')) return 'malam';
  return 'sore';
};

// Target waktu tanggap klinis (SLA Keperawatan)
export const getClinicalTimeTarget = (riskLevel: RiskLevel, elapsedMinutes: number) => {
  switch (riskLevel) {
    case 4: {
      const isUrgent = elapsedMinutes >= 3;
      return {
        targetLabel: 'Segera (< 5 Menit)',
        buttonLabel: `Target < 5 Mnt (${elapsedMinutes} mnt lalu)`,
        isUrgent
      };
    }
    case 3:
      return {
        targetLabel: 'Siaga (< 15 Menit)',
        buttonLabel: `Target < 15 Mnt (${elapsedMinutes} mnt lalu)`,
        isUrgent: elapsedMinutes >= 10
      };
    case 2:
      return {
        targetLabel: 'Evaluasi (< 60 Menit)',
        buttonLabel: `Target < 60 Mnt (${elapsedMinutes} mnt lalu)`,
        isUrgent: false
      };
    case 1:
    default:
      return {
        targetLabel: 'Rutin Per Shift (8 Jam)',
        buttonLabel: 'Observasi Rutin Per Shift',
        isUrgent: false
      };
  }
};

export const WardMonitoringBoard: React.FC<WardMonitoringBoardProps> = ({
  onOpenGuideline
}) => {
  const { rooms, isLoading, backendConnected, setSelectedRoomId, deleteRoom, clearNormalRooms } = useClinical();
  const { currentUser } = useAuth();

  const [searchQuery, setSearchQuery] = useState<string>('');
  const [filterScope, setFilterScope] = useState<'all' | 'my-rooms'>('all');
  const [filterShift, setFilterShift] = useState<ShiftFilterKey>('all');
  const [filterLevel, setFilterLevel] = useState<RiskLevel | 'all'>('all');
  const [selectedWard, setSelectedWard] = useState<string>('all');

  const wards = Array.from(new Set(rooms.map((r) => r.wardName)));
  const userShiftKey = getUserShiftKey(currentUser?.shift);

  // Cek apakah ruangan ini merupakan tanggung jawab perawat yang sedang login
  const isRoomAssignedToMe = (room: WardRoom): boolean => {
    if (!currentUser || currentUser.roleType !== 'nurse') return false;

    const clean = (s: string) =>
      s
        .toLowerCase()
        .replace(/^(ns\.|br\.)\s*/, '')
        .replace(/,\s*(s\.kep|ners|amk|amd\.kep|ns).*$/i, '')
        .trim();

    const myName = clean(currentUser.name);
    const assigned = room.assignedNurse ? clean(room.assignedNurse) : '';
    const receiver = room.nurseReceiver ? clean(room.nurseReceiver) : '';

    if (assigned && (assigned.includes(myName) || myName.includes(assigned))) return true;
    if (receiver && (receiver.includes(myName) || myName.includes(receiver))) return true;

    return false;
  };

  const myAssignedRooms = rooms.filter(isRoomAssignedToMe);
  const myAssignedCount = myAssignedRooms.length;

  // Penghitungan kamar per kategori shift
  const pagiCount = rooms.filter((r) => getShiftFromReportedAt(r.reportedAt) === 'pagi').length;
  const soreCount = rooms.filter((r) => getShiftFromReportedAt(r.reportedAt) === 'sore').length;
  const malamCount = rooms.filter((r) => getShiftFromReportedAt(r.reportedAt) === 'malam').length;
  const activeShiftCount = rooms.filter((r) => getShiftFromReportedAt(r.reportedAt) === userShiftKey).length;

  const filteredRooms = rooms.filter((room) => {
    const matchScope = filterScope === 'all' || isRoomAssignedToMe(room);
    const matchLevel = filterLevel === 'all' || room.riskLevel === filterLevel;
    const matchWard = selectedWard === 'all' || room.wardName === selectedWard;

    const roomShift = getShiftFromReportedAt(room.reportedAt);
    const matchShift =
      filterShift === 'all'
        ? true
        : filterShift === 'active'
        ? roomShift === userShiftKey
        : roomShift === filterShift;

    const q = searchQuery.trim().toLowerCase();
    const matchSearch =
      !q ||
      room.roomNumber.toLowerCase().includes(q) ||
      room.patientInitials.toLowerCase().includes(q) ||
      (room.rmNumber || '').toLowerCase().includes(q) ||
      room.criticalFlag.toLowerCase().includes(q) ||
      room.currentDiagnosis.toLowerCase().includes(q) ||
      (room.assignedNurse || '').toLowerCase().includes(q);

    return matchScope && matchLevel && matchWard && matchShift && matchSearch;
  });

  const criticalCount = rooms.filter((r) => r.riskLevel === 4).length;
  const highCount = rooms.filter((r) => r.riskLevel === 3).length;
  const moderateCount = rooms.filter((r) => r.riskLevel === 2).length;
  const normalCount = rooms.filter((r) => r.riskLevel === 1).length;

  const isLaboran = currentUser?.roleType === 'laboran';
  const isNurse = currentUser?.roleType === 'nurse';

  return (
    <section className="bg-white rounded-xl border border-slate-200 shadow-xs p-5 lg:p-6 mb-8">
      {/* Header Visualisasi Ruang Jaga Bangsal & Poli */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-jih-navy text-white">
              <Stethoscope className="w-5 h-5" aria-hidden="true" />
            </span>
            <h2 className="text-base sm:text-lg font-bold text-jih-navy">
              Peta Ruang Jaga Bangsal & Poli (Ward Action Board)
            </h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Visualisasi instan kondisi kamar rawat inap dan poli yang memerlukan tindakan keperawatan mandiri saat dokter berhalangan.
          </p>
        </div>

        {/* Status Cepat Kesiapsiagaan */}
        <div className="flex items-center gap-2 sm:gap-3 flex-wrap">
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-900 text-xs font-semibold">
            <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0" aria-hidden="true" />
            <span>{criticalCount} Tindakan Kritis Segera</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-orange-50 border border-orange-200 text-orange-900 text-xs font-semibold">
            <AlertTriangle className="w-4 h-4 text-orange-600 shrink-0" aria-hidden="true" />
            <span>{highCount} Siaga Resusitasi / SBAR</span>
          </div>
        </div>
      </div>

      {/* Banner Penugasan Khusus Perawat: Membantu Perawat Mengetahui Ruangan Tanggung Jawab & Shift Dinas */}
      {isNurse && (
        <div className="mt-4 p-3.5 rounded-xl bg-gradient-to-r from-blue-50 to-indigo-50/40 border border-blue-200 flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="p-2 rounded-lg bg-jih-blue text-white shrink-0">
              <UserCheck className="w-4 h-4" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <p className="font-bold text-slate-900 truncate">
                  Penugasan: <span className="text-jih-blue">{currentUser.name}</span> ({currentUser.ward.split('(')[0].trim()})
                </p>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-white text-jih-blue border border-jih-blue/30 shadow-2xs">
                  <Clock className="w-3 h-3 text-jih-blue" aria-hidden="true" />
                  <span>{currentUser.shift}</span>
                </span>
              </div>
              <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">
                {myAssignedCount > 0 ? (
                  <>
                    Anda bertanggung jawab langsung mengasuh{' '}
                    <strong className="text-slate-900">{myAssignedCount} ruangan</strong>:{' '}
                    <span className="font-semibold text-jih-blue">
                      {myAssignedRooms.map((r) => r.roomNumber).join(', ')}
                    </span>
                    . Kartu kamar Anda ditandai bintang emas untuk prioritas tindakan cepat.
                  </>
                ) : (
                  <>Anda sedang memantau seluruh pasien di unit {currentUser.ward}.</>
                )}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0 flex-wrap">
            {/* Tombol Filter Cepat Sesuai Shift Aktif */}
            <button
              type="button"
              onClick={() => setFilterShift(filterShift === 'active' ? 'all' : 'active')}
              className={`px-3 py-1.5 rounded-lg font-bold text-xs shrink-0 flex items-center gap-1.5 transition-all shadow-2xs ${
                filterShift === 'active'
                  ? 'bg-jih-navy text-white ring-2 ring-slate-400'
                  : 'bg-white text-slate-700 border border-slate-300 hover:bg-slate-50'
              }`}
              title="Saring hanya kamar yang dilaporkan pada shift jaga Anda saat ini"
            >
              <Clock className="w-3.5 h-3.5 text-jih-blue" aria-hidden="true" />
              <span>
                {filterShift === 'active'
                  ? 'Tampilkan Semua Shift (24 Jam)'
                  : `Fokus Shift Aktif Anda (${activeShiftCount} Ruang)`}
              </span>
            </button>

            {/* Tombol Fokus Kamar Tanggung Jawab */}
            {myAssignedCount > 0 && (
              <button
                type="button"
                onClick={() => setFilterScope(filterScope === 'my-rooms' ? 'all' : 'my-rooms')}
                className={`px-3 py-1.5 rounded-lg font-bold text-xs shrink-0 flex items-center gap-1.5 transition-all shadow-2xs ${
                  filterScope === 'my-rooms'
                    ? 'bg-jih-blue text-white ring-2 ring-blue-300'
                    : 'bg-white text-jih-blue border border-jih-blue/40 hover:bg-blue-50'
                }`}
              >
                <Star
                  className={`w-3.5 h-3.5 ${
                    filterScope === 'my-rooms' ? 'text-amber-300 fill-amber-300' : 'text-amber-500 fill-amber-400'
                  }`}
                  aria-hidden="true"
                />
                <span>{filterScope === 'my-rooms' ? 'Tampilkan Semua Ruangan' : 'Kamar Asuhan Saya'}</span>
              </button>
            )}
          </div>
        </div>
      )}

      {/* Kontrol Filter Shift & Waktu Jaga Dinas */}
      <div className="mt-4 pt-3 pb-3 border-b border-slate-100 flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="font-semibold text-slate-700 flex items-center gap-1 mr-1">
            <Clock className="w-3.5 h-3.5 text-slate-500" aria-hidden="true" />
            Filter Shift Lapor:
          </span>

          <button
            type="button"
            onClick={() => setFilterShift('all')}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterShift === 'all'
                ? 'bg-jih-navy text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            Semua Shift ({rooms.length})
          </button>

          <button
            type="button"
            onClick={() => setFilterShift('pagi')}
            className={`px-2.5 py-1.5 rounded-lg font-medium inline-flex items-center gap-1 transition-colors ${
              filterShift === 'pagi'
                ? 'bg-sky-700 text-white shadow-xs'
                : 'bg-white text-sky-800 hover:bg-sky-50 border border-sky-200'
            }`}
          >
            <Sun className="w-3 h-3 text-amber-500" aria-hidden="true" />
            <span>Pagi (07.00 - 14.00): {pagiCount}</span>
          </button>

          <button
            type="button"
            onClick={() => setFilterShift('sore')}
            className={`px-2.5 py-1.5 rounded-lg font-medium inline-flex items-center gap-1 transition-colors ${
              filterShift === 'sore'
                ? 'bg-amber-700 text-white shadow-xs'
                : 'bg-white text-amber-800 hover:bg-amber-50 border border-amber-200'
            }`}
          >
            <Sunset className="w-3 h-3 text-orange-500" aria-hidden="true" />
            <span>Sore (14.00 - 21.00): {soreCount}</span>
          </button>

          <button
            type="button"
            onClick={() => setFilterShift('malam')}
            className={`px-2.5 py-1.5 rounded-lg font-medium inline-flex items-center gap-1 transition-colors ${
              filterShift === 'malam'
                ? 'bg-indigo-700 text-white shadow-xs'
                : 'bg-white text-indigo-800 hover:bg-indigo-50 border border-indigo-200'
            }`}
          >
            <Moon className="w-3 h-3 text-indigo-400" aria-hidden="true" />
            <span>Malam (21.00 - 07.00): {malamCount}</span>
          </button>
        </div>

        {/* Filter Unit / Bangsal & Pencarian Cepat */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 w-full md:w-auto">
          <div className="relative flex-1 sm:w-56">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Cari RM, parameter, ICD..."
              aria-label="Cari pasien, nomor RM, parameter lab, atau diagnosis ICD"
              className="w-full pl-8 pr-7 py-1.5 bg-white border border-slate-300 rounded-lg text-xs text-slate-900 placeholder:text-slate-500 outline-none focus:border-jih-blue"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery('')}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-800"
                aria-label="Hapus pencarian"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="ward-select" className="text-slate-700 font-semibold whitespace-nowrap text-xs">Unit:</label>
            <select
              id="ward-select"
              value={selectedWard}
              onChange={(e) => setSelectedWard(e.target.value)}
              className="w-full sm:w-auto bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 font-semibold text-slate-800 outline-none text-xs hover:border-slate-400 transition-colors"
            >
              <option value="all">Semua Bangsal & ICU</option>
              {wards.map((w) => (
                <option key={w} value={w}>
                  {w}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Kontrol Filter Risiko */}
      <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-3 py-3 text-xs border-b border-slate-100">
        <div className="flex items-center gap-2 flex-wrap">
          {/* Tab Filter Tanggung Jawab Saya vs Semua Ruangan (Khusus Perawat) */}
          {isNurse && myAssignedCount > 0 && (
            <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-lg border border-slate-200 mr-1">
              <button
                type="button"
                onClick={() => setFilterScope('all')}
                className={`px-2.5 py-1 rounded-md font-semibold transition-colors ${
                  filterScope === 'all'
                    ? 'bg-white text-jih-navy shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Semua ({rooms.length})
              </button>
              <button
                type="button"
                onClick={() => setFilterScope('my-rooms')}
                className={`px-2.5 py-1 rounded-md font-semibold flex items-center gap-1 transition-colors ${
                  filterScope === 'my-rooms'
                    ? 'bg-jih-blue text-white shadow-xs'
                    : 'text-jih-blue hover:text-blue-900'
                }`}
              >
                <Star className={`w-3 h-3 ${filterScope === 'my-rooms' ? 'text-amber-300 fill-amber-300' : 'text-amber-500'}`} />
                <span>Tugas Saya ({myAssignedCount})</span>
              </button>
            </div>
          )}

          <span className="font-semibold text-slate-700 flex items-center gap-1 mr-1">
            <Filter className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
            Risiko:
          </span>
          <button
            onClick={() => setFilterLevel('all')}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterLevel === 'all'
                ? 'bg-jih-navy text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            Semua Level
          </button>
          <button
            onClick={() => setFilterLevel(4)}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterLevel === 4
                ? 'bg-rose-700 text-white'
                : 'bg-white text-rose-700 hover:bg-rose-50 border border-rose-200'
            }`}
          >
            Level 4: Kritis ({criticalCount})
          </button>
          <button
            onClick={() => setFilterLevel(3)}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterLevel === 3
                ? 'bg-orange-600 text-white'
                : 'bg-white text-orange-700 hover:bg-orange-50 border border-orange-200'
            }`}
          >
            Level 3: Tinggi ({highCount})
          </button>
          <button
            onClick={() => setFilterLevel(2)}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterLevel === 2
                ? 'bg-amber-600 text-white'
                : 'bg-white text-amber-700 hover:bg-amber-50 border border-amber-200'
            }`}
          >
            Level 2: Sedang ({moderateCount})
          </button>
          <button
            onClick={() => setFilterLevel(1)}
            className={`px-2.5 py-1.5 rounded-lg font-medium transition-colors ${
              filterLevel === 1
                ? 'bg-emerald-700 text-white'
                : 'bg-white text-emerald-700 hover:bg-emerald-50 border border-emerald-200'
            }`}
          >
            Level 1: Stabil ({normalCount})
          </button>

          {/* Tombol Bersihkan Kamar: HANYA HAK LABORAN */}
          {isLaboran && normalCount > 0 && (
            <button
              type="button"
              onClick={clearNormalRooms}
              className="ml-auto sm:ml-2 px-2.5 py-1.5 rounded-lg font-semibold text-[11px] text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 inline-flex items-center gap-1 transition-colors"
              title="Khusus Petugas Laboratorium: Bersihkan kamar yang sudah normal dari papan kendali"
            >
              <Trash2 className="w-3 h-3 text-rose-600" aria-hidden="true" />
              <span>Bersihkan {normalCount} Kamar Normal (Laboran)</span>
            </button>
          )}
        </div>
      </div>

      {/* Grid Kartu Ruangan Bangsal & Poli */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 pt-4">
        {isLoading && rooms.length === 0 ? (
          <div className="col-span-full py-12 px-4 text-center rounded-xl border border-slate-200 bg-slate-50/70">
            <Cpu className="w-9 h-9 text-jih-blue mx-auto mb-2 animate-pulse" aria-hidden="true" />
            <h4 className="text-sm font-bold text-slate-800">
              Memuat Data Pasien MIMIC-IV & Prediksi Model ML...
            </h4>
            <p className="text-xs text-slate-500 max-w-md mx-auto mt-1">
              Menghubungi Backend Golang (:8080) untuk mengambil rekam klinis MIMIC-IV dan skor klasifikasi HistGradientBoosting.
            </p>
          </div>
        ) : !backendConnected && rooms.length === 0 ? (
          <div className="col-span-full py-12 px-4 text-center rounded-xl border border-dashed border-rose-300 bg-rose-50/50">
            <ShieldAlert className="w-9 h-9 text-rose-600 mx-auto mb-2" aria-hidden="true" />
            <h4 className="text-sm font-bold text-rose-950">
              Data Pasien Belum Tersedia (Backend Golang Tidak Aktif)
            </h4>
            <p className="text-xs text-rose-800 max-w-lg mx-auto mt-1">
              Dasbor tidak menggunakan data dummy statis. Jalankan <code className="font-mono bg-rose-100 px-1.5 py-0.5 rounded">npm run ml</code> dan <code className="font-mono bg-rose-100 px-1.5 py-0.5 rounded">npm run backend</code> lalu tekan Muat Ulang.
            </p>
          </div>
        ) : filteredRooms.length === 0 ? (
          <div className="col-span-full py-12 px-4 text-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
            <CheckCircle2 className="w-10 h-10 text-emerald-500 mx-auto mb-2" />
            <h4 className="text-sm font-bold text-slate-800">
              {filterScope === 'my-rooms'
                ? 'Tidak Ada Kamar Tugas Anda pada Filter Ini'
                : 'Tidak Ada Kamar Pasien yang Memenuhi Kriteria Filter'}
            </h4>
            <p className="text-xs text-slate-500 max-w-md mx-auto mt-1">
              {filterShift !== 'all'
                ? `Tidak ada laporan kasus kritis yang tercatat pada filter shift ini (${filterShift}). Anda dapat memilih "Semua Shift" untuk melihat seluruh kamar bangsal.`
                : 'Seluruh kamar pasien terpantau stabil sesuai kriteria filter yang Anda pilih.'}
            </p>
            <div className="mt-3 flex items-center justify-center gap-2 flex-wrap">
              {(filterShift !== 'all' || filterLevel !== 'all' || selectedWard !== 'all' || searchQuery) && (
                <button
                  type="button"
                  onClick={() => {
                    setFilterShift('all');
                    setFilterLevel('all');
                    setSelectedWard('all');
                    setSearchQuery('');
                  }}
                  className="px-3.5 py-2 bg-slate-200 text-slate-800 rounded-lg text-xs font-bold hover:bg-slate-300 transition-colors"
                >
                  Reset Semua Filter
                </button>
              )}
              {filterScope === 'my-rooms' && (
                <button
                  type="button"
                  onClick={() => setFilterScope('all')}
                  className="px-3.5 py-2 bg-jih-blue text-white rounded-lg text-xs font-bold hover:bg-jih-blue-hover transition-colors"
                >
                  Lihat Semua Ruangan
                </button>
              )}
            </div>
          </div>
        ) : (
          filteredRooms.map((room) => {
            const isCritical = room.riskLevel === 4;
            const isHigh = room.riskLevel === 3;
            const isModerate = room.riskLevel === 2;
            const isNormal = room.riskLevel === 1;
            const isMyRoom = isRoomAssignedToMe(room);

            const shiftInfo = getShiftDisplay(room.reportedAt);
            const isSameShiftAsUser = shiftInfo.shiftKey === userShiftKey;
            const timeTarget = getClinicalTimeTarget(room.riskLevel, room.timeElapsedMinutes);

            return (
              <div
                key={room.id}
                className={`rounded-xl border bg-white p-4 sm:p-5 transition-all duration-200 flex flex-col justify-between shadow-xs hover:shadow-sm ${
                  isMyRoom
                    ? 'ring-2 ring-jih-blue/80 border-jih-blue bg-gradient-to-b from-blue-50/30 to-white shadow-sm'
                    : isCritical
                    ? 'border-slate-200 border-l-4 border-l-rose-600'
                    : isHigh
                    ? 'border-slate-200 border-l-4 border-l-orange-500'
                    : isModerate
                    ? 'border-slate-200 border-l-4 border-l-amber-400'
                    : 'border-slate-200 border-l-4 border-l-emerald-500 bg-emerald-50/10'
                }`}
              >
                <div>
                  {/* Informasi Shift & Jam Lapor LIS di Puncak Kartu */}
                  <div className="flex items-center justify-between gap-2 mb-3 pb-2.5 border-b border-slate-200 text-xs">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded font-bold border ${shiftInfo.badgeClass}`}>
                        <Clock className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                        <span>{shiftInfo.label}</span>
                      </span>

                      {isSameShiftAsUser && (
                        <span className="font-bold text-jih-blue bg-blue-50 border border-blue-200 px-2 py-0.5 rounded">
                          Shift Anda
                        </span>
                      )}
                    </div>

                    <span className="font-mono font-bold text-slate-800 bg-slate-100 border border-slate-300 px-2 py-0.5 rounded shrink-0">
                      {shiftInfo.timeStr}
                    </span>
                  </div>

                  {/* Badge Khusus Ruangan Tanggung Jawab Saya */}
                  {isMyRoom && (
                    <div className="mb-3 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-100/90 border border-jih-blue/40 text-jih-blue text-xs font-bold">
                      <Star className="w-3.5 h-3.5 text-amber-500 fill-amber-400 shrink-0" aria-hidden="true" />
                      <span>Ruang Asuhan Anda</span>
                    </div>
                  )}

                  {/* Header Kartu: Nama Kamar, Pasien & Badge Risiko */}
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <h3 className="font-bold text-base text-slate-950 leading-snug">
                          {room.roomNumber}
                        </h3>
                        {room.rmNumber && (
                          <span className="font-mono text-xs font-bold text-slate-700 bg-slate-100 border border-slate-300 px-2 py-0.5 rounded">
                            RM {room.rmNumber}
                          </span>
                        )}
                      </div>
                      <p className="text-xs font-medium text-slate-700 mt-1 leading-snug">
                        {room.patientInitials} ({room.ageGender}) • {room.wardName}
                      </p>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      <RiskBadge level={room.riskLevel} size="sm" />

                      {/* Tombol Hapus: HANYA HAK PETUGAS LABORAN */}
                      {isLaboran && (
                        <button
                          type="button"
                          onClick={() => deleteRoom(room.id)}
                          className="p-1.5 rounded text-slate-600 hover:text-rose-700 hover:bg-rose-50 border border-transparent hover:border-rose-200 transition-colors"
                          title={`Hapus ${room.roomNumber} dari dasbor (Akses Khusus Laboran)`}
                          aria-label={`Hapus ${room.roomNumber}`}
                        >
                          <Trash2 className="w-4 h-4" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Tanda Bahaya & Temuan Kritis Klinis */}
                  <div className="mt-3.5 pt-3 border-t border-slate-200 space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-slate-700">
                      <span>Nilai Kritis & Parameter Lab</span>
                      <span className="text-xs text-jih-blue flex items-center gap-1 font-semibold font-mono">
                        <FlaskConical className="w-3.5 h-3.5 text-jih-blue" aria-hidden="true" />
                        {room.noLab ? `LIS ${room.noLab.slice(-6)}` : 'LIS Laborat'}
                      </span>
                    </div>
                    <p className="text-sm sm:text-base font-bold text-slate-950 leading-snug">
                      {room.criticalFlag}
                    </p>
                    <p className="text-xs text-slate-800 leading-relaxed">
                      <span className="font-bold text-slate-900">Diagnosis ICD: </span>
                      {room.currentDiagnosis}
                    </p>

                    {room.mlModelUsed && (
                      <div className="flex items-center justify-between gap-2 pt-0.5 flex-wrap">
                        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-100 border border-slate-300 text-xs font-semibold text-slate-800">
                          <Cpu className="w-3.5 h-3.5 text-jih-blue shrink-0" aria-hidden="true" />
                          <span>{room.mlModelUsed}</span>
                        </span>
                        {typeof room.mlConfidence === 'number' && room.mlConfidence > 0 && (
                          <span className="font-mono text-xs font-bold text-emerald-800 bg-emerald-50 border border-emerald-300 px-2 py-0.5 rounded shrink-0">
                            Keyakinan {(room.mlConfidence * 100).toFixed(1)}%
                          </span>
                        )}
                      </div>
                    )}

                    {/* Informasi Perawat Penanggung Jawab (PPJP) */}
                    <div className="text-xs text-slate-700 flex items-center justify-between gap-2 pt-2 border-t border-dashed border-slate-300">
                      <span className="truncate">
                        PPJP:{' '}
                        <strong className={isMyRoom ? 'text-jih-blue font-bold' : 'text-slate-900'}>
                          {isMyRoom
                            ? `Anda (${currentUser?.name})`
                            : room.assignedNurse || room.nurseReceiver || 'Tim Bangsal'}
                        </strong>
                      </span>
                      {room.reportedAt && (
                        <span className="font-mono text-xs font-medium text-slate-700 shrink-0">
                          Lapor {shiftInfo.timeStr}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Rekomendasi Tindakan & Kewenangan Mandiri Terpadu */}
                  <div
                    className={`mt-3.5 rounded-lg p-3.5 text-xs sm:text-[13px] ${
                      isCritical
                        ? 'bg-rose-50/90 border border-rose-200 text-rose-950'
                        : isHigh
                        ? 'bg-orange-50/90 border border-orange-200 text-orange-950'
                        : isModerate
                        ? 'bg-amber-50/90 border border-amber-200 text-amber-950'
                        : 'bg-emerald-50/80 border border-emerald-200 text-emerald-950'
                    }`}
                  >
                    <div className="flex items-center gap-1.5 font-bold text-xs uppercase tracking-wide mb-1.5 text-slate-900">
                      <AlertTriangle
                        className={`w-4 h-4 shrink-0 ${
                          isCritical
                            ? 'text-rose-600'
                            : isHigh
                            ? 'text-orange-600'
                            : isModerate
                            ? 'text-amber-600'
                            : 'text-emerald-600'
                        }`}
                        aria-hidden="true"
                      />
                      <span>Tindakan Yang Dibutuhkan</span>
                    </div>
                    <p className="font-semibold leading-relaxed text-slate-900">{room.urgentActionNeeded}</p>

                    <div className="mt-2.5 pt-2 border-t border-slate-300/70 text-xs leading-relaxed text-slate-800">
                      <span className="font-bold text-jih-blue">Kewenangan Mandiri: </span>
                      <span>{room.independentActionAllowed}</span>
                    </div>
                  </div>

                  {/* Status Keberadaan Dokter DPJP & Waktu Lapor */}
                  <div className="mt-3 flex items-center justify-between text-xs text-slate-700">
                    <div className="flex items-center gap-1.5 min-w-0">
                      <UserCheck className="w-4 h-4 text-slate-600 shrink-0" aria-hidden="true" />
                      <span className="truncate font-medium">
                        {room.doctorInCharge ? `${room.doctorInCharge}:` : 'DPJP:'}{' '}
                        <strong
                          className={
                            room.doctorStatus.includes('Operasi') ||
                            room.doctorStatus.includes('Visite') ||
                            room.doctorStatus.includes('Poli')
                              ? 'text-amber-900'
                              : 'text-emerald-800'
                          }
                        >
                          {room.doctorStatus}
                        </strong>
                      </span>
                    </div>

                    <span className="flex items-center gap-1 shrink-0 ml-2 font-semibold text-slate-800 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded">
                      <Clock className="w-3.5 h-3.5 text-slate-600" aria-hidden="true" />
                      {room.timeElapsedMinutes} mnt lalu
                    </span>
                  </div>

                  {/* Bar Batas Waktu Respon Keperawatan Mandiri */}
                  <div className="mt-2.5 flex items-center justify-between text-xs px-3 py-1.5 rounded-md bg-slate-50 border border-slate-200">
                    <span className="text-slate-700 font-semibold">Batas Tindakan Mandiri:</span>
                    <span
                      className={`font-bold ${
                        isCritical
                          ? 'text-rose-700'
                          : isHigh
                          ? 'text-orange-800'
                          : isModerate
                          ? 'text-jih-blue'
                          : 'text-emerald-800'
                      }`}
                    >
                      {timeTarget.targetLabel}
                    </span>
                  </div>
                </div>

                {/* Action Button Terintegrasi Jam & Target Waktu Tanggap */}
                <div className="pt-3.5 mt-3.5 border-t border-slate-200 text-xs">
                  <button
                    onClick={() => {
                      setSelectedRoomId(room.id);
                      onOpenGuideline(room.scenarioId);
                    }}
                    className={`w-full py-2.5 px-3.5 rounded-lg font-bold text-white flex items-center justify-between gap-2 transition-all shadow-xs hover:shadow-sm ${
                      isCritical
                        ? 'bg-rose-700 hover:bg-rose-800 active:bg-rose-900'
                        : isHigh
                        ? 'bg-orange-700 hover:bg-orange-800 active:bg-orange-900'
                        : isModerate
                        ? 'bg-jih-blue hover:bg-jih-blue-hover active:bg-blue-900'
                        : 'bg-emerald-700 hover:bg-emerald-800 active:bg-emerald-900'
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5 text-xs font-bold text-white truncate">
                      <Clock className="w-4 h-4 text-white shrink-0" aria-hidden="true" />
                      <span className="truncate">{timeTarget.buttonLabel}</span>
                    </span>

                    <span className="inline-flex items-center gap-1 text-xs font-bold shrink-0">
                      <span>{isNormal ? 'Lihat Observasi' : 'Tindakan & SBAR'}</span>
                      <ArrowRight className="w-4 h-4 shrink-0" aria-hidden="true" />
                    </span>
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
};
