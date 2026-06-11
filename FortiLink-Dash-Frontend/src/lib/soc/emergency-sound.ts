/** Sirena de emergencia con Web Audio API (sin archivo externo). */
export class EmergencySiren {
  private ctx: AudioContext | null = null;
  private osc: OscillatorNode | null = null;
  private gain: GainNode | null = null;
  private tick: ReturnType<typeof setInterval> | null = null;
  private running = false;

  async start(): Promise<boolean> {
    if (this.running) return true;
    try {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!Ctx) return false;
      this.ctx = new Ctx();
      if (this.ctx.state === 'suspended') {
        await this.ctx.resume();
      }
      this.gain = this.ctx.createGain();
      this.gain.gain.value = 0.35;
      this.gain.connect(this.ctx.destination);

      this.osc = this.ctx.createOscillator();
      this.osc.type = 'sawtooth';
      this.osc.frequency.value = 880;
      this.osc.connect(this.gain);
      this.osc.start();

      let high = true;
      this.tick = setInterval(() => {
        if (!this.osc) return;
        high = !high;
        this.osc.frequency.setTargetAtTime(high ? 920 : 520, this.ctx!.currentTime, 0.05);
      }, 280);

      this.running = true;
      return true;
    } catch {
      return false;
    }
  }

  stop(): void {
    this.running = false;
    if (this.tick) {
      clearInterval(this.tick);
      this.tick = null;
    }
    try {
      this.osc?.stop();
      this.osc?.disconnect();
    } catch {
      /* ya detenido */
    }
    this.osc = null;
    this.gain = null;
    if (this.ctx) {
      void this.ctx.close();
    }
    this.ctx = null;
  }

  isRunning(): boolean {
    return this.running;
  }
}
