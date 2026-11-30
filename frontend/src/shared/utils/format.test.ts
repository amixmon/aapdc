import { describe, expect, it } from 'vitest';

import { compactNumber, formatNumber, formatValue } from './format';

describe('number formatting', () => {
  it('uses compact financial notation for large values', () => {
    expect(compactNumber(7_650_000_000)).toBe('7.65B');
    expect(formatValue(7_650_000_000, 'ETB')).toBe('7.65B ETB');
  });

  it('uses comma grouping and currency decimals for regular values', () => {
    expect(formatNumber(123456.78)).toBe('123,456.78');
    expect(formatValue(1234.5, 'ETB')).toBe('1,234.50 ETB');
  });
});
