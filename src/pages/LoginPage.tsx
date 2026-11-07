import React, { useState } from 'react';
import { LogIn, User, FlaskConical, Stethoscope } from 'lucide-react';
import { useAuth, DEMO_USERS } from '../context/AuthContext';
import { HospitalLogo } from '../components/common/HospitalLogo';

export const LoginPage: React.FC = () => {
  const { loginAs } = useAuth();
  const [selectedRole, setSelectedRole] = useState<'nurse' | 'laboran'>('nurse');

  const defaultNurse = DEMO_USERS.find((u) => u.roleType === 'nurse') || DEMO_USERS[0];
  const defaultLaboran = DEMO_USERS.find((u) => u.roleType === 'laboran') || DEMO_USERS[6];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loginAs(selectedRole === 'nurse' ? defaultNurse : defaultLaboran);
  };

  const isLaboran = selectedRole === 'laboran';

  return (
    <div className="min-h-screen w-full bg-slate-900 flex flex-col justify-center items-center p-4 sm:p-6 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-jih-navy to-slate-950">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden">
        {/* Header Biru Navy */}
        <div className="bg-jih-navy p-6 text-white text-center border-b border-jih-navy-light/40">
          <div className="flex justify-center mb-3">
            <HospitalLogo variant="dark" />
          </div>
          <h2 className="text-base font-bold tracking-tight">
            Sistem Panduan Klinis Keperawatan
          </h2>
          <p className="text-xs text-blue-200/80 mt-0.5">
            RS JIH Purwokerto
          </p>
        </div>

        {/* Form Login Ringkas & Bersih */}
        <form onSubmit={handleSubmit} className="p-6 space-y-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-2">
              Pilih Peran Masuk:
            </label>
            <div className="grid grid-cols-2 gap-3" role="radiogroup" aria-label="Pilihan Peran">
              {/* Opsi Perawat */}
              <button
                type="button"
                role="radio"
                aria-checked={!isLaboran}
                onClick={() => setSelectedRole('nurse')}
                className={`p-3.5 rounded-xl border text-left transition-all ${
                  !isLaboran
                    ? 'border-jih-blue bg-blue-50/80 shadow-xs ring-2 ring-jih-blue text-jih-navy'
                    : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50 text-slate-700'
                }`}
              >
                <div className="w-8 h-8 rounded-lg bg-jih-blue text-white flex items-center justify-center mb-2">
                  <Stethoscope className="w-4 h-4" aria-hidden="true" />
                </div>
                <p className="text-xs font-bold leading-tight">Perawat Bangsal</p>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Akses panduan & ruang jaga
                </p>
              </button>

              {/* Opsi Laboran */}
              <button
                type="button"
                role="radio"
                aria-checked={isLaboran}
                onClick={() => setSelectedRole('laboran')}
                className={`p-3.5 rounded-xl border text-left transition-all ${
                  isLaboran
                    ? 'border-amber-500 bg-amber-50/80 shadow-xs ring-2 ring-amber-500 text-amber-950'
                    : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50 text-slate-700'
                }`}
              >
                <div className="w-8 h-8 rounded-lg bg-amber-600 text-white flex items-center justify-center mb-2">
                  <FlaskConical className="w-4 h-4" aria-hidden="true" />
                </div>
                <p className="text-xs font-bold leading-tight">Petugas Laborat</p>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Input nilai kritis (LIS)
                </p>
              </button>
            </div>
          </div>

          <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs text-slate-600 flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center font-bold text-xs shrink-0">
              <User className="w-4 h-4" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-semibold text-slate-900 truncate">
                {isLaboran ? defaultLaboran.name : defaultNurse.name}
              </p>
              <p className="text-[11px] text-slate-500 truncate">
                {isLaboran ? defaultLaboran.ward : defaultNurse.ward}
              </p>
            </div>
          </div>

          {/* Tombol Masuk */}
          <button
            type="submit"
            className={`w-full py-2.5 px-4 rounded-xl text-white font-bold text-xs sm:text-sm shadow-sm transition-all flex items-center justify-center gap-2 ${
              isLaboran
                ? 'bg-amber-600 hover:bg-amber-700'
                : 'bg-jih-blue hover:bg-jih-blue-hover'
            }`}
          >
            <LogIn className="w-4 h-4" />
            <span>Masuk ke Sistem</span>
          </button>
        </form>

        {/* Footer Minimalis */}
        <div className="bg-slate-50 py-3 px-4 border-t border-slate-200 text-center text-[11px] text-slate-400">
          Rumah Sakit JIH Purwokerto
        </div>
      </div>
    </div>
  );
};
