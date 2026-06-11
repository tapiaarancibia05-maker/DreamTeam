const SHOWN_KEY = 'fortilink_emergency_alert_ids';

export function getEmergencyShownIds(): Set<number> {
  if (typeof window === 'undefined') return new Set();
  try {
    const raw = sessionStorage.getItem(SHOWN_KEY);
    const arr = raw ? (JSON.parse(raw) as number[]) : [];
    return new Set(arr.filter((n) => Number.isFinite(n)));
  } catch {
    return new Set();
  }
}

export function markEmergencyShown(id: number): void {
  const set = getEmergencyShownIds();
  set.add(id);
  const trimmed = [...set].slice(-300);
  sessionStorage.setItem(SHOWN_KEY, JSON.stringify(trimmed));
}

export function clearEmergencyShown(id: number): void {
  const set = getEmergencyShownIds();
  set.delete(id);
  sessionStorage.setItem(SHOWN_KEY, JSON.stringify([...set]));
}
