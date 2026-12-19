export class AudioEngine {
  private context?: AudioContext;
  private master?: GainNode;
  private engine?: OscillatorNode;
  private engineGain?: GainNode;
  private hornGain?: GainNode;

  start(): void {
    if (this.context) {
      void this.context.resume();
      this.mute(false);
      return;
    }
    const context = new AudioContext();
    this.context = context;
    const master = context.createGain();
    master.gain.value = 0.45;
    master.connect(context.destination);
    this.master = master;

    const engine = context.createOscillator();
    engine.type = "sawtooth";
    engine.frequency.value = 35;
    const filter = context.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 220;
    const gain = context.createGain();
    gain.gain.value = 0.07;
    engine.connect(filter);
    filter.connect(gain);
    gain.connect(master);
    engine.start();
    this.engine = engine;
    this.engineGain = gain;

    const hornGain = context.createGain();
    hornGain.gain.value = 0;
    hornGain.connect(master);
    this.hornGain = hornGain;
    for (const frequency of [330, 415]) {
      const horn = context.createOscillator();
      horn.type = "triangle";
      horn.frequency.value = frequency;
      horn.connect(hornGain);
      horn.start();
    }
    void context.resume();
  }

  update(rpm: number, throttle: number): void {
    if (!this.context || !this.engine || !this.engineGain) return;
    const time = this.context.currentTime;
    this.engine.frequency.setTargetAtTime(rpm / 20, time, 0.04);
    this.engineGain.gain.setTargetAtTime(0.065 + throttle * 0.11, time, 0.06);
  }

  horn(active: boolean): void {
    if (!this.context || !this.hornGain) return;
    this.hornGain.gain.setTargetAtTime(active ? 0.22 : 0, this.context.currentTime, 0.015);
  }

  mute(muted: boolean): void {
    if (!this.context || !this.master) return;
    this.master.gain.setTargetAtTime(muted ? 0 : 0.45, this.context.currentTime, 0.025);
  }
}
