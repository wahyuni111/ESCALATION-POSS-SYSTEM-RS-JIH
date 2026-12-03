import React, { useState } from 'react';
import {
  AlertTriangle,
  Printer,
  PhoneCall,
  Copy,
  Check,
  Stethoscope,
  UserCheck,
  CheckSquare,
  Square
} from 'lucide-react';
import { DUMMY_GUIDELINES } from '../data/dummyGuidelines';
import { DUMMY_SCENARIOS } from '../data/dummyScenarios';
import { RiskBadge } from '../components/common/RiskBadge';
import { useClinical } from '../context/ClinicalContext';
import { useAuth } from '../context/AuthContext';
import { SbarStep } from '../types/clinical';

interface GuidelinePageProps {
  scenarioId: string;
  onSelectScenario: (scenarioId: string) => void;
}

export const GuidelinePage: React.FC<GuidelinePageProps> = ({
  scenarioId,
  onSelectScenario
}) => {
  const { rooms, selectedRoomId, setSelectedRoomId } = useClinical();
  const { currentUser } = useAuth();
  const [copied, setCopied] = useState(false);
  const [checkedSteps, setCheckedSteps] = useState<Record<number, boolean>>({});

  const activeRoom =
    rooms.find((r) => r.id === selectedRoomId) ||
    rooms.find((r) => r.scenarioId === scenarioId) ||
    null;

  const resolvedScenarioId = activeRoom ? activeRoom.scenarioId : scenarioId;
  const guideline =
    DUMMY_GUIDELINES[resolvedScenarioId] || DUMMY_GUIDELINES['sc-01'];
  const scenario =
    DUMMY_SCENARIOS.find((s) => s.id === guideline.scenarioId) || DUMMY_SCENARIOS[0];

  const nurseName = currentUser?.name || guideline.doctorInCharge;
  const effectiveDoctor = activeRoom?.doctorInCharge || guideline.doctorInCharge;

  // Sesuaikan kalimat Situation (S) dan Background (B) agar mencerminkan pasien MIMIC-IV & perawat yang login
  const dynamicSbar: SbarStep[] = guideline.sbar.map((item) => {
    if (!activeRoom) return item;

    if (item.code === 'S') {
      return {
        ...item,
        content: `Lapor Dokter, saya ${nurseName} dari ${activeRoom.roomNumber} (${activeRoom.wardName}). ${activeRoom.patientInitials} (${activeRoom.ageGender}, RM ${activeRoom.rmNumber || '-'}) mengalami kondisi klinis ${activeRoom.criticalFlag}.`
      };
    }
    if (item.code === 'B') {
      return {
        ...item,
        content: `Diagnosis ICD utama pasien: ${activeRoom.currentDiagnosis}. Nomor Lab: ${activeRoom.noLab || '-'}. Klasifikasi ML (${activeRoom.mlModelUsed || 'CDSS'}): Level ${activeRoom.riskLevel}.`
      };
    }
    if (item.code === 'A') {
      return {
        ...item,
        content: `${activeRoom.urgentActionNeeded} Tindakan mandiri awal yang sudah berjalan: ${activeRoom.independentActionAllowed}`
      };
    }
    return item;
  });

  const handlePrint = () => {
    window.print();
  };

  const fullSbarText = dynamicSbar
    .map((item) => `[${item.code} - ${item.title}]\n${item.content}`)
    .join('\n\n');

  const handleCopySbar = () => {
    navigator.clipboard.writeText(fullSbarText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const toggleStep = (stepNumber: number) => {
    setCheckedSteps((prev) => ({ ...prev, [stepNumber]: !prev[stepNumber] }));
  };

  const getSbarBadgeColor = (code: string) => {
    switch (code) {
      case 'S':
        return 'bg-blue-700 text-white';
      case 'B':
        return 'bg-slate-800 text-white';
      case 'A':
        return 'bg-amber-700 text-white';
      case 'R':
        return 'bg-emerald-700 text-white';
      default:
        return 'bg-slate-800 text-white';
    }
  };

  const completedCount = guideline.immediateIndependentActions.filter(
    (act) => checkedSteps[act.step]
  ).length;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Selector Pasien Aktif / Skenario & Tombol Cetak */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-3 shadow-xs no-print">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 flex-1">
          <div>
            <label htmlFor="active-patient-select" className="block text-xs font-bold text-slate-700 mb-1">
              Konteks Pasien Aktif (MIMIC-IV):
            </label>
            <select
              id="active-patient-select"
              value={activeRoom?.id || ''}
              onChange={(e) => {
                const roomId = e.target.value || null;
                setSelectedRoomId(roomId);
                setCheckedSteps({});
                const chosen = rooms.find((r) => r.id === roomId);
                if (chosen) {
                  onSelectScenario(chosen.scenarioId);
                }
              }}
              className="w-full bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 text-xs font-semibold text-slate-900 outline-none focus:border-jih-blue cursor-pointer"
            >
              <option value="">-- Mode Protokol Umum (Tanpa Pasien Spesifik) --</option>
              {rooms.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.patientInitials} • {r.roomNumber} (Level {r.riskLevel})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="scenario-select" className="block text-xs font-bold text-slate-700 mb-1">
              Protokol Tindak Lanjut Klinis:
            </label>
            <select
              id="scenario-select"
              value={guideline.scenarioId}
              onChange={(e) => {
                setSelectedRoomId(null);
                setCheckedSteps({});
                onSelectScenario(e.target.value);
              }}
              className="w-full bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 text-xs font-semibold text-slate-900 outline-none focus:border-jih-blue cursor-pointer"
            >
              {DUMMY_SCENARIOS.map((s) => (
                <option key={s.id} value={s.id}>
                  [{s.code}] {s.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        <button
          onClick={handlePrint}
          className="px-4 py-2.5 rounded-lg bg-jih-blue hover:bg-jih-blue-hover text-white text-xs font-bold flex items-center justify-center gap-2 shadow-xs transition-colors shrink-0 self-start lg:self-end"
        >
          <Printer className="w-4 h-4" aria-hidden="true" />
          <span>Cetak Lembar Panduan</span>
        </button>
      </div>

      {/* Konteks Pasien Aktif (Bila Dipilih Dari Kartu Dashboard) */}
      {activeRoom && (
        <div className="bg-blue-50/70 border border-blue-200 rounded-xl p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center gap-2 flex-wrap">
              <UserCheck className="w-4 h-4 text-jih-blue shrink-0" aria-hidden="true" />
              <span className="text-sm font-bold text-jih-navy">
                {activeRoom.patientInitials} ({activeRoom.ageGender}) • {activeRoom.roomNumber}
              </span>
              <span className="font-mono text-xs font-bold bg-white text-slate-800 border border-slate-300 px-2 py-0.5 rounded">
                RM {activeRoom.rmNumber || '-'}
              </span>
            </div>
            <p className="text-xs sm:text-sm text-slate-800 leading-relaxed">
              <strong>Diagnosis ICD:</strong> {activeRoom.currentDiagnosis}
            </p>
            <p className="text-xs text-slate-700">
              <strong>Hasil Lab:</strong> {activeRoom.criticalFlag} • <strong>DPJP:</strong> {effectiveDoctor}
            </p>
          </div>
          <div className="shrink-0">
            <RiskBadge level={activeRoom.riskLevel} size="md" />
          </div>
        </div>
      )}

      {/* Lembar Panduan Klinis Terpadu */}
      <article className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {/* Header Lembar Panduan */}
        <header className="p-5 sm:p-6 border-b border-slate-200 bg-slate-50/80">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-3">
            <div>
              <div className="flex items-center gap-2 mb-2 flex-wrap">
                <RiskBadge level={activeRoom?.riskLevel || guideline.riskLevel} size="md" />
                <span className="text-xs text-slate-700 font-mono font-semibold bg-white border border-slate-200 px-2 py-0.5 rounded">
                  Ref: {scenario.documentRef}
                </span>
              </div>
              <h1 className="text-lg sm:text-xl font-bold text-jih-navy leading-snug">
                Panduan Tindakan: {guideline.scenarioTitle}
              </h1>
            </div>

            <div className="text-left sm:text-right text-xs text-slate-700 shrink-0">
              <p>Pengesahan: <strong className="text-slate-900">{effectiveDoctor}</strong></p>
              <p className="text-xs text-slate-600 mt-0.5">{guideline.verifiedByCommittee}</p>
            </div>
          </div>

          {/* Kotak Nilai Kritis Pemicu */}
          <div className="bg-rose-50 border border-rose-200 rounded-lg p-3.5 text-xs sm:text-sm text-rose-950 flex items-center gap-2.5">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0" aria-hidden="true" />
            <div className="leading-relaxed">
              <span className="font-semibold text-rose-900">Nilai Kritis Pemicu: </span>
              <span className="font-bold">
                {activeRoom ? activeRoom.criticalFlag : guideline.criticalLabValue}
              </span>
            </div>
          </div>
        </header>

        {/* Isi Panduan Tunggal */}
        <div className="p-5 sm:p-6 space-y-8">
          {/* BAGIAN 1: TINDAKAN MANDIRI PERAWAT */}
          <section aria-labelledby="section-actions">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-200 mb-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-blue-50 text-jih-blue border border-blue-200 flex items-center justify-center shrink-0">
                  <Stethoscope className="w-4 h-4" aria-hidden="true" />
                </div>
                <h2 id="section-actions" className="text-sm sm:text-base font-bold text-slate-950">
                  1. Tindakan Mandiri Perawat (Checklist Sebelum Dokter Tiba)
                </h2>
              </div>
              <span className="text-xs font-bold text-jih-blue bg-blue-50 border border-blue-200 px-2.5 py-1 rounded-md self-start sm:self-auto">
                Selesai: {completedCount} / {guideline.immediateIndependentActions.length} Langkah
              </span>
            </div>

            <div className="space-y-3">
              {guideline.immediateIndependentActions.map((act) => {
                const isDone = Boolean(checkedSteps[act.step]);
                return (
                  <button
                    key={act.step}
                    type="button"
                    onClick={() => toggleStep(act.step)}
                    className={`w-full text-left flex items-start gap-3.5 p-4 rounded-xl border transition-colors ${
                      isDone
                        ? 'border-emerald-300 bg-emerald-50/50'
                        : 'border-slate-200 bg-slate-50/70 hover:bg-slate-100/70'
                    }`}
                  >
                    <span className="mt-0.5 text-jih-blue shrink-0">
                      {isDone ? (
                        <CheckSquare className="w-5 h-5 text-emerald-700" aria-hidden="true" />
                      ) : (
                        <Square className="w-5 h-5 text-slate-500" aria-hidden="true" />
                      )}
                    </span>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1 flex-wrap">
                        <span className="text-xs font-bold text-slate-600">
                          Langkah {act.step}
                        </span>
                        {act.isMandatory && (
                          <span className="text-xs bg-rose-100 text-rose-800 border border-rose-200 font-bold px-2 py-0.5 rounded">
                            Wajib Segera
                          </span>
                        )}
                      </div>
                      <p className={`font-bold text-sm leading-snug ${isDone ? 'line-through text-slate-600' : 'text-slate-950'}`}>
                        {act.action}
                      </p>
                      <p className="text-slate-700 leading-relaxed text-xs sm:text-[13px] mt-1">
                        <strong>Tujuan / Rasional:</strong> {act.rationale}
                      </p>
                    </div>
                  </button>
                );
              })}
            </div>
          </section>

          {/* BAGIAN 2: FORMAT PELAPORAN SBAR KE DOKTER */}
          <section aria-labelledby="section-sbar">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-200 mb-4">
              <div>
                <div className="flex items-center gap-2">
                  <div className="px-2 py-1 rounded-lg bg-emerald-700 text-white flex items-center justify-center font-bold text-xs">
                    SBAR
                  </div>
                  <h2 id="section-sbar" className="text-sm sm:text-base font-bold text-slate-950">
                    2. Naskah Pelaporan SBAR ke Dokter DPJP
                  </h2>
                </div>
                <p className="text-xs sm:text-sm text-slate-600 mt-1">
                  {activeRoom
                    ? `Teks SBAR otomatis menyesuaikan identitas Anda (${nurseName}) dan kondisi ${activeRoom.patientInitials}.`
                    : 'Gunakan kerangka 4 langkah ini saat menelepon dokter agar pelaporan ringkas dan tepat.'}
                </p>
              </div>

              <button
                onClick={handleCopySbar}
                className={`no-print px-3.5 py-2 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-colors self-start sm:self-auto shrink-0 ${
                  copied
                    ? 'bg-emerald-700 text-white'
                    : 'bg-jih-blue hover:bg-jih-blue-hover text-white'
                }`}
                title="Salin seluruh format SBAR ke clipboard"
              >
                {copied ? (
                  <>
                    <Check className="w-4 h-4 text-white" />
                    <span>Teks SBAR Tersalin!</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-4 h-4" />
                    <span>Salin Format SBAR</span>
                  </>
                )}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {dynamicSbar.map((step) => (
                <div
                  key={step.code}
                  className="rounded-xl border border-slate-200 bg-white p-4 flex flex-col justify-between space-y-3"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-2.5">
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-7 h-7 rounded-md flex items-center justify-center font-bold text-xs ${getSbarBadgeColor(
                            step.code
                          )}`}
                        >
                          {step.code}
                        </span>
                        <span className="font-bold text-sm text-slate-950">
                          {step.title}
                        </span>
                      </div>
                      <span className="text-xs text-slate-600 font-semibold">
                        {step.label}
                      </span>
                    </div>

                    <p className="text-sm text-slate-900 bg-slate-50 border border-slate-200 rounded-lg p-3 leading-relaxed font-medium">
                      "{step.content}"
                    </p>
                  </div>

                  <p className="text-xs text-slate-700 flex items-start gap-1.5">
                    <span className="font-bold text-slate-900 shrink-0">Panduan:</span>
                    <span>{step.instructions}</span>
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* BAGIAN 3: ALUR RESPON & KONTAK ESKALASI */}
          <section aria-labelledby="section-escalation">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-200 mb-3">
              <PhoneCall className="w-4 h-4 text-slate-800" aria-hidden="true" />
              <h2 id="section-escalation" className="text-sm sm:text-base font-bold text-slate-950">
                3. Alur Hubung Cepat Bila Dokter Berhalangan
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
              {guideline.escalationProtocol.map((esc) => (
                <div
                  key={esc.stage}
                  className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs flex flex-col justify-between space-y-2.5"
                >
                  <div>
                    <div className="font-bold text-sm text-slate-950 mb-1">
                      Tahap {esc.stage}: {esc.targetParty}
                    </div>
                    <p className="text-xs text-slate-700 leading-relaxed">
                      Bila tidak respons:{' '}
                      <span className="font-semibold text-slate-950">{esc.actionIfNoResponse}</span>
                    </p>
                  </div>
                  <div className="text-xs font-bold text-rose-800 bg-rose-50 border border-rose-200 rounded px-2.5 py-1 inline-block self-start">
                    Maksimal tunggu: {esc.timeThreshold}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* Footer Lembar Cetak */}
        <footer className="p-4 bg-slate-50 border-t border-slate-200 text-center text-xs text-slate-700 font-medium">
          Rumah Sakit JIH Purwokerto • Komite Medik & Keperawatan
        </footer>
      </article>
    </div>
  );
};
