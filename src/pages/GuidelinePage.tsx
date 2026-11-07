import React, { useState } from 'react';
import {
  FileCheck2,
  AlertTriangle,
  Printer,
  PhoneCall,
  Copy,
  Check,
  Stethoscope
} from 'lucide-react';
import { DUMMY_GUIDELINES } from '../data/dummyGuidelines';
import { DUMMY_SCENARIOS } from '../data/dummyScenarios';
import { RiskBadge } from '../components/common/RiskBadge';

interface GuidelinePageProps {
  scenarioId: string;
  onSelectScenario: (scenarioId: string) => void;
}

export const GuidelinePage: React.FC<GuidelinePageProps> = ({
  scenarioId,
  onSelectScenario
}) => {
  const [copied, setCopied] = useState(false);

  const guideline =
    DUMMY_GUIDELINES[scenarioId] || DUMMY_GUIDELINES['sc-01'];
  const scenario =
    DUMMY_SCENARIOS.find((s) => s.id === guideline.scenarioId) || DUMMY_SCENARIOS[0];

  const handlePrint = () => {
    window.print();
  };

  const fullSbarText = guideline.sbar
    .map((item) => `[${item.code} - ${item.title}]\n${item.content}`)
    .join('\n\n');

  const handleCopySbar = () => {
    navigator.clipboard.writeText(fullSbarText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const getSbarBadgeColor = (code: string) => {
    switch (code) {
      case 'S':
        return 'bg-blue-700 text-white';
      case 'B':
        return 'bg-slate-700 text-white';
      case 'A':
        return 'bg-amber-700 text-white';
      case 'R':
        return 'bg-emerald-700 text-white';
      default:
        return 'bg-slate-700 text-white';
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Selector Panduan & Tombol Cetak (Hanya tampil di layar, disembunyikan saat dicetak) */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs no-print">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <FileCheck2 className="w-5 h-5 text-jih-blue shrink-0" />
          <label htmlFor="scenario-select" className="text-xs font-semibold text-slate-700 shrink-0">
            Pilih Kasus Klinis:
          </label>
          <div className="relative flex-1 max-w-md">
            <select
              id="scenario-select"
              value={guideline.scenarioId}
              onChange={(e) => onSelectScenario(e.target.value)}
              className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 pr-8 text-xs font-semibold text-slate-800 outline-none cursor-pointer"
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
          className="px-4 py-2 rounded-lg bg-jih-blue hover:bg-jih-blue-hover text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-xs transition-colors shrink-0"
        >
          <Printer className="w-4 h-4" />
          <span>Cetak Lembar Panduan</span>
        </button>
      </div>

      {/* Lembar Panduan Klinis Terpadu (Single Unified Sheet) */}
      <article className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {/* Header Lembar Panduan */}
        <header className="p-5 sm:p-6 border-b border-slate-200 bg-slate-50/70">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-3">
            <div>
              <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                <RiskBadge level={guideline.riskLevel} size="md" />
                <span className="text-xs text-slate-500 font-mono">
                  Ref: {scenario.documentRef}
                </span>
              </div>
              <h1 className="text-base sm:text-xl font-bold text-jih-navy leading-snug">
                Panduan Tindakan: {guideline.scenarioTitle}
              </h1>
            </div>

            <div className="text-left sm:text-right text-xs text-slate-500 shrink-0">
              <p>Pengesahan: <strong>{guideline.doctorInCharge}</strong></p>
              <p className="text-[11px] text-slate-400 mt-0.5">{guideline.verifiedByCommittee}</p>
            </div>
          </div>

          {/* Kotak Nilai Kritis Pemicu */}
          <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 text-xs text-rose-950 flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
            <div className="leading-relaxed">
              <span className="font-semibold text-rose-900">Nilai Kritis Pemicu: </span>
              <span className="font-bold">{guideline.criticalLabValue}</span>
            </div>
          </div>
        </header>

        {/* Isi Panduan Tunggal: Bagian 1 & Bagian 2 */}
        <div className="p-5 sm:p-6 space-y-8">
          {/* BAGIAN 1: TINDAKAN MANDIRI PERAWAT */}
          <section aria-labelledby="section-actions">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 mb-4">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-blue-50 text-jih-blue flex items-center justify-center font-bold">
                  <Stethoscope className="w-4 h-4" />
                </div>
                <h2 id="section-actions" className="text-sm sm:text-base font-bold text-slate-900">
                  1. Tindakan Mandiri Perawat (Segera Dilakukan Sebelum Dokter Tiba)
                </h2>
              </div>
              <span className="text-[11px] text-slate-500 hidden sm:inline">
                Kewenangan mandiri tersertifikasi
              </span>
            </div>

            <div className="space-y-3">
              {guideline.immediateIndependentActions.map((act) => (
                <div
                  key={act.step}
                  className="flex items-start gap-3.5 p-3.5 rounded-lg border border-slate-200 bg-slate-50/60 hover:bg-slate-50 transition-colors"
                >
                  <span className="w-6 h-6 rounded-full bg-jih-navy text-white flex items-center justify-center font-bold text-xs shrink-0 mt-0.5">
                    {act.step}
                  </span>
                  <div className="flex-1 min-w-0 text-xs">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <p className="font-bold text-slate-900 text-xs sm:text-sm">
                        {act.action}
                      </p>
                      {act.isMandatory && (
                        <span className="text-[10px] bg-rose-100 text-rose-800 font-bold px-1.5 py-0.5 rounded">
                          Wajib Segera
                        </span>
                      )}
                    </div>
                    <p className="text-slate-600 leading-relaxed text-[11px] sm:text-xs">
                      <strong>Tujuan / Rasional:</strong> {act.rationale}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* BAGIAN 2: FORMAT PELAPORAN SBAR KE DOKTER */}
          <section aria-labelledby="section-sbar">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-200 mb-3">
              <div>
                <div className="flex items-center gap-2">
                  <div className="w-7 h-7 rounded-lg bg-emerald-50 text-emerald-800 flex items-center justify-center font-bold text-xs">
                    SBAR
                  </div>
                  <h2 id="section-sbar" className="text-sm sm:text-base font-bold text-slate-900">
                    2. Panduan Pelaporan SBAR ke Dokter DPJP
                  </h2>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  Gunakan kerangka 4 langkah ini saat menelepon dokter agar pelaporan tepat, ringkas, dan tidak ada informasi tertinggal.
                </p>
              </div>

              <button
                onClick={handleCopySbar}
                className={`no-print px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors self-start sm:self-auto shrink-0 ${
                  copied
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200'
                }`}
                title="Salin seluruh format SBAR ke clipboard"
              >
                {copied ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-white" />
                    <span>Teks SBAR Tersalin!</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Salin Format SBAR</span>
                  </>
                )}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {guideline.sbar.map((step) => (
                <div
                  key={step.code}
                  className="rounded-lg border border-slate-200 bg-white p-3.5 flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-6 h-6 rounded-md flex items-center justify-center font-bold text-xs ${getSbarBadgeColor(
                            step.code
                          )}`}
                        >
                          {step.code}
                        </span>
                        <span className="font-bold text-xs text-slate-900">
                          {step.title}
                        </span>
                      </div>
                      <span className="text-[10px] text-slate-400 font-medium">
                        {step.label}
                      </span>
                    </div>

                    <p className="text-xs text-slate-800 bg-slate-50 border border-slate-200/80 rounded-md p-2.5 leading-relaxed font-mono font-medium">
                      "{step.content}"
                    </p>
                  </div>

                  <p className="text-[11px] text-slate-500 mt-2 flex items-center gap-1">
                    <span className="font-semibold text-slate-600">Panduan:</span> {step.instructions}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* BAGIAN 3: ALUR RESPON & KONTAK ESKALASI */}
          <section aria-labelledby="section-escalation">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-200 mb-3">
              <PhoneCall className="w-4 h-4 text-slate-700" />
              <h2 id="section-escalation" className="text-xs sm:text-sm font-bold text-slate-900">
                3. Alur Hubung Cepat Bila Dokter Berhalangan
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {guideline.escalationProtocol.map((esc) => (
                <div
                  key={esc.stage}
                  className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between gap-1 mb-1">
                      <span className="font-bold text-slate-900">
                        Tahap {esc.stage}: {esc.targetParty}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600">
                      Bila tidak respons: <span className="font-semibold text-slate-800">{esc.actionIfNoResponse}</span>
                    </p>
                  </div>
                  <div className="mt-2 text-[10px] font-semibold text-rose-800 bg-rose-50 border border-rose-200 rounded px-2 py-0.5 inline-block self-start">
                    Maksimal tunggu: {esc.timeThreshold}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* Footer Lembar Cetak */}
        <footer className="p-4 bg-slate-50 border-t border-slate-200 text-center text-[11px] text-slate-500">
          Rumah Sakit JIH Purwokerto • Komite Medik & Keperawatan
        </footer>
      </article>
    </div>
  );
};
