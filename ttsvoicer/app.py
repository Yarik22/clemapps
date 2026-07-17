import os
import shutil
import sys
import webbrowser
from pathlib import Path

from PIL import Image, ImageDraw

from clemui import App, Signal, Component, VNode, VBox, HBox, Padding
from clemui.widgets import Frame, Label, Button, Text, ComboBox, Entry
from clemui.dialogs import open_text, save_audio, save_text
from clemui.theme import theme

from ttsvoicer.core import segment_text, generate_audio
from ttsvoicer.models import scan_voices, find_piper, find_ffmpeg


FREQ_OPTIONS = ['sentence', 'smart', 'paragraph']
THEME_ICONS = {"dark": "☀", "light": "☾"}


def _temp_dir() -> str:
    p = Path(__file__).resolve().parent / 'temp'
    p.mkdir(exist_ok=True)
    return str(p)


class TTSVoicerApp(Component):
    def __init__(self):
        super().__init__()
        self._voices = []
        self._voice_index = 0
        self._transcript_box = None
        self._text_content = ''
        self._source_path = None
        self._last_audio_path = None
        self._last_transcript_text = ''
        self._generating = False

        self.status = Signal("> Ready")
        self.has_piper = Signal(False)
        self.has_voices = Signal(False)
        self.frequency = Signal('sentence')
        self.n_sentences = Signal(2)
        self.gap_ms = Signal('400')
        self.can_generate = Signal('disabled')
        self.can_play = Signal('disabled')
        self.can_save_audio = Signal('disabled')
        self.can_save_transcript = Signal('disabled')
        self.file_label = Signal("")
        self.voice_names = Signal([])
        self.voice_value = Signal("")
        self._piper_path = None
        self._ffmpeg_path = None

    # ── Layout ────────────────────────────────────────────

    def render(self):
        return VNode(VBox, spacing=0, pack={'fill': 'both', 'expand': True}, children=[
            VNode(Padding, padx=8, pady=(8, 8), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Label, text="TTSVoicer", font=(theme.font_family, 13, "bold"),
                          fg=theme.primary),
                    VNode(Label, text="", pack={'side': 'left', 'fill': 'x', 'expand': True}),
                    VNode(Button, text=THEME_ICONS[theme.mode],
                          font=(theme.font_family, 12), command=self._toggle_theme,
                          bg=theme.primary, fg=theme.neutral),
                ]),
            ]),
            VNode(Frame, height=1, bg=theme.grey),
            self._body_section(),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(4, 4), children=[
                VNode(Label, text=self.status, font=theme.slider_font, fg=theme.grey),
            ]),
        ])

    def _body_section(self):
        if not self.has_piper.value:
            return self._notice_no_piper()
        if not self.has_voices.value:
            return self._notice_no_voices()

        return VNode(VBox, spacing=0, pack={'fill': 'both', 'expand': True}, children=[
            VNode(Padding, padx=8, pady=(6, 2), pack={'fill': 'x'}, children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Label, text="Voice:", font=theme.label_font, fg=theme.primary),
                    VNode(ComboBox, values=self.voice_names, value=self.voice_value,
                          state='readonly', width=55,
                          pack={'fill': 'x', 'expand': True}),
                ]),
            ]),
            VNode(Padding, padx=8, pady=(2, 2), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Button, text="[ Open File ]", command=self._do_open_file),
                    VNode(Label, text=self.file_label, font=theme.slider_font,
                          fg=theme.grey, pack={'fill': 'x', 'expand': True}),
                ]),
            ]),
            VNode(Padding, padx=8, pady=(2, 4), pack={'fill': 'x'}, children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Label, text="Pause:", font=theme.label_font, fg=theme.primary),
                ] + self._freq_buttons() + [
                    VNode(Label, text="Gap (ms):", font=theme.label_font, fg=theme.primary),
                    VNode(Entry, text=self.gap_ms, width=6,
                          font=theme.entry_font),
                    VNode(Label, text="", pack={'fill': 'x', 'expand': True}),
                    VNode(Button, text="[ Generate ]", command=self._do_generate,
                          state=self.can_generate),
                ]),
            ]),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(4, 2), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Button, text="[ Play ]", command=self._do_play_native,
                          state=self.can_play),
                    VNode(Button, text="[ Save Audio ]", command=self._do_save_audio,
                          state=self.can_save_audio),
                    VNode(Button, text="[ Save Transcript ]", command=self._do_save_transcript,
                          state=self.can_save_transcript),
                ]),
            ]),
            VNode(Padding, padx=8, pady=(4, 4), pack={'fill': 'both', 'expand': True}, children=[
                VNode(Text, state='disabled', height=8, fg=theme.neutral, bg=theme.primary,
                      pack={'fill': 'both', 'expand': True}),
            ]),
        ])

    def _freq_buttons(self):
        btns = []
        for opt in FREQ_OPTIONS:
            bg = theme.primary if self.frequency.value == opt else theme.grey
            btns.append(VNode(Button, text=opt.capitalize(), bg=bg, fg=theme.neutral,
                              font=theme.slider_font, command=lambda o=opt: self._set_freq(o)))
        return btns

    def _notice_no_piper(self):
        return VNode(Padding, padx=16, pady=(20, 0), pack={'fill': 'both'}, children=[
            VNode(Frame, bg=theme.tertiary, pack={'padx': 8, 'pady': 8, 'expand': True, 'fill': 'both'}, children=[
                VNode(VBox, spacing=6, children=[
                    VNode(Label, text="PIPER NOT FOUND", font=(theme.font_family, 14, "bold"),
                          fg=theme.neutral, anchor='center', bg=theme.tertiary),
                    VNode(Label, text="Download piper binaries (piper.exe + DLLs)",
                          font=theme.label_font, fg=theme.neutral, anchor='center',
                          bg=theme.tertiary),
                    VNode(Label, text="Place them in the ttsvoicer/ folder",
                          font=theme.label_font, fg=theme.neutral, anchor='center',
                          bg=theme.tertiary),
                    VNode(Button, text="  https://github.com/rhasspy/piper/releases",
                          font=(theme.font_family, 10), fg=theme.secondary,
                          bg=theme.tertiary, activebackground=theme.tertiary,
                          cursor='hand2', command=self._open_piper_link,
                          bd=0, highlightthickness=0),
                ]),
            ]),
        ])

    def _notice_no_voices(self):
        return VNode(Padding, padx=16, pady=(20, 0), pack={'fill': 'both'}, children=[
            VNode(Frame, bg=theme.tertiary, pack={'padx': 8, 'pady': 8, 'expand': True, 'fill': 'both'}, children=[
                VNode(VBox, spacing=6, children=[
                    VNode(Label, text="NO VOICE FILES", font=(theme.font_family, 14, "bold"),
                          fg=theme.neutral, anchor='center', bg=theme.tertiary),
                    VNode(Label, text="Download .onnx + .onnx.json voice files and place in:",
                          font=theme.label_font, fg=theme.neutral, anchor='center',
                          bg=theme.tertiary),
                    VNode(Label, text="   models/  (alongside ttsvoicer.exe)",
                          font=(theme.font_family, 10), fg=theme.secondary, anchor='center',
                          bg=theme.tertiary),
                    VNode(Button, text=("  https://huggingface.co/rhasspy/"
                                        "piper-voices/tree/main"),
                          font=(theme.font_family, 10), fg=theme.secondary,
                          bg=theme.tertiary, activebackground=theme.tertiary,
                          cursor='hand2', command=self._open_voice_link,
                          bd=0, highlightthickness=0),
                ]),
            ]),
        ])

    def _open_piper_link(self):
        webbrowser.open("https://github.com/rhasspy/piper/releases")

    def _open_voice_link(self):
        webbrowser.open("https://huggingface.co/rhasspy/piper-voices/tree/main")

    # ── Lifecycle ─────────────────────────────────────────

    def startup_check(self):
        self._piper_path = find_piper()
        self._ffmpeg_path = find_ffmpeg()
        has_piper = self._piper_path is not None
        self.has_piper.set(has_piper)

        if has_piper:
            self._voices = scan_voices()
            has_voices = len(self._voices) > 0
            self.has_voices.set(has_voices)
            if has_voices:
                names = [v.get('display_name', v['name']) for v in self._voices]
                self.voice_names.set(names)
                self.voice_value.set(names[0])
                self.status.set(f"> Ready — {len(self._voices)} voice(s) loaded")
            else:
                self.status.set("> No voice files (*.onnx + .onnx.json) in models/")
        else:
            self.status.set("> piper.exe not found — download and place in ttsvoicer/")

        parts = []
        if self._piper_path:
            parts.append(f"piper: {Path(self._piper_path).name}")
        if self._ffmpeg_path:
            parts.append(f"ffmpeg: {Path(self._ffmpeg_path).name}")
        if parts:
            self.status.set(f"> {' | '.join(parts)}")

    def _find_child_by_class(self, parent, klass):
        for child in parent.winfo_children():
            try:
                if child.winfo_class() == klass:
                    return child
            except Exception:
                pass
            found = self._find_child_by_class(child, klass)
            if found:
                return found
        return None

    def _find_text_widget(self):
        return self._find_child_by_class(self._tk_widget, 'Text')

    def update(self):
        super().update()
        self._transcript_box = self._find_text_widget()
        if self._last_transcript_text and self._transcript_box:
            self._set_transcript(self._last_transcript_text)
        cb = self._find_child_by_class(self._tk_widget, 'TCombobox')
        if cb:
            cb.bind('<<ComboboxSelected>>', self._on_voice_select)

    def did_mount(self):
        cb = self._find_child_by_class(self._tk_widget, 'TCombobox')
        if cb:
            cb.bind('<<ComboboxSelected>>', self._on_voice_select)

        self._voice_index = 0
        self._transcript_box = self._find_text_widget()
        if self._transcript_box:
            self._transcript_box.config(state='normal')
            self._transcript_box.config(state='disabled')

    def _on_voice_select(self, event=None):
        cb = self._find_child_by_class(self._tk_widget, 'TCombobox')
        if cb:
            sel = cb.current()
            self._voice_index = sel if sel >= 0 else 0

    def _check_generate_ready(self):
        ready = bool(self._text_content) and self.has_piper.value and self.has_voices.value
        self.can_generate.set('normal' if ready else 'disabled')

    # ── Frequency ─────────────────────────────────────────

    def _set_freq(self, opt):
        self.frequency.set(opt)
        self.update()

    # ── Open File ─────────────────────────────────────────

    def _do_open_file(self):
        path = open_text(title="Open text file")
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8-sig') as f:
                self._text_content = f.read()
        except Exception as e:
            self.status.set(f"> Error reading file: {e}")
            return

        self._source_path = path
        name = Path(path).name
        estimated_secs = max(3, int(len(self._text_content) * 0.03))
        estimate_str = f"~{estimated_secs}s" if estimated_secs < 120 else f"~{estimated_secs//60}m{estimated_secs%60:02d}s"
        self.file_label.set(f"Loaded: {name}  ({estimate_str})")
        self.status.set(f"> Loaded {name} — generate time ~{estimate_str}")
        self._check_generate_ready()

    # ── Generate ──────────────────────────────────────────

    def _do_generate(self):
        if self._generating or not self._text_content or not self._voices:
            return

        idx = self._voice_index
        if idx >= len(self._voices):
            idx = 0
            self._voice_index = 0

        char_count = len(self._text_content)
        estimated_secs = max(3, int(char_count * 0.03))
        estimate_str = f"~{estimated_secs}s" if estimated_secs < 120 else f"~{estimated_secs//60}m{estimated_secs%60:02d}s"

        self._generating = True
        self.can_generate.set('disabled')
        voice_name = self._voices[idx].get('display_name', self._voices[idx]['name'])
        self.status.set(f"> Generating {voice_name} (est. {estimate_str})")
        self._anim_dots = 0
        self._anim_id = None
        self._start_loading_anim(voice_name, estimate_str)
        self._app.root.update()

        import time
        gen_start = time.time()

        model_info = self._voices[idx].copy()
        model_info['_piper_path'] = self._piper_path

        try:
            from ttsvoicer.engines.piper import PiperBackend
            engine = PiperBackend(model_info)

            segments = segment_text(self._text_content, self.frequency.value,
                                    n_sentences=self.n_sentences.value)

            try:
                gap_ms = int(self.gap_ms.value)
            except (ValueError, TypeError):
                gap_ms = 400

            out_dir = _temp_dir()
            for f in Path(out_dir).iterdir():
                try:
                    (f.unlink() if f.is_file() else shutil.rmtree(str(f)))
                except Exception:
                    pass

            output_path, txt_path, timestamps = generate_audio(
                segments, engine, out_dir, base_name='tts_output',
                gap_ms=gap_ms, ffmpeg_path=self._ffmpeg_path,
            )

            elapsed = time.time() - gen_start
            self._last_audio_path = output_path
            with open(txt_path, 'r', encoding='utf-8') as f:
                self._last_transcript_text = f.read()

            total_secs = timestamps[-1][1] + 1 if timestamps else 0
            total_m = int(total_secs // 60)
            total_s = int(total_secs % 60)
            self.status.set(f"> Done in {elapsed:.1f}s — audio {total_m}:{total_s:02d} — {Path(output_path).name}")

            self._set_transcript(self._last_transcript_text)
            self.can_play.set('normal')
            self.can_save_audio.set('normal')
            self.can_save_transcript.set('normal')
        except Exception as e:
            self.status.set(f"> Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self._generating = False
            self._stop_loading_anim()
            self._check_generate_ready()

    def _start_loading_anim(self, voice_name, estimate_str):
        base = f"> Generating {voice_name} (est. {estimate_str})"
        self._anim_dots = 0

        def tick():
            if not self._generating:
                return
            self._anim_dots = (self._anim_dots + 1) % 4
            dots = '.' * self._anim_dots
            self.status.set(f"{base}{dots}")
            self._anim_id = self._app.root.after(400, tick)

        self._anim_id = self._app.root.after(400, tick)

    def _stop_loading_anim(self):
        if self._anim_id:
            try:
                self._app.root.after_cancel(self._anim_id)
            except Exception:
                pass
            self._anim_id = None

    def _set_transcript(self, text: str):
        tb = self._transcript_box
        if not tb:
            return
        tb.config(state='normal')
        tb.delete('1.0', 'end')
        tb.insert('1.0', text)
        tb.config(state='disabled')

    # ── Play (native) ─────────────────────────────────────

    def _do_play_native(self):
        path = self._last_audio_path
        if not path or not os.path.isfile(path):
            self.status.set("> No audio to play — generate first")
            return
        try:
            os.startfile(path)
            self.status.set(f"> Playing {Path(path).name}")
        except Exception as e:
            self.status.set(f"> Play failed: {e}")

    # ── Save ──────────────────────────────────────────────

    def _do_save_audio(self):
        src = self._last_audio_path
        if not src or not os.path.isfile(src):
            self.status.set("> No audio to save — generate first")
            return

        ext = Path(src).suffix
        stem = Path(self._source_path).stem if self._source_path else 'tts_output'
        default_name = f'{stem}_tts{ext}'
        dest = save_audio(title="Save audio as", defaultextension=ext, initialfile=default_name)
        if not dest:
            return

        try:
            import shutil
            shutil.copy2(src, dest)
            self.status.set(f"> Saved to {Path(dest).name}")
        except Exception as e:
            self.status.set(f"> Save failed: {e}")

    def _do_save_transcript(self):
        if not self._last_transcript_text:
            self.status.set("> No transcript to save — generate first")
            return

        stem = Path(self._source_path).stem if self._source_path else 'tts_output'
        default_name = f'{stem}_transcript.txt'
        path = save_text(title="Save transcript as", initialfile=default_name)
        if not path:
            return

        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self._last_transcript_text)
            self.status.set(f"> Transcript saved to {Path(path).name}")
        except Exception as e:
            self.status.set(f"> Save failed: {e}")

    # ── Theme ─────────────────────────────────────────────

    def _toggle_theme(self):
        theme.toggle_mode()
        self._app.root.configure(bg=theme.window_bg)
        self.update()


def _make_icon():
    size = 64
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    primary = (107, 142, 35)
    accent = (181, 166, 66)
    draw.rounded_rectangle([6, 10, 58, 54], radius=6, fill=(46, 46, 46))
    draw.rectangle([10, 14, 30, 50], fill=accent)
    draw.rectangle([34, 14, 54, 50], fill=primary)
    draw.ellipse([26, 54, 38, 60], fill=(80, 80, 80))
    return img


def main():
    for i, arg in enumerate(sys.argv):
        if arg == '--theme' and i + 1 < len(sys.argv):
            theme.set_mode(sys.argv[i + 1])
            break
    app = App(title="TTSVoicer", width=750, height=620, icon=_make_icon())
    comp = TTSVoicerApp()
    comp.startup_check()
    app.mount(comp)
    app.run()
