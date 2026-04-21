/**
 * Minimaler i18n-Helper.
 *
 * V1 lädt ausschließlich deutsches Messages-Bundle (keine Locale-Auswahl).
 * Der echte Provider-Aufbau (next-intl, Formatter-Integration) folgt in Wave 3.
 *
 * Usage:
 *   import { t } from '@/lib/i18n';
 *   t('nav.dashboard'); // "Dashboard"
 */

import de from './messages/de.json';

type MessageTree = Record<string, unknown>;

const messages: MessageTree = de as MessageTree;

/** Looks up a nested key using dot-notation. Returns key itself if missing. */
export function t(key: string): string {
  const segments = key.split('.');
  let current: unknown = messages;
  for (const segment of segments) {
    if (current && typeof current === 'object' && segment in (current as MessageTree)) {
      current = (current as MessageTree)[segment];
    } else {
      if (process.env.NODE_ENV !== 'production') {
        // eslint-disable-next-line no-console
        console.warn(`[i18n] Missing message key: ${key}`);
      }
      return key;
    }
  }
  return typeof current === 'string' ? current : key;
}

export const locale = 'de-DE';
