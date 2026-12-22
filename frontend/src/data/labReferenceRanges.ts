export interface LabParameterMeta {
  key: string;
  label: string;
  defaultPanel: string;
  defaultUnit: string;
  allowedUnits: string[];
  specimen: string;
  aliases: string[];
  rangesByUnit: Record<string, string>;
  criticalNoteByUnit: Record<string, string>;
}

/**
 * Kamus resmi satuan dan rentang rujukan normal RS JIH Purwokerto (sinkron dengan
 * data/dictionaries/lab_reference_ranges.json dan ml/src/preprocessing.py).
 */
export const LAB_PARAMETER_DICTIONARY: LabParameterMeta[] = [
  {
    key: 'PO2',
    label: 'PO2 (Analisa Gas Darah)',
    defaultPanel: 'ANALISA GAS DARAH',
    defaultUnit: 'mm Hg',
    allowedUnits: ['mm Hg'],
    specimen: 'Darah Arteri',
    aliases: ['po2'],
    rangesByUnit: {
      'mm Hg': '80 - 100 mm Hg'
    },
    criticalNoteByUnit: {
      'mm Hg': 'Ambang kritis: < 55 mm Hg (L4)'
    }
  },
  {
    key: 'PCO2',
    label: 'PCO2 (Analisa Gas Darah)',
    defaultPanel: 'ANALISA GAS DARAH',
    defaultUnit: 'mm Hg',
    allowedUnits: ['mm Hg'],
    specimen: 'Darah Arteri',
    aliases: ['pco2'],
    rangesByUnit: {
      'mm Hg': '35 - 45 mm Hg'
    },
    criticalNoteByUnit: {
      'mm Hg': 'Ambang kritis: < 20 atau > 60 mm Hg (L4)'
    }
  },
  {
    key: 'pH',
    label: 'pH Darah (Analisa Gas Darah)',
    defaultPanel: 'ANALISA GAS DARAH',
    defaultUnit: 'pH unit',
    allowedUnits: ['pH unit'],
    specimen: 'Darah Arteri',
    aliases: ['ph', 'ph darah'],
    rangesByUnit: {
      'pH unit': '7.35 - 7.45 pH unit'
    },
    criticalNoteByUnit: {
      'pH unit': 'Ambang kritis: < 7.20 atau > 7.60 pH unit (L4)'
    }
  },
  {
    key: 'Kalium',
    label: 'Kalium (Elektrolit Serum)',
    defaultPanel: 'NATRIUM - KALIUM - KLORIDA',
    defaultUnit: 'mEq/L',
    allowedUnits: ['mEq/L', 'mmol/L'],
    specimen: 'Serum Darah',
    aliases: ['kalium', 'potassium'],
    rangesByUnit: {
      'mEq/L': '3.5 - 5.0 mEq/L',
      'mmol/L': '3.5 - 5.0 mmol/L'
    },
    criticalNoteByUnit: {
      'mEq/L': 'Ambang kritis: < 2.5 atau > 6.5 mEq/L (L4)',
      'mmol/L': 'Ambang kritis: < 2.5 atau > 6.5 mmol/L (L4)'
    }
  },
  {
    key: 'Natrium',
    label: 'Natrium (Elektrolit Serum)',
    defaultPanel: 'NATRIUM - KALIUM - KLORIDA',
    defaultUnit: 'mmol/L',
    allowedUnits: ['mmol/L', 'mEq/L'],
    specimen: 'Serum Darah',
    aliases: ['natrium', 'sodium'],
    rangesByUnit: {
      'mmol/L': '135 - 147 mmol/L',
      'mEq/L': '135 - 147 mEq/L'
    },
    criticalNoteByUnit: {
      'mmol/L': 'Ambang kritis: < 120 atau > 160 mmol/L (L4)',
      'mEq/L': 'Ambang kritis: < 120 atau > 160 mEq/L (L4)'
    }
  },
  {
    key: 'Glukosa Sewaktu',
    label: 'Glukosa Sewaktu (GDS)',
    defaultPanel: 'GLUKOSA SEWAKTU',
    defaultUnit: 'mg/dL',
    allowedUnits: ['mg/dL'],
    specimen: 'Plasma / Serum',
    aliases: ['glukosa sewaktu', 'glukosa', 'glucose', 'gds'],
    rangesByUnit: {
      'mg/dL': '70 - 140 mg/dL'
    },
    criticalNoteByUnit: {
      'mg/dL': 'Ambang kritis: < 50 atau > 450 mg/dL (L3)'
    }
  },
  {
    key: 'Laktat',
    label: 'Laktat Darah (Sepsis)',
    defaultPanel: 'LAKTAT DARAH',
    defaultUnit: 'mmol/L',
    allowedUnits: ['mmol/L'],
    specimen: 'Plasma Darah',
    aliases: ['laktat', 'lactate'],
    rangesByUnit: {
      'mmol/L': '0.5 - 2.0 mmol/L'
    },
    criticalNoteByUnit: {
      'mmol/L': 'Ambang kritis: > 3.0 mmol/L (L3)'
    }
  },
  {
    key: 'Trombosit',
    label: 'Trombosit (Hematologi)',
    defaultPanel: 'DARAH RUTIN',
    defaultUnit: '/uL',
    allowedUnits: ['/uL', '10^3/µL'],
    specimen: 'Darah EDTA',
    aliases: ['trombosit', 'platelet'],
    rangesByUnit: {
      '/uL': '150.000 - 450.000 /uL',
      '10^3/µL': '150 - 450 10^3/µL'
    },
    criticalNoteByUnit: {
      '/uL': 'Ambang kritis: < 20.000 /uL (L3)',
      '10^3/µL': 'Ambang kritis: < 20 10^3/µL (L3)'
    }
  },
  {
    key: 'Hemoglobin',
    label: 'Hemoglobin (Hb)',
    defaultPanel: 'DARAH RUTIN',
    defaultUnit: 'g/dL',
    allowedUnits: ['g/dL'],
    specimen: 'Darah EDTA',
    aliases: ['hemoglobin', 'hb'],
    rangesByUnit: {
      'g/dL': '12.0 - 16.0 g/dL'
    },
    criticalNoteByUnit: {
      'g/dL': 'Ambang kritis: < 6.0 g/dL (L3)'
    }
  },
  {
    key: 'Troponin T',
    label: 'Troponin T (Kardiologi / MIMIC-IV)',
    defaultPanel: 'TROPONIN T KARDIOLOGI',
    defaultUnit: 'ng/mL',
    allowedUnits: ['ng/mL'],
    specimen: 'Serum / Plasma',
    aliases: ['troponin t'],
    rangesByUnit: {
      'ng/mL': '0.00 - 0.01 ng/mL'
    },
    criticalNoteByUnit: {
      'ng/mL': 'Ambang kritis: > 0.10 ng/mL (L4), waspada > 0.01 ng/mL (L3)'
    }
  },
  {
    key: 'HS Troponin I',
    label: 'HS Troponin I (Kardiologi RS JIH)',
    defaultPanel: 'HS TROPONIN I',
    defaultUnit: 'ng/mL',
    allowedUnits: ['ng/mL'],
    specimen: 'Serum / Plasma',
    aliases: ['hs troponin i', 'troponin i', 'troponin'],
    rangesByUnit: {
      'ng/mL': '< 0.04 ng/mL'
    },
    criticalNoteByUnit: {
      'ng/mL': 'Ambang kritis: > 0.10 ng/mL (L4), waspada > 0.04 ng/mL (L3)'
    }
  }
];

