"""Check compressed delivery audio against the raw speech, not only its duration."""
from array import array
import subprocess
import sys
import wave

from verify_listening_pcm_clock import RATE, normalized

AAC_FRAME = 1024
MAX_LAG = 24  # One millisecond at 24 kHz.
WINDOW = 4800
MIN_CORRELATION = .95
MIN_ACTIVE_WINDOW_CORRELATION = .70


def check_delivery_pcm(source, audio, passages):
    with wave.open(str(source), "rb") as wav:
        frames = wav.getnframes()
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, RATE, "NONE"):
            raise ValueError("French delivery requires the exact mono 24 kHz PCM16 source")
        # The preflight runs one reading at a time. Bound even malformed inputs.
        if not 0 < frames <= RATE * 3600:
            raise ValueError("French delivery reading must be under one hour")
        raw = wav.readframes(frames)
    # Decode at most one source-length plus guard frames; a truncated or
    # materially longer decode fails below, without holding an unbounded file.
    limit = (frames + AAC_FRAME * 2) / RATE
    decoded = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(audio), "-map", "0:a:0",
         "-t", f"{limit:.6f}", "-c:a", "pcm_s16le", "-f", "s16le", "-"], timeout=40)
    a, b = array("h", raw), array("h", decoded)
    if sys.byteorder != "little":
        a.byteswap()
        b.byteswap()
    if len(a) != frames or abs(len(b) - len(a)) > AAC_FRAME:
        raise ValueError("AAC does not match the exact source PCM length")
    counts = []
    inconclusive = 0
    for index, passage in enumerate(passages, 1):
        start, end = passage["startFrame"], passage["endFrame"]
        left, right = max(start, MAX_LAG), min(end, len(a), len(b) - MAX_LAG)
        size = min(WINDOW, right - left)
        if size < RATE * .05:
            raise ValueError(f"AAC PCM timing cannot be verified for source passage {index}")
        starts = {left + round((right-left-size) * ratio) for ratio in (.15, .35, .5, .65, .85)}
        active = strong = 0
        for pos in sorted(starts):
            stride = 8
            ref = a[pos:pos+size:stride]
            if max(ref) - min(ref) < 300:
                continue  # Insufficient signal, not affirmative evidence.
            active += 1
            best = max(normalized(ref, b[pos+lag:pos+lag+size:stride])
                       for lag in range(-MAX_LAG, MAX_LAG+1))
            if best < MIN_ACTIVE_WINDOW_CORRELATION:
                raise ValueError(f"AAC does not match the exact source PCM near passage {index} "
                                 f"at {pos / RATE:.2f}s (correlation {best:.3f})")
            if best >= MIN_CORRELATION:
                strong += 1
            else:
                inconclusive += 1
        if not active:
            raise ValueError(f"AAC PCM timing cannot be verified: no active window for source passage {index}")
        if not strong:
            raise ValueError(f"AAC does not match the exact source PCM: no strong window in passage {index}")
        counts.append(strong)
    return {"passages": len(counts), "matchedWindows": sum(counts),
            "inconclusiveWindows": inconclusive,
            "maxSearchOffsetSamples": MAX_LAG, "minCorrelation": MIN_CORRELATION}
