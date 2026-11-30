interface NumberFormatOptions {
  minimumFractionDigits?: number;
  maximumFractionDigits?: number;
}

const currencyUnits = new Set(['ETB', 'USD', 'EUR', 'GBP']);

function numericValue(value: number | string) {
  const parsed = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function formatNumber(
  value: number | string,
  options: NumberFormatOptions = {},
) {
  const parsed = numericValue(value);
  if (parsed === null) return '—';
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: options.minimumFractionDigits ?? 0,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
  }).format(parsed);
}

export function compactNumber(value: number | string) {
  const parsed = numericValue(value);
  if (parsed === null) return '—';
  return new Intl.NumberFormat('en-US', {
    notation: Math.abs(parsed) >= 1_000_000 ? 'compact' : 'standard',
    compactDisplay: 'short',
    maximumFractionDigits: 2,
  }).format(parsed);
}

export function formatValue(
  value: number | string,
  unitCode?: string,
  options: { compact?: boolean } = {},
) {
  const parsed = numericValue(value);
  if (parsed === null) return '—';
  const compact = options.compact ?? true;
  const isCurrency = unitCode ? currencyUnits.has(unitCode.toUpperCase()) : false;
  const formatted = compact && Math.abs(parsed) >= 1_000_000
    ? compactNumber(parsed)
    : formatNumber(parsed, {
        minimumFractionDigits: isCurrency ? 2 : 0,
        maximumFractionDigits: 2,
      });
  return unitCode ? `${formatted} ${unitCode}` : formatted;
}
