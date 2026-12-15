"""Make eight soft split-hoof contacts from the dry CC0 steps and damped impacts."""
from pathlib import Path
import wave
import numpy as np

folder = Path(__file__).resolve().parents[1] / "walk/sounds"
with wave.open(str(folder / "steps.wav")) as wav:
    rate = wav.getframerate()
    dry = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(14, -1)[:6] / 32768.

rng = np.random.default_rng(37)
t = np.arange(rate // 5) / rate
freq = np.fft.rfftfreq(len(t), 1 / rate)


def unit(x):
    return x / np.sqrt(np.mean(x*x))


def impact(start, scale):
    # Short, irregular resonances avoid a pitched, hollow clop on soft ground.
    u = np.maximum(0, t-start)
    noise = np.fft.rfft(rng.normal(size=len(t)))
    body = np.exp(-.5*((freq-310*scale)/145)**2)
    edge = np.exp(-.5*((freq-1320*scale)/530)**2)
    attack = 1 - np.exp(-u*1800)
    hit = np.fft.irfft(noise*body)*np.exp(-u*60)
    click = np.fft.irfft(noise*edge)*np.exp(-u*151)
    return unit(attack*(hit+.36*click))


def hoof(i):
    scale = rng.uniform(.86, 1.14)
    split = impact(.001, scale) + rng.uniform(.39, .67)*impact(rng.uniform(.008, .016), scale*1.17)
    # Retain the small crackles of the bank, trimming the long heel-to-toe sound.
    floor = dry[i % len(dry)]
    onset = max(0, np.argmax(abs(floor[:rate//10]))-int(.008*rate))
    rustle = np.interp(t*rate*rng.uniform(1.09, 1.35)+onset, np.arange(len(floor)), floor)
    rustle *= (1-np.exp(-t*330))*np.exp(-t*17)
    result = unit(split) + rng.uniform(.53, .88)*unit(rustle)
    return .65*np.tanh(.061*unit(result)/.65)*np.clip((.2-t)*36, 0, 1)


bank = np.concatenate([hoof(i) for i in range(8)])
with wave.open(str(folder / "hooves.wav"), "wb") as wav:
    wav.setparams((1, 2, rate, 0, 'NONE', 'NONE'))
    wav.writeframes(np.rint(bank*32767).astype('<i2').tobytes())
