/**
 * Sirena en bucle muteado (autoplay permitido en navegadores).
 * Al mostrar alerta: unmute + play. Al silenciar/atender: mute.
 */

let sirenBlobUrl: string | null = null;
let sirenAudio: HTMLAudioElement | null = null;
let audioArmed = false;
let armListenersAttached = false;

const SIREN_CYCLE_SEC = 0.85;
const SIREN_LOW_HZ = 480;
const SIREN_HIGH_HZ = 1180;

function writeStr(view: DataView, offset: number, str: string): void {
  for (let i = 0; i < str.length; i++) {
    view.setUint8(offset + i, str.charCodeAt(i));
  }
}

function getSirenLoopUrl(): string | null {
  if (typeof window === 'undefined') return null;
  if (sirenBlobUrl) return sirenBlobUrl;

  const sampleRate = 22050;
  const seconds = 3;
  const numSamples = sampleRate * seconds;
  const dataSize = numSamples * 2;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  writeStr(view, 0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  writeStr(view, 8, 'WAVE');
  writeStr(view, 12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(view, 36, 'data');
  view.setUint32(40, dataSize, true);

  for (let i = 0; i < numSamples; i++) {
    const t = i / sampleRate;
    const phase = (t % SIREN_CYCLE_SEC) / SIREN_CYCLE_SEC;
    const sweep = 0.5 - 0.5 * Math.cos(phase * Math.PI * 2);
    const freq = SIREN_LOW_HZ + (SIREN_HIGH_HZ - SIREN_LOW_HZ) * sweep;
    const horn = 0.7 + 0.3 * Math.sin(t * Math.PI * 8);
    const s =
      Math.sin(2 * Math.PI * freq * t) * 0.6 +
      Math.sin(2 * Math.PI * freq * 1.02 * t) * 0.35 +
      Math.sin(2 * Math.PI * freq * 0.5 * t) * 0.3;
    const val = Math.max(-1, Math.min(1, s * horn));
    view.setInt16(44 + i * 2, val * 0x7fff, true);
  }

  sirenBlobUrl = URL.createObjectURL(new Blob([buffer], { type: 'audio/wav' }));
  return sirenBlobUrl;
}

function ensureAudioElement(): HTMLAudioElement | null {
  const url = getSirenLoopUrl();
  if (!url) return null;
  if (!sirenAudio) {
    sirenAudio = new Audio(url);
    sirenAudio.loop = true;
    sirenAudio.preload = 'auto';
    sirenAudio.volume = 1;
    sirenAudio.muted = true;
    sirenAudio.setAttribute('playsinline', '');
  }
  return sirenAudio;
}

/** Bucle muteado en marcha (autoplay muteado suele estar permitido sin clic). */
export async function armEmergencyAudio(): Promise<boolean> {
  const el = ensureAudioElement();
  if (!el) return false;
  try {
    el.muted = true;
    el.volume = 1;
    if (el.paused) {
      await el.play();
    }
    audioArmed = true;
    return true;
  } catch {
    audioArmed = false;
    return false;
  }
}

/** Llamar al montar el dashboard; prepara canal de audio antes de cualquier alerta. */
export async function initEmergencySirenChannel(): Promise<boolean> {
  return armEmergencyAudio();
}

export function isEmergencyAudioArmed(): boolean {
  return audioArmed && sirenAudio !== null && !sirenAudio.paused;
}

export function registerEmergencyAudioArm(): void {
  if (typeof window === 'undefined' || armListenersAttached) return;
  armListenersAttached = true;
  const onGesture = () => {
    void armEmergencyAudio();
  };
  window.addEventListener('pointerdown', onGesture, { capture: true });
  window.addEventListener('keydown', onGesture, { capture: true });
}

export type SirenStartResult = { started: boolean };

export class EmergencySiren {
  private running = false;
  private generation = 0;

  async start(): Promise<SirenStartResult> {
    const gen = this.generation;

    if (!audioArmed || !sirenAudio || sirenAudio.paused) {
      const armed = await armEmergencyAudio();
      if (!armed || gen !== this.generation) {
        return { started: false };
      }
    }

    const el = sirenAudio;
    if (!el || gen !== this.generation) {
      return { started: false };
    }

    try {
      el.muted = false;
      el.volume = 1;
      await el.play();
    } catch {
      el.muted = true;
      return { started: false };
    }

    if (gen !== this.generation) {
      el.muted = true;
      return { started: false };
    }

    this.running = true;
    return { started: true };
  }

  stop(): void {
    this.generation += 1;
    this.running = false;
    if (sirenAudio) {
      sirenAudio.muted = true;
    }
  }

  isRunning(): boolean {
    return (
      this.running &&
      sirenAudio !== null &&
      !sirenAudio.paused &&
      !sirenAudio.muted
    );
  }
}
