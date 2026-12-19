export class Sound {
  private context?: AudioContext;
  private master?: GainNode;
  private engine?: GainNode;
  private hornGain?: GainNode;
  private motors: OscillatorNode[] = [];
  private previousBrake = false;
  private noise?: AudioBuffer;

  start(): void {
    if (this.context) {
      void this.context.resume();
      this.mute(false);
      return;
    }
    const ctx = new AudioContext();
    this.context = ctx;
    const master = ctx.createGain();
    master.gain.value = 0.38;
    master.connect(ctx.destination);
    this.master = master;

    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 275;
    const engine = ctx.createGain();
    engine.gain.value = 0.08;
    filter.connect(engine);
    engine.connect(master);
    this.engine = engine;

    for (let i = 0; i < 3; i++) {
      const motor = ctx.createOscillator();
      motor.type = i === 0 ? "sawtooth" : "triangle";
      motor.frequency.value = 32 * (i + 1);
      const gain = ctx.createGain();
      gain.gain.value = [0.65, 0.35, 0.18][i];
      motor.connect(gain);
      gain.connect(filter);
      motor.start();
      this.motors.push(motor);
    }

    const hornGain = ctx.createGain();
    hornGain.gain.value = 0;
    hornGain.connect(master);
    this.hornGain = hornGain;

    for (const frequency of [311, 392, 466]) {
      const oscillator = ctx.createOscillator();
      oscillator.type = "sawtooth";
      oscillator.frequency.value = frequency;
      const hornFilter = ctx.createBiquadFilter();
      hornFilter.type = "lowpass";
      hornFilter.frequency.value = 1250;
      oscillator.connect(hornFilter);
      hornFilter.connect(hornGain);
      oscillator.start();
    }

    const noise = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.65), ctx.sampleRate);
    const samples = noise.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
    this.noise = noise;
    void ctx.resume();
  }

  update(rpm: number, speed: number, throttle: number, braking: boolean): void {
    if (!this.context || !this.engine) return;
    const now = this.context.currentTime;
    const base = rpm > 0 ? rpm / 20 + Math.abs(speed) * 0.21 : 15;
    this.motors.forEach((motor, i) => motor.frequency.setTargetAtTime(base * (i + 1), now, 0.055));
    this.engine.gain.setTargetAtTime(rpm <= 0 ? 0 : 0.095 + throttle * 0.115, now, 0.065);
    if (braking && !this.previousBrake && Math.abs(speed) > 3) this.hiss();
    this.previousBrake = braking;
  }

  private hiss(): void {
    const ctx = this.context;
    if (!ctx || !this.noise || !this.master) return;
    const source = ctx.createBufferSource();
    source.buffer = this.noise;
    const filter = ctx.createBiquadFilter();
    filter.type = "bandpass";
    filter.frequency.value = 2850;
    const gain = ctx.createGain();
    const now = ctx.currentTime;
    gain.gain.setValueAtTime(0.22, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.53);
    source.connect(filter);
    filter.connect(gain);
    gain.connect(this.master);
    source.start();
  }

  tick(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const oscillator = ctx.createOscillator();
    oscillator.type = "square";
    oscillator.frequency.value = 720;
    const gain = ctx.createGain();
    const now = ctx.currentTime;
    gain.gain.setValueAtTime(0.055, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.055);
    oscillator.connect(gain);
    gain.connect(this.master);
    oscillator.start(now);
    oscillator.stop(now + 0.06);
  }

  horn(active: boolean): void {
    if (!this.context || !this.hornGain) return;
    this.hornGain.gain.setTargetAtTime(active ? 0.095 : 0, this.context.currentTime, 0.019);
  }

  scream(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const now = ctx.currentTime;
    [520, 690, 880].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = idx % 2 === 0 ? "sawtooth" : "triangle";
      osc.frequency.setValueAtTime(freq, now);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.45, now + 0.14);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.65, now + 0.48);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.09, now + 0.06);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.52);
      osc.connect(gain);
      gain.connect(this.master!);
      osc.start(now + idx * 0.03);
      osc.stop(now + 0.56);
    });
    this.hiss();
  }

  airHorn(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const now = ctx.currentTime;
    [220, 277.18].forEach((freq) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.11, now + 0.05);
      gain.gain.setValueAtTime(0.11, now + 0.42);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.55);
      osc.connect(gain);
      gain.connect(this.master!);
      osc.start(now);
      osc.stop(now + 0.58);
    });
  }

  mute(value: boolean): void {
    if (!this.context || !this.master) return;
    this.master.gain.setTargetAtTime(value ? 0 : 0.38, this.context.currentTime, 0.025);
  }
}