/** Mencari metadata parameter RS JIH berdasarkan nama pemeriksaan atau alias. */
export function findParameterMeta(testName: string): LabParameterMeta | undefined {
  const normalized = testName.trim().toLowerCase();
  if (!normalized) return undefined;

  const exactMatch = LAB_PARAMETER_DICTIONARY.find(
    (item) => item.key.toLowerCase() === normalized || item.aliases.includes(normalized)
  );
  if (exactMatch) return exactMatch;

  return LAB_PARAMETER_DICTIONARY.find((item) =>
    item.aliases.some((alias) => normalized.includes(alias))
  );
}

/** Mengambil rentang rujukan normal yang sesuai dengan parameter dan satuan terpilih. */
export function getReferenceRangeForParam(testName: string, unit: string): string {
  const meta = findParameterMeta(testName);
  if (!meta) return '';
  return meta.rangesByUnit[unit] || meta.rangesByUnit[meta.defaultUnit] || '';
}

/** Mengambil catatan ambang kritis RS JIH sesuai parameter dan satuan terpilih. */
export function getCriticalThresholdNote(testName: string, unit: string): string {
  const meta = findParameterMeta(testName);
  if (!meta) return '';
  return meta.criticalNoteByUnit[unit] || meta.criticalNoteByUnit[meta.defaultUnit] || '';
}
