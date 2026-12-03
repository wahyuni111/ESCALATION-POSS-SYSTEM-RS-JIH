import React, { useState, useRef, useEffect } from 'react';
import {
  Bell,
  Search,
  Clock,
  Menu,
  Shield,
  X,
  AlertTriangle,
  ShieldAlert,
  ArrowRight,
  ExternalLink,
  Type
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useClinical } from '../../context/ClinicalContext';
import { PageId } from './Sidebar';

interface HeaderProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  onSelectScenario?: (scenarioId: string) => void;
  onToggleMobileMenu: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  currentPage,
  onNavigate,
  onSelectScenario,
  onToggleMobileMenu
}) => {
  const { currentUser, switchShift } = useAuth();
  const { rooms, uiPrefs, updateUiPrefs, setSelectedRoomId } = useClinical();

  const [isNotificationOpen, setIsNotificationOpen] = useState(false);
  const [filterTab, setFilterTab] = useState<'all' | 'critical'>('all');
  const popoverRef = useRef<HTMLDivElement>(null);

  // Menutup popover ketika pengguna mengklik di luar area notifikasi
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(event.target as Node)) {
        setIsNotificationOpen(false);
      }
    };

    if (isNotificationOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isNotificationOpen]);

  // Daftar ruangan yang membutuhkan respons keperawatan segera
  const urgentRooms = rooms
    .filter((r) => r.riskLevel >= 3)
    .sort((a, b) => b.riskLevel - a.riskLevel);

  const criticalCount = rooms.filter((r) => r.riskLevel === 4).length;
  const highCount = rooms.filter((r) => r.riskLevel === 3).length;

  const displayList = filterTab === 'critical'
    ? urgentRooms.filter((r) => r.riskLevel === 4)
    : urgentRooms;

  const pageTitles: Record<PageId, { title: string; subtitle: string }> = {
    dashboard: {
      title: 'Dashboard Panduan Klinis',
      subtitle: 'Monitoring Kesiapsiagaan Bangsal & Alur Eskalasi'
    },
    'lab-input': {
      title: 'Portal Input & Diseminasi Nilai Kritis Lab (LIS)',
      subtitle: 'Entri Hasil Uji Laboratorium Sentral untuk Memicu Panduan Eskalasi Bangsal'
    },
    search: {
      title: 'Pencarian Skenario & Pemeriksaan',
      subtitle: 'Katalog Nilai Kritis & Standar Tindakan Keperawatan'
    },
    'risk-detail': {
      title: 'Detail Klasifikasi Risiko',
      subtitle: 'Analisis Matriks Level 1 - Level 4 Berdasarkan Pustaka Klinis'
    },
    guideline: {
      title: 'Panduan Tindak Lanjut & Tindakan Mandiri',
      subtitle: 'Protokol Keperawatan Saat Dokter Berhalangan & Komunikasi SBAR'
    },
    'model-manager': {
      title: 'Evaluasi & Arsitektur Model ML',
      subtitle: 'Performa HistGradientBoosting (Tuned), 5-Fold CV & Hyperparameter'
    },
    settings: {
      title: 'Pengaturan Tampilan & Log Audit',
      subtitle: 'Audit Kepatuhan Telaah Panduan & Preferensi Ruang Jaga'
    }
  };

  const currentInfo = pageTitles[currentPage] || {
    title: 'JIH CareGuide',
    subtitle: 'Clinical Decision Support for Nurses'
  };

  const handleOpenNotificationItem = (scenarioId: string, roomId: string) => {
    setIsNotificationOpen(false);
    setSelectedRoomId(roomId);
    if (onSelectScenario) {
      onSelectScenario(scenarioId);
    }
    onNavigate('guideline');
  };

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-4 lg:px-6 flex items-center justify-between gap-4 z-20 shrink-0 shadow-xs relative">
      {/* Kiri: Hamburger Mobile & Judul Halaman */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onToggleMobileMenu}
          className="lg:hidden p-2 rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-100"
          aria-label="Buka Menu Navigasi"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h1 className="text-sm sm:text-base font-bold text-jih-navy truncate">
              {currentInfo.title}
            </h1>
            <span className="hidden sm:inline-flex items-center gap-1 text-[10px] bg-blue-50 text-jih-blue border border-blue-200 px-1.5 py-0.5 rounded font-medium">
              <Shield className="w-3 h-3" />
              RS JIH PWT
            </span>
          </div>
          <p className="text-xs text-slate-600 truncate hidden md:block">
            {currentInfo.subtitle}
          </p>
        </div>
      </div>

      {/* Kanan: Pencarian Cepat, Ukuran Teks, Shift Switcher, Notifikasi Alert, & Profil */}
      <div className="flex items-center gap-2 sm:gap-3 shrink-0">
        {/* Tombol Toggle Keterbacaan Teks Besar */}
        <button
          type="button"
          onClick={() =>
            updateUiPrefs({
              fontSize: uiPrefs.fontSize === 'large' ? 'standard' : 'large'
            })
          }
          className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs font-semibold transition-colors ${
            uiPrefs.fontSize === 'large'
              ? 'bg-jih-navy text-white border-jih-navy'
              : 'bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100'
          }`}
          title="Perbesar seluruh ukuran huruf agar lebih mudah dibaca"
        >
          <Type className="w-3.5 h-3.5" aria-hidden="true" />
          <span>{uiPrefs.fontSize === 'large' ? 'Teks Besar: Aktif' : 'Teks Besar'}</span>
        </button>

        {/* Tombol Pencarian Cepat (Khusus Perawat) */}
        {currentPage !== 'search' && currentUser?.roleType !== 'laboran' && (
          <button
            onClick={() => onNavigate('search')}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-slate-300 bg-slate-50 text-slate-700 hover:bg-white hover:text-slate-900 hover:border-slate-400 transition-colors text-xs font-medium"
            title="Buka pencarian skenario & nilai lab kritis"
          >
            <Search className="w-3.5 h-3.5 text-slate-600" aria-hidden="true" />
            <span className="hidden sm:inline">Cari Skenario / Lab...</span>
          </button>
        )}

        {/* Shift Jaga Selector */}
        {currentUser && (
          <div className="hidden md:flex items-center gap-1.5 bg-slate-100 border border-slate-200 rounded-lg px-2.5 py-1 text-xs text-slate-700">
            <Clock className="w-3.5 h-3.5 text-jih-blue shrink-0" />
            <select
              value={currentUser.shift}
              onChange={(e) => switchShift(e.target.value as any)}
              className="bg-transparent text-xs font-semibold text-slate-800 outline-none cursor-pointer pr-1"
              title="Pilih Shift Jaga Dinas"
            >
              <option value="Shift Pagi (07.00 - 14.00)">Shift Pagi (07.00 - 14.00)</option>
              <option value="Shift Sore (14.00 - 21.00)">Shift Sore (14.00 - 21.00)</option>
              <option value="Shift Malam (21.00 - 07.00)">Shift Malam (21.00 - 07.00)</option>
            </select>
          </div>
        )}

        {/* Indikator Lonceng Peringatan Tindakan Kritis (Ward Alert) */}
        <div className="relative" ref={popoverRef}>
          <button
            type="button"
            onClick={() => setIsNotificationOpen(!isNotificationOpen)}
            className={`relative p-2 rounded-lg transition-colors border ${
              isNotificationOpen
                ? 'bg-rose-100 text-rose-800 border-rose-300 ring-2 ring-rose-200'
                : 'text-rose-700 bg-rose-50 border-rose-200 hover:bg-rose-100'
            }`}
            title={`${urgentRooms.length} ruangan memerlukan respons tindakan segera`}
            aria-expanded={isNotificationOpen}
            aria-label="Lihat Notifikasi Nilai Kritis"
          >
            <Bell className="w-4 h-4" />
            {urgentRooms.length > 0 && (
              <span className="absolute -top-1 -right-1 flex h-4 min-w-4 px-1 items-center justify-center rounded-full bg-rose-600 text-[9px] font-bold text-white shadow-xs">
                {criticalCount > 0 ? criticalCount : urgentRooms.length}
              </span>
            )}
          </button>

          {/* Panel Dropdown Notifikasi Kritis */}
          {isNotificationOpen && (
            <div className="absolute right-0 top-full mt-2 w-80 sm:w-96 bg-white rounded-xl shadow-xl border border-slate-200 z-50 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-150">
              {/* Header Notifikasi */}
              <div className="px-4 py-3 bg-gradient-to-r from-slate-900 to-jih-navy text-white flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-1 rounded bg-rose-600 text-white">
                    <ShieldAlert className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-xs font-bold leading-tight">
                      Notifikasi Nilai Kritis & Tindakan
                    </h3>
                    <p className="text-[10px] text-slate-300">
                      {criticalCount} Kritis Segera • {highCount} Siaga Resusitasi
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => setIsNotificationOpen(false)}
                  className="p-1 text-slate-400 hover:text-white rounded-md hover:bg-white/10 transition-colors"
                  aria-label="Tutup Notifikasi"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Tab Filter Notifikasi */}
              <div className="px-3 pt-2 pb-1.5 bg-slate-50 border-b border-slate-200 flex items-center gap-1.5 text-[11px]">
                <button
                  type="button"
                  onClick={() => setFilterTab('all')}
                  className={`px-2.5 py-1 rounded-md font-semibold transition-colors ${
                    filterTab === 'all'
                      ? 'bg-white text-jih-navy shadow-xs border border-slate-200'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Semua ({urgentRooms.length})
                </button>
                <button
                  type="button"
                  onClick={() => setFilterTab('critical')}
                  className={`px-2.5 py-1 rounded-md font-semibold transition-colors flex items-center gap-1 ${
                    filterTab === 'critical'
                      ? 'bg-rose-600 text-white shadow-xs'
                      : 'text-rose-700 hover:bg-rose-50'
                  }`}
                >
                  <span>Level 4 Kritis ({criticalCount})</span>
                </button>
              </div>

              {/* Daftar Item Notifikasi */}
              <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                {displayList.length === 0 ? (
                  <div className="p-6 text-center text-xs text-slate-500">
                    Tidak ada notifikasi aktif pada kategori ini.
                  </div>
                ) : (
                  displayList.map((room) => {
                    const isCritical = room.riskLevel === 4;

                    return (
                      <div
                        key={room.id}
                        onClick={() => handleOpenNotificationItem(room.scenarioId, room.id)}
                        className={`p-3.5 transition-colors cursor-pointer hover:bg-slate-50 flex items-start gap-3 ${
                          isCritical ? 'bg-rose-50/20' : ''
                        }`}
                      >
                        <div
                          className={`p-1.5 rounded-lg shrink-0 mt-0.5 ${
                            isCritical
                              ? 'bg-rose-100 text-rose-700'
                              : 'bg-orange-100 text-orange-700'
                          }`}
                        >
                          {isCritical ? (
                            <ShieldAlert className="w-4 h-4" />
                          ) : (
                            <AlertTriangle className="w-4 h-4" />
                          )}
                        </div>

                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-bold text-xs text-slate-900 truncate">
                              {room.roomNumber}
                            </span>
                            <span
                              className={`text-[9px] font-bold px-1.5 py-0.2 rounded border ${
                                isCritical
                                  ? 'bg-rose-100 text-rose-800 border-rose-200'
                                  : 'bg-orange-100 text-orange-800 border-orange-200'
                              }`}
                            >
                              {isCritical ? 'Kritis (< 5 mnt)' : 'Siaga (< 15 mnt)'}
                            </span>
                          </div>

                          <p className="text-[11px] font-semibold text-slate-800 mt-0.5 leading-snug">
                            {room.criticalFlag}
                          </p>

                          <p className="text-[10px] text-slate-500 mt-1 truncate">
                            {room.urgentActionNeeded}
                          </p>

                          <div className="flex items-center justify-between mt-2 pt-1.5 border-t border-slate-100 text-[10px] text-slate-500">
                            <span className="flex items-center gap-1 font-medium">
                              <Clock className="w-3 h-3 text-slate-400" />
                              <span>{room.timeElapsedMinutes} mnt lalu</span>
                            </span>

                            <span className="font-semibold text-jih-blue flex items-center gap-0.5">
                              <span>Buka SBAR</span>
                              <ArrowRight className="w-3 h-3" />
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Footer Notifikasi */}
              <div className="p-2.5 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs">
                <button
                  type="button"
                  onClick={() => {
                    setIsNotificationOpen(false);
                    onNavigate('dashboard');
                  }}
                  className="px-2.5 py-1 text-slate-700 hover:text-jih-blue font-semibold inline-flex items-center gap-1"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  <span>Papan Pemantauan Bangsal</span>
                </button>

                <button
                  type="button"
                  onClick={() => setIsNotificationOpen(false)}
                  className="px-2.5 py-1 rounded-md bg-white border border-slate-200 text-slate-600 hover:bg-slate-100 font-medium text-[11px]"
                >
                  Tutup
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Pengguna Ringkas */}
        {currentUser && (
          <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
            <div className="w-8 h-8 rounded-full bg-jih-navy text-white flex items-center justify-center font-bold text-xs shrink-0">
              {currentUser.name
                .split(' ')
                .map((n) => n[0])
                .filter((_, i) => i < 2)
                .join('')}
            </div>
            <div className="hidden xl:block leading-tight text-left">
              <p className="text-xs font-bold text-slate-900 truncate max-w-[140px]">
                {currentUser.name}
              </p>
              <p className="text-[11px] text-slate-600 truncate max-w-[140px]">
                {currentUser.role}
              </p>
            </div>
          </div>
        )}
      </div>
    </header>
  );
};
