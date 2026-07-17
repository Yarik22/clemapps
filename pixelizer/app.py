import sys
from PIL import Image, ImageDraw

from clemui import App, Signal, Component, VNode, VBox, HBox, Padding, dialogs
from clemui.theme import theme
from clemui.widgets import Label, Button, Frame
from clemui.widgets.slider import Slider
from clemui.widgets.canvas import Canvas
from clemui.widgets.checkbox import Checkbox
from clemui.widgets.combobox import ComboBox
from pixelizer.core import pixelize


COLOR_OPTIONS = ["None", "2", "4", "8", "16", "32", "64", "128"]

THEME_ICONS = {
    "dark": "☀",
    "light": "☾",
}


class PixelizerApp(Component):
    def __init__(self):
        super().__init__()
        self._source_path = None
        self.original_image = Signal(None)
        self.pixelized_image = Signal(None)
        self.block_size = Signal(8)
        self.num_colors = Signal("None")
        self.use_dither = Signal(False)
        self.use_outline = Signal(False)
        self.brightness = Signal(0)
        self.contrast = Signal(0)
        self.status = Signal("Open an image to start")
        self.can_pixelize = Signal('disabled')
        self.can_save = Signal('disabled')

    def render(self):
        return VNode(VBox, spacing=0, pack={'fill': 'both', 'expand': True}, children=[
            VNode(Padding, padx=8, pady=(8, 8), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Button, text="[ Open Image ]", command=self.open_image),
                    VNode(Button, text="[ Pixelize! ]", state=self.can_pixelize, command=self.pixelize),
                    VNode(Button, text="[ Save As... ]", state=self.can_save, command=self.save_image),
                    VNode(Label, text="", pack={'side': 'left', 'fill': 'x', 'expand': True}),
                    VNode(Button, text=THEME_ICONS[theme.mode],
                          font=(theme.font_family, 12), command=self._toggle_theme,
                          bg=theme.primary, fg=theme.neutral),
                ]),
            ]),
            VNode(Padding, padx=0, pady=0, children=[
                VNode(Frame, height=1, bg=theme.grey),
            ]),
            VNode(HBox, pack={'expand': True, 'fill': 'both'}, children=[
                VNode(VBox, width=250, spacing=4, children=[
                    VNode(Padding, padx=8, pady=(8, 2), children=[
                        VNode(Label, text="> CONTROLS", font=theme.label_title_font, fg=theme.tertiary),
                    ]),
                    VNode(Padding, padx=8, pady=0, children=[
                        VNode(Label, text="BLOCK SIZE"),
                        VNode(Slider, from_=1, to=100, orient="horizontal", value=self.block_size, showvalue=True),
                    ]),
                    VNode(Padding, padx=8, pady=0, children=[
                        VNode(Label, text="COLORS"),
                        VNode(ComboBox, values=COLOR_OPTIONS, value=self.num_colors, state="readonly"),
                    ]),
                    VNode(Padding, padx=8, pady=0, children=[
                        VNode(Checkbox, text="DITHERING", variable=self.use_dither),
                        VNode(Checkbox, text="OUTLINES", variable=self.use_outline),
                    ]),
                    VNode(Padding, padx=8, pady=0, children=[
                        VNode(Label, text="BRIGHTNESS"),
                        VNode(Slider, from_=-100, to=100, orient="horizontal", value=self.brightness, showvalue=True),
                    ]),
                    VNode(Padding, padx=8, pady=0, children=[
                        VNode(Label, text="CONTRAST"),
                        VNode(Slider, from_=-100, to=100, orient="horizontal", value=self.contrast, showvalue=True),
                    ]),
                ]),
                VNode(Frame, width=1, bg=theme.grey),
                VNode(VBox, pack={'expand': True, 'fill': 'both'}, children=[
                    VNode(Padding, padx=8, pady=(8, 0), children=[
                        VNode(Label, text="> PREVIEW", font=theme.label_title_font, fg=theme.tertiary),
                    ]),
                    VNode(Padding, padx=8, pady=(4, 0), pack={'expand': True, 'fill': 'both'}, children=[
                        VNode(Canvas, image=self.pixelized_image, pack={'expand': True, 'fill': 'both'}),
                    ]),
                ]),
            ]),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(4, 4), children=[
                VNode(Label, text=self.status, font=theme.slider_font, fg=theme.grey),
            ]),
        ])

    def open_image(self):
        path = dialogs.open_image()
        if not path:
            return
        try:
            img = Image.open(path).convert("RGB")
            self._source_path = path
            self.original_image.set(img)
            self.pixelized_image.set(img)
            self.can_pixelize.set('normal')
            name = path.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
            self.status.set(f"> LOADED: {name}  ({img.width}x{img.height})")
        except Exception as e:
            self.status.set(f"> ERROR: {e}")

    def pixelize(self):
        if self.original_image.value is None:
            self.status.set("> OPEN AN IMAGE FIRST")
            return
        try:
            result = pixelize(
                self.original_image.value,
                block_size=max(1, self.block_size.value),
                num_colors=self._parse_colors(),
                dither=self.use_dither.value,
                outline=self.use_outline.value,
                brightness=self.brightness.value,
                contrast=self.contrast.value,
            )
            self.pixelized_image.set(result)
            self.can_save.set('normal')
            self.status.set(f"> PIXELIZED!  block={self.block_size.value}  colors={self.num_colors.value}")
        except Exception as e:
            self.status.set(f"> ERROR: {e}")

    def _default_save_name(self):
        if self._source_path:
            name = self._source_path.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
            base, _ = name.rsplit(".", 1) if "." in name else (name, "")
            return f"{base}_pixelized.png"
        return "pixelized.png"

    def _parse_colors(self):
        val = self.num_colors.value
        return 0 if val == "None" else int(val)

    def save_image(self):
        if self.pixelized_image.value is None:
            self.status.set("> NOTHING TO SAVE")
            return
        default_name = self._default_save_name()
        path = dialogs.save_image(initialfile=default_name)
        if not path:
            return
        try:
            self.pixelized_image.value.save(path)
            name = path.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
            self.status.set(f"> SAVED: {name}")
        except Exception as e:
            self.status.set(f"> ERROR SAVING: {e}")


    # ── Theme ─────────────────────────────────────────────

    def _toggle_theme(self):
        theme.toggle_mode()
        self._app.root.configure(bg=theme.window_bg)
        self.update()


def _make_icon():
    size = 64
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    pix = img.load()
    colors = [
        (46, 46, 46),
        (181, 166, 66),
        (140, 39, 39),
        (233, 225, 212),
        (107, 142, 35),
    ]
    block = 8
    for y in range(0, size, block):
        for x in range(0, size, block):
            c = colors[((x // block) + (y // block) * 2) % len(colors)]
            for dy in range(block):
                for dx in range(block):
                    px, py = x + dx, y + dy
                    if px < size and py < size:
                        pix[px, py] = c
    draw = ImageDraw.Draw(img)
    for i in range(0, size + 1, block):
        draw.line([(i, 0), (i, size)], fill=(0, 0, 0, 60), width=1)
        draw.line([(0, i), (size, i)], fill=(0, 0, 0, 60), width=1)
    return img


def main():
    for i, arg in enumerate(sys.argv):
        if arg == '--theme' and i + 1 < len(sys.argv):
            theme.set_mode(sys.argv[i + 1])
            break
    app = App(title="Pixelizer", width=800, height=600, icon=_make_icon())
    app.mount(PixelizerApp())
    app.run()
