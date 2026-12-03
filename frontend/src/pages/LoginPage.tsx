import React, { useState } from 'react';
import { LogIn, User, FlaskConical, Stethoscope, CheckCircle2 } from 'lucide-react';
import { useAuth, DEMO_USERS } from '../context/AuthContext';
import { HospitalLogo } from '../components/common/HospitalLogo';

export const LoginPage: React.FC = () => {
  const { loginAs } = useAuth();
  const [selectedRole, setSelectedRole] = useState<'nurse' | 'laboran'>('nurse');

  const nurseUsers = DEMO_USERS.filter((u) => u.roleType === 'nurse');
  const laboranUsers = DEMO_USERS.filter((u) => u.roleType === 'laboran');
  const roleUsers = selectedRole === 'laboran' ? laboranUsers : nurseUsers;

  const [selectedUserId, setSelectedUserId] = useState<string>(nurseUsers[0]?.id || 'user-01');

  const activeAccount =
    roleUsers.find((u) => u.id === selectedUserId) || roleUsers[0] || DEMO_USERS[0];

  const handleRoleChange = (role: 'nurse' | 'laboran') => {
    setSelectedRole(role);
    const list = role === 'laboran' ? laboranUsers : nurseUsers;
    if (list[0]) {
      setSelectedUserId(list[0].id);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loginAs(activeAccount);
  };

  const isLaboran = selectedRole === 'laboran';

  return (
    <div className="min-h-screen w-full bg-slate-900 flex flex-col justify-center items-center p-4 sm:p-6 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-jih-navy to-slate-950">
      <div className="max-w-lg w-full bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden">
        {/* Header Biru Navy */}
        <div className="bg-jih-navy p-6 text-white text-center border-b border-jih-navy-light/40">
          <div className="flex justify-center mb-3">
            <HospitalLogo variant="dark" />
          </div>
          <h1 className="text-lg font-bold tracking-tight">
            Sistem Panduan Klinis Keperawatan & Prediksi Risiko ML
          </h1>
          <p className="text-xs text-blue-100 mt-1">
            RS JIH Purwokerto • Integrasi Dataset MIMIC-IV Demo & HistGradientBoosting
          </p>
        </div>

        {/* Form Login */}
        <form onSubmit={handleSubmit} className="p-6 space-y-5">
          <div>
            <label className="block text-sm font-bold text-slate-800 mb-2.5">
              1. Pilih Peran Masuk:
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3" role="radiogroup" aria-label="Pilihan Peran">
              <button
                type="button"
                role="radio"
                aria-checked={!isLaboran}
                onClick={() => handleRoleChange('nurse')}
                className={`p-4 rounded-xl border text-left transition-all ${
                  !isLaboran
                    ? 'border-jih-blue bg-blue-50/90 shadow-xs ring-2 ring-jih-blue text-jih-navy'
                    : 'border-slate-300 hover:border-slate-400 hover:bg-slate-50 text-slate-800'
                }`}
              >
                <div className="w-9 h-9 rounded-lg bg-jih-blue text-white flex items-center justify-center mb-2">
                  <Stethoscope className="w-5 h-5" aria-hidden="true" />
                </div>
                <p className="text-sm font-bold leading-tight">Perawat Bangsal</p>
                <p className="text-xs text-slate-600 mt-1 leading-snug">
                  Pantau risiko pasien, tindakan mandiri & eskalasi SBAR
                </p>
              </button>

              <button
                type="button"
                role="radio"
                aria-checked={isLaboran}
                onClick={() => handleRoleChange('laboran')}
                className={`p-4 rounded-xl border text-left transition-all ${
                  isLaboran
                    ? 'border-amber-600 bg-amber-50/90 shadow-xs ring-2 ring-amber-600 text-amber-950'
                    : 'border-slate-300 hover:border-slate-400 hover:bg-slate-50 text-slate-800'
                }`}
              >
                <div className="w-9 h-9 rounded-lg bg-amber-600 text-white flex items-center justify-center mb-2">
                  <FlaskConical className="w-5 h-5" aria-hidden="true" />
                </div>
                <p className="text-sm font-bold leading-tight">Petugas Laborat (LIS)</p>
                <p className="text-xs text-slate-600 mt-1 leading-snug">
                  Entri nilai lab, prediksi risiko ML & kirim ke bangsal
                </p>
              </button>
            </div>
          </div>

          {/* Pilihan Akun Spesifik */}
          <div>
            <label htmlFor="account-select" className="block text-sm font-bold text-slate-800 mb-1.5">
              2. Pilih Akun Petugas:
            </label>
            <select
              id="account-select"
              value={activeAccount.id}
              onChange={(e) => setSelectedUserId(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-jih-blue"
            >
              {roleUsers.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.name} ({u.shift.split('(')[0].trim()})
                </option>
              ))}
            </select>
          </div>

          {/* Ringkasan Hak Akses Peran */}
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-2.5 text-xs text-slate-700">
            <div className="flex items-center gap-3 pb-2 border-b border-slate-200">
              <div className="w-9 h-9 rounded-full bg-slate-200 text-slate-800 flex items-center justify-center font-bold shrink-0">
                <User className="w-4 h-4" aria-hidden="true" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="font-bold text-sm text-slate-900 truncate">{activeAccount.name}</p>
                <p className="text-xs text-slate-600 truncate">
                  {activeAccount.role} • {activeAccount.ward}
                </p>
              </div>
            </div>

            <div className="space-y-1">
              <p className="font-bold text-slate-800">Kemampuan Utama Peran Ini:</p>
              {isLaboran ? (
                <ul className="space-y-1 text-slate-700">
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                    <span>Input hasil pemeriksaan lab & jalankan prediksi risiko ML otomatis</span>
                  </li>
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                    <span>Kirim alert kritis ke bangsal perawat, normalkan, atau bersihkan ruang normal</span>
                  </li>
                </ul>
              ) : (
                <ul className="space-y-1 text-slate-700">
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-jih-blue shrink-0" />
                    <span>Pantau prioritas Level 1-4 & kamar asuhan sesuai shift aktif</span>
                  </li>
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-jih-blue shrink-0" />
                    <span>Jalankan tindakan mandiri terotorisasi & salin laporan SBAR ke DPJP</span>
                  </li>
                </ul>
              )}
            </div>
          </div>

          <button
            type="submit"
            className={`w-full py-3 px-4 rounded-xl text-white font-bold text-sm shadow-sm transition-all flex items-center justify-center gap-2 ${
              isLaboran
                ? 'bg-amber-600 hover:bg-amber-700'
                : 'bg-jih-blue hover:bg-jih-blue-hover'
            }`}
          >
            <LogIn className="w-4 h-4" />
            <span>Masuk Sebagai {isLaboran ? 'Petugas Laborat' : 'Perawat'}</span>
          </button>
        </form>

        <div className="bg-slate-50 py-3 px-4 border-t border-slate-200 text-center text-xs text-slate-600">
          Rumah Sakit JIH Purwokerto • Clinical Decision Support System
        </div>
      </div>
    </div>
  );
};
