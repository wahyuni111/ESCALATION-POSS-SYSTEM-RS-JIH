import React, { useState } from 'react';
import {
  Settings,
  History,
  ShieldCheck,
  Eye,
  Type,
  BellRing,
  Info
} from 'lucide-react';
import { DUMMY_AUDIT_LOGS } from '../data/dummyAudit';
import { RiskBadge } from '../components/common/RiskBadge';
import { useClinical } from '../context/ClinicalContext';

export const SettingsPage: React.FC = () => {
  const { uiPrefs, updateUiPrefs } = useClinical();
  const [auditSearch, setAuditSearch] = useState('');

  const filteredLogs = DUMMY_AUDIT_LOGS.filter(
    (log) =>
      log.nurseName.toLowerCase().includes(auditSearch.toLowerCase()) ||
      log.scenarioTitle.toLowerCase().includes(auditSearch.toLowerCase()) ||
      log.ward.toLowerCase().includes(auditSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header Pengaturan & Audit */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
        <div className="flex items-center gap-2">
          <Settings className="w-5 h-5 text-jih-blue" aria-hidden="true" />
          <h2 className="text-base sm:text-lg font-bold text-jih-navy">
            Pengaturan Tampilan Ruang Jaga & Log Audit
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 mt-1">
          Perubahan ukuran huruf dan mode kontras tinggi langsung diterapkan ke seluruh halaman dashboard dan panduan perawat.
        </p>
      </div>

      {/* Preferensi Tampilan Ruang Jaga (Aktif Global) */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
        <h3 className="text-sm sm:text-base font-bold text-slate-900 flex items-center gap-2">
          <Eye className="w-4 h-4 text-jih-blue" aria-hidden="true" />
          <span>Preferensi Keterbacaan Ruang Jaga (Nurse Station)</span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-1">
          {/* Opsi Ukuran Teks */}
          <div className="border border-slate-200 rounded-xl p-4 bg-slate-50 space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-900">
              <Type className="w-4 h-4 text-slate-700" aria-hidden="true" />
              <span>Ukuran Teks Global</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Pilih mode Besar agar seluruh kartu pasien, nilai lab, dan SBAR lebih mudah dibaca di monitor meja jaga.
            </p>
            <div className="flex items-center gap-2 pt-1">
              <button
                type="button"
                onClick={() => updateUiPrefs({ fontSize: 'standard' })}
                className={`flex-1 py-2 px-2.5 rounded-lg text-xs font-bold transition-colors ${
                  uiPrefs.fontSize === 'standard'
                    ? 'bg-jih-navy text-white'
                    : 'bg-white border border-slate-300 text-slate-800 hover:bg-slate-100'
                }`}
              >
                Standar
              </button>
              <button
                type="button"
                onClick={() => updateUiPrefs({ fontSize: 'large' })}
                className={`flex-1 py-2 px-2.5 rounded-lg text-xs font-bold transition-colors ${
                  uiPrefs.fontSize === 'large'
                    ? 'bg-jih-navy text-white'
                    : 'bg-white border border-slate-300 text-slate-800 hover:bg-slate-100'
                }`}
              >
                Besar (+12.5%)
              </button>
            </div>
          </div>

          {/* Opsi Mode Kontras Tinggi */}
          <div className="border border-slate-200 rounded-xl p-4 bg-slate-50 space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-900">
              <ShieldCheck className="w-4 h-4 text-slate-700" aria-hidden="true" />
              <span>Kontras Tinggi (WCAG AA)</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Mempertegas batas kartu dan mempergelap teks sekunder di layar dengan pencahayaan terang.
            </p>
            <button
              type="button"
              onClick={() => updateUiPrefs({ highContrast: !uiPrefs.highContrast })}
              className={`w-full py-2 px-3 rounded-lg text-xs font-bold transition-colors ${
                uiPrefs.highContrast
                  ? 'bg-emerald-700 text-white'
                  : 'bg-white border border-slate-300 text-slate-800 hover:bg-slate-100'
              }`}
            >
              {uiPrefs.highContrast ? 'Kontras Tinggi: Aktif' : 'Kontras Standar (Aktifkan)'}
            </button>
          </div>

          {/* Opsi Notifikasi Suara */}
          <div className="border border-slate-200 rounded-xl p-4 bg-slate-50 space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-900">
              <BellRing className="w-4 h-4 text-slate-700" aria-hidden="true" />
              <span>Preferensi Siaga Level 4</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Menyimpan status kesiagaan notifikasi bila terdeteksi hasil kritis baru di bangsal.
            </p>
            <button
              type="button"
              onClick={() => updateUiPrefs({ soundAlerts: !uiPrefs.soundAlerts })}
              className={`w-full py-2 px-3 rounded-lg text-xs font-bold transition-colors ${
                uiPrefs.soundAlerts
                  ? 'bg-jih-blue text-white'
                  : 'bg-white border border-slate-300 text-slate-800 hover:bg-slate-100'
              }`}
            >
              {uiPrefs.soundAlerts ? 'Siaga Aktif' : 'Disenyapkan'}
            </button>
          </div>
        </div>
      </div>

      {/* Tabel Log Audit Kepatuhan Akses Panduan */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
        <div className="p-4 sm:p-5 border-b border-slate-200 bg-slate-50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h3 className="text-sm sm:text-base font-bold text-jih-navy flex items-center gap-2">
              <History className="w-4 h-4 text-jih-blue" aria-hidden="true" />
              <span>Contoh Log Audit Telaah Panduan Klinis</span>
            </h3>
            <p className="text-xs text-slate-600 mt-0.5">
              Ilustrasi pencatatan kepatuhan perawat saat meninjau panduan dan format pelaporan SBAR.
            </p>
          </div>

          <input
            type="text"
            value={auditSearch}
            onChange={(e) => setAuditSearch(e.target.value)}
            placeholder="Saring nama perawat / skenario..."
            className="px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs text-slate-900 placeholder:text-slate-500 outline-none focus:border-jih-blue w-full sm:w-64"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-800">
            <thead className="bg-slate-100 text-slate-700 font-bold uppercase tracking-wider text-xs border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Waktu Akses</th>
                <th className="py-3 px-4">Nama Perawat</th>
                <th className="py-3 px-4">Unit / Bangsal</th>
                <th className="py-3 px-4">Jenis Aktivitas</th>
                <th className="py-3 px-4">Skenario Klinis</th>
                <th className="py-3 px-4">Level Risiko</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {filteredLogs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono text-xs text-slate-600 whitespace-nowrap">
                    {log.timestamp}
                  </td>
                  <td className="py-3 px-4 font-semibold text-slate-900 whitespace-nowrap">
                    {log.nurseName}
                  </td>
                  <td className="py-3 px-4 text-slate-700 whitespace-nowrap">
                    {log.ward}
                  </td>
                  <td className="py-3 px-4">
                    <span className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded text-xs font-medium border border-slate-200">
                      {log.actionType}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-medium text-slate-900">
                    {log.scenarioTitle}
                  </td>
                  <td className="py-3 px-4">
                    <RiskBadge level={log.riskLevel} size="sm" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Informasi Sistem */}
      <div className="bg-slate-100 border border-slate-200 rounded-xl p-4 text-xs text-slate-700 space-y-1 leading-relaxed">
        <div className="font-bold text-slate-900 flex items-center gap-1.5">
          <Info className="w-4 h-4 text-jih-blue" aria-hidden="true" />
          <span>Informasi Arsitektur Sistem</span>
        </div>
        <p>
          <strong>JIH CareGuide (Clinical Decision Support for Nurses)</strong> • Integrasi MIMIC-IV Demo v2.2 & HistGradientBoosting (Tuned).
        </p>
        <p>
          Stack terintegrasi: Frontend React 18 + TypeScript + Tailwind CSS, Backend Golang Clean Architecture (:8080), dan Layanan Prediksi Python scikit-learn (:8000).
        </p>
      </div>
    </div>
  );
};
