import React from 'react';
import {
  Cpu,
  CheckCircle2,
  Sliders,
  BarChart3,
  RefreshCw,
  AlertTriangle
} from 'lucide-react';
import { useClinical } from '../context/ClinicalContext';

const formatPct = (val?: number) => {
  if (typeof val !== 'number' || Number.isNaN(val)) return '-';
  return `${(val * 100).toFixed(2)}%`;
};

export const ModelManagerPage: React.FC = () => {
  const { mlMetrics, mlConnected, backendConnected, isLoading, refreshData } = useClinical();

  const holdoutList = mlMetrics?.holdout_comparison || [];
  const tunedMetrics = holdoutList[holdoutList.length - 1];
  const cvSummary = mlMetrics?.five_fold_cv_summary || [];
  const bestParams = mlMetrics?.best_hyperparameters || {};

  return (
    <div className="space-y-6">
      {/* Header Panel Evaluasi Model ML */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 sm:p-6 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <Cpu className="w-5 h-5 text-jih-blue shrink-0" aria-hidden="true" />
            <h2 className="text-base sm:text-lg font-bold text-jih-navy">
              Evaluasi & Validasi Model Machine Learning Klinis
            </h2>
            <span
              className={`text-xs font-semibold px-2.5 py-0.5 rounded-md border ${
                mlConnected
                  ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                  : 'bg-amber-50 text-amber-800 border-amber-200'
              }`}
            >
              {mlConnected ? 'ML Inference API (:8000) Aktif' : 'Data Laporan Tersimpan (.json)'}
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
            Model produksi aktif: <strong className="text-slate-900">{mlMetrics?.selected_production_model || 'HistGradientBoosting (Tuned)'}</strong> • Dilatih dari dataset publik <strong>MIMIC-IV Demo v2.2</strong> (3.011 episode dari 100 pasien unik, 24 fitur klinis murni, split berbasis <code className="font-mono bg-slate-100 px-1 rounded">subject_id</code>).
          </p>
        </div>

        <button
          type="button"
          onClick={() => void refreshData()}
          disabled={isLoading}
          className="px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 border border-slate-300 text-slate-800 text-xs font-bold inline-flex items-center gap-1.5 self-start md:self-auto shrink-0 transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Muat Ulang Metrik</span>
        </button>
      </div>

      {!backendConnected && !mlMetrics && (
        <div className="bg-rose-50 border border-rose-300 rounded-xl p-4 text-xs sm:text-sm text-rose-950 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" aria-hidden="true" />
          <div>
            <p className="font-bold">Laporan Metrik Belum Terjangkau</p>
            <p className="text-rose-800 mt-0.5">
              Aktifkan terminal <code className="font-mono bg-rose-100 px-1.5 py-0.5 rounded">npm run ml</code> dan <code className="font-mono bg-rose-100 px-1.5 py-0.5 rounded">npm run backend</code> untuk mengambil metrik langsung dari model ML.
            </p>
          </div>
        </div>
      )}

      {/* Metrik Uji Holdout Model Terpilih */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-slate-600 mb-1">
            Akurasi Data Uji (Holdout 599)
          </div>
          <div className="text-2xl font-bold text-slate-950">
            {formatPct(tunedMetrics?.accuracy)}
          </div>
          <p className="text-xs text-slate-600 mt-1.5 leading-snug">
            Proporsi seluruh prediksi level 1 s.d. 4 yang tepat pada pasien uji yang belum pernah dilihat model.
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-slate-600 mb-1">
            Macro F1-Score (Holdout)
          </div>
          <div className="text-2xl font-bold text-jih-blue">
            {formatPct(tunedMetrics?.macro_f1)}
          </div>
          <p className="text-xs text-slate-600 mt-1.5 leading-snug">
            Rata-rata berimbang F1 across semua 4 level risiko agar kelas minoritas tetap bobotnya setara.
          </p>
        </div>

        <div className="bg-white rounded-xl border border-rose-200 bg-rose-50/30 p-4 shadow-xs">
          <div className="text-xs font-bold text-rose-900 mb-1">
            Recall Level 4 (Kasus Kritis)
          </div>
          <div className="text-2xl font-bold text-rose-700">
            {formatPct(tunedMetrics?.recall_level_4)}
          </div>
          <p className="text-xs text-rose-900 mt-1.5 leading-snug">
            Kemampuan menangkap kasus mengancam nyawa (target &lt; 5 menit) tanpa terlewat ke level bawah.
          </p>
        </div>

        <div className="bg-white rounded-xl border border-orange-200 bg-orange-50/30 p-4 shadow-xs">
          <div className="text-xs font-bold text-orange-950 mb-1">
            Recall Level 3 (Risiko Tinggi)
          </div>
          <div className="text-2xl font-bold text-orange-700">
            {formatPct(tunedMetrics?.recall_level_3)}
          </div>
          <p className="text-xs text-orange-950 mt-1.5 leading-snug">
            Deteksi kasus siaga eskalasi &lt; 15 menit (hiperglikemia berat, trombositopenia, laktat tinggi).
          </p>
        </div>
      </div>

      {/* Tabel 5-Fold Cross-Validation 3 Algoritma */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
        <div className="p-4 sm:p-5 border-b border-slate-200 bg-slate-50">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-jih-blue shrink-0" aria-hidden="true" />
            <h3 className="text-sm sm:text-base font-bold text-jih-navy">
              Perbandingan 3 Algoritma Klasifikasi (5-Fold StratifiedGroupKFold Cross-Validation)
            </h3>
          </div>
          <p className="text-xs text-slate-600 mt-1">
            Pengujian silang 5 lipatan dikelompokkan berdasarkan <code className="font-mono bg-white px-1 border border-slate-200 rounded">subject_id</code> sehingga episode pasien yang sama tidak pernah bocor antara data latih dan data uji.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs sm:text-sm text-slate-800">
            <thead className="bg-slate-100 text-slate-700 font-bold text-xs border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Algoritma Kandidat</th>
                <th className="py-3 px-4">Akurasi Mean (± Std)</th>
                <th className="py-3 px-4">Macro F1 Mean (± Std)</th>
                <th className="py-3 px-4">Mean Recall L3</th>
                <th className="py-3 px-4">Mean Recall L4</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {cvSummary.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 px-4 text-center text-xs text-slate-600">
                    Data hasil 5-Fold CV belum termuat. Jalankan backend Golang dan muat ulang halaman.
                  </td>
                </tr>
              ) : (
                cvSummary.map((row) => {
                  const isSelected = (mlMetrics?.selected_production_model || 'HistGradientBoosting')
                    .toLowerCase()
                    .includes(row.model.toLowerCase());
                  return (
                  <tr
                    key={row.model}
                    className={isSelected ? 'bg-blue-50/50 font-semibold' : 'hover:bg-slate-50'}
                  >
                    <td className="py-3 px-4 text-slate-900">
                      <div className="flex items-center gap-2">
                        <span>{row.model}</span>
                        {isSelected && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-bold bg-jih-blue text-white px-2 py-0.5 rounded">
                            <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                            <span>Terpilih</span>
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-4 font-mono text-xs sm:text-sm">
                      {formatPct(row.accuracy_mean)} ± {formatPct(row.accuracy_std)}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs sm:text-sm font-bold text-jih-blue">
                      {formatPct(row.macro_f1_mean)} ± {formatPct(row.macro_f1_std)}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs sm:text-sm">
                      {formatPct(row.recall_l3_mean)}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs sm:text-sm">
                      {formatPct(row.recall_l4_mean)}
                    </td>
                  </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Hyperparameter Tuning & Holdout Before vs After */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-jih-blue shrink-0" aria-hidden="true" />
            <h3 className="text-sm sm:text-base font-bold text-slate-900">
              Hyperparameter Terbaik (RandomizedSearchCV 3-Fold Inner CV)
            </h3>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Pencarian acak 10 kombinasi pada data latih menghasilkan Inner CV Macro F1 sebesar{' '}
            <strong className="text-slate-900 font-mono">
              {formatPct(mlMetrics?.best_inner_cv_macro_f1)}
            </strong>{' '}
            dengan setelan terpilih:
          </p>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            {Object.entries(bestParams).map(([key, val]) => (
              <div
                key={key}
                className="bg-slate-50 border border-slate-200 rounded-lg p-3"
              >
                <div className="text-[11px] font-mono text-slate-600 truncate" title={key}>
                  {key}
                </div>
                <div className="text-sm font-bold font-mono text-slate-950 mt-0.5">
                  {val === null ? 'None' : String(val)}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
          <h3 className="text-sm sm:text-base font-bold text-slate-900">
            Peningkatan Performa: Baseline vs Tuned (Holdout 599 Episode)
          </h3>

          <div className="overflow-x-auto border border-slate-200 rounded-lg">
            <table className="w-full text-left text-xs text-slate-800">
              <thead className="bg-slate-100 text-slate-700 font-bold border-b border-slate-200">
                <tr>
                  <th className="py-2.5 px-3">Versi Model</th>
                  <th className="py-2.5 px-3">Akurasi</th>
                  <th className="py-2.5 px-3">Macro F1</th>
                  <th className="py-2.5 px-3">Recall L3</th>
                  <th className="py-2.5 px-3">Recall L4</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {holdoutList.map((item) => (
                  <tr key={item.versi}>
                    <td className="py-2.5 px-3 font-semibold text-slate-900">{item.versi}</td>
                    <td className="py-2.5 px-3 font-mono">{formatPct(item.accuracy)}</td>
                    <td className="py-2.5 px-3 font-mono font-bold text-jih-blue">
                      {formatPct(item.macro_f1)}
                    </td>
                    <td className="py-2.5 px-3 font-mono">{formatPct(item.recall_level_3)}</td>
                    <td className="py-2.5 px-3 font-mono font-bold text-rose-700">
                      {formatPct(item.recall_level_4)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="text-xs text-slate-600 leading-relaxed bg-slate-50 border border-slate-200 rounded-lg p-3">
            Setelah hyperparameter tuning, <strong>Recall Level 4 Kritis</strong> naik signifikan dan <strong>Macro F1</strong> meningkat tanpa kebocoran pasien antara data latih dan uji.
          </p>
        </div>
      </div>
    </div>
  );
};
