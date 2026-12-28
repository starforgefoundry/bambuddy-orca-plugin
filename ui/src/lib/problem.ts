import type { Problem } from './bridge'

const TITLES: Partial<Record<Problem['type'], string>> = {
  unavailable: 'Orion does not answer',
  farm_off: 'The farm is off in Orion',
  quote_version_changed: 'The price changed',
  request_closed: 'The request is closed',
  not_staff: 'This account is not a staff account',
  access_denied: 'Sign-in denied',
  expired_token: 'The code expired',
}

export function problemText({ type, detail, title }: Problem): string {
  return TITLES[type] ?? detail ?? title
}
