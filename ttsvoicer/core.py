import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import pysbd


def _make_segmenter(text: str):
    has_cyrillic = bool(re.search(r'[\u0400-\u04FF]', text))
    lang = 'ru' if has_cyrillic else 'en'
    return pysbd.Segmenter(language=lang, clean=False)


def segment_by_sentences(text: str, sentences_per_segment: int) -> list[str]:
    seg = _make_segmenter(text)
    sentences = seg.segment(text)
    sentences = [s.strip() for s in sentences if s.strip()]
    segments = []
    for i in range(0, len(sentences), sentences_per_segment):
        chunk = sentences[i:i + sentences_per_segment]
        segments.append(' '.join(chunk))
    return segments


def segment_by_paragraph(text: str) -> list[str]:
    paragraphs = re.split(r'\n\s*\n', text)
    return [p.strip() for p in paragraphs if p.strip()]


def segment_smart(text: str, max_sentences: int = 5) -> list[str]:
    seg = _make_segmenter(text)
    sentences = seg.segment(text)
    sentences = [s.strip() for s in sentences if s.strip()]
    segments = []
    current = []
    for s in sentences:
        current.append(s)
        if len(current) >= max_sentences:
            segments.append(' '.join(current))
            current = []
    if current:
        segments.append(' '.join(current))
    return segments


def segment_text(text: str, frequency: str, n_sentences: int = 2) -> list[str]:
    if frequency == 'paragraph':
        return segment_by_paragraph(text)
    elif frequency == 'smart':
        return segment_smart(text, max_sentences=n_sentences)
    else:
        return segment_by_sentences(text, n_sentences)


def _concat_wavs(chunks: list[str], output_wav: str):
    if not chunks:
        raise ValueError("No audio chunks to concatenate")

    params = None
    with tempfile.TemporaryDirectory() as tmpdir:
        for i, chunk in enumerate(chunks):
            dest = os.path.join(tmpdir, f'{i:04d}.wav')
            with wave.open(chunk, 'r') as src, wave.open(dest, 'w') as dst:
                dst.setparams(src.getparams())
                dst.writeframes(src.readframes(src.getnframes()))
            if params is None:
                with wave.open(chunk, 'r') as w:
                    params = w.getparams()

        with wave.open(output_wav, 'w') as out:
            if params:
                out.setparams(params)
            for chunk in chunks:
                with wave.open(chunk, 'r') as src:
                    out.writeframes(src.readframes(src.getnframes()))


def _write_silent_wav(path: str, sample_rate: int, duration_ms: int):
    n_frames = int(sample_rate * duration_ms / 1000)
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(b'\x00\x00' * n_frames)


def _wav_to_mp3(ffmpeg: str, wav_path: str, mp3_path: str) -> bool:
    try:
        subprocess.run(
            [ffmpeg, '-y', '-i', wav_path, '-codec:a', 'libmp3lame',
             '-qscale:a', '2', mp3_path],
            capture_output=True, text=True, timeout=60,
        )
        return os.path.exists(mp3_path)
    except (subprocess.TimeoutExpired, OSError):
        return False


def generate_audio(
    segments: list[str],
    engine,
    output_dir: str,
    base_name: str = 'output',
    gap_ms: int = 400,
    ffmpeg_path: str | None = None,
) -> tuple[str, str, list[tuple[str, float]]]:
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, base_name)

    chunk_dir = tempfile.mkdtemp(prefix='ttsvoicer_')
    wav_chunks = []
    timestamps = []
    current_time = 0.0
    sample_rate = None

    try:
        for i, segment in enumerate(segments):
            chunk_wav = os.path.join(chunk_dir, f'chunk_{i}.wav')
            duration = engine.speak(segment, chunk_wav)
            timestamps.append((segment, current_time))
            wav_chunks.append(chunk_wav)
            current_time += duration

            if sample_rate is None:
                with wave.open(chunk_wav, 'r') as w:
                    sample_rate = w.getframerate()

            if i < len(segments) - 1 and gap_ms > 0 and sample_rate:
                gap_wav = os.path.join(chunk_dir, f'gap_{i}.wav')
                _write_silent_wav(gap_wav, sample_rate, gap_ms)
                wav_chunks.append(gap_wav)
                current_time += gap_ms / 1000.0

        wav_output = f'{out_path}.wav'
        _concat_wavs(wav_chunks, wav_output)

        mp3_output = f'{out_path}.mp3'
        if ffmpeg_path:
            converted = _wav_to_mp3(ffmpeg_path, wav_output, mp3_output)
            if converted:
                final_output = mp3_output
                try:
                    os.remove(wav_output)
                except OSError:
                    pass
            else:
                final_output = wav_output
        else:
            final_output = wav_output

    finally:
        for f in wav_chunks:
            try:
                os.remove(f)
            except OSError:
                pass
        try:
            os.rmdir(chunk_dir)
        except OSError:
            pass

    txt_path = f'{out_path}.txt'
    lines = []
    for segment, ts in timestamps:
        minutes = int(ts // 60)
        seconds = int(ts % 60)
        lines.append(f"[{minutes:02d}:{seconds:02d}] {segment.strip()}")
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(lines) + '\n')

    return final_output, txt_path, timestamps
