from PIL import Image, ImageDraw

from clemui import App, Signal, Component, VNode, VBox, HBox, Padding
from clemui.widgets import Frame, Label, Button, Canvas
from clemui.theme import theme
from launcher.plugin import discover_plugins, launch_plugin


CARD_COLS = 3
CARD_WIDTH = 180
CARD_HEIGHT = 100


THEME_ICONS = {
    "dark": "☀",
    "light": "☾",
}


class LauncherApp(Component):
    def __init__(self):
        super().__init__()
        self._grid_frame = None
        self._plugins = []
        self.status = Signal("Click an app to launch")
        self._launching = False

    # ── Layout ────────────────────────────────────────────

    def render(self):
        mode = theme.mode
        return VNode(VBox, spacing=0, pack={'fill': 'both', 'expand': True}, children=[
            VNode(Padding, padx=16, pady=(14, 6), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Label, text="Clemapps",
                          font=(theme.font_family, 14, "bold"), fg=theme.primary,
                          pack={'side': 'left', 'fill': 'x', 'expand': True}),
                    VNode(Button, text=THEME_ICONS[mode],
                          font=(theme.font_family, 12), command=self._toggle_theme,
                          bg=theme.primary, fg=theme.neutral),
                ]),
            ]),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Frame, pack={'fill': 'both', 'expand': True, 'padx': 16, 'pady': 10},
                  bg=theme.frame_bg, name='card_grid'),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(4, 4), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Label, text=self.status, font=theme.slider_font, fg=theme.grey,
                          pack={'side': 'left', 'fill': 'x', 'expand': True}),
                    VNode(Button, text="[ Refresh ]", command=self.refresh),
                ]),
            ]),
        ])

    # ── Lifecycle ─────────────────────────────────────────

    def _find_grid_frame(self, parent=None):
        if parent is None:
            parent = self._tk_widget
        for child in parent.winfo_children():
            try:
                if getattr(child, '_custom_name', None) == 'card_grid':
                    return child
            except Exception:
                pass
            found = self._find_grid_frame(child)
            if found:
                return found
        return None

    def did_mount(self):
        self._grid_frame = self._find_grid_frame()
        self._build_cards()

    def _build_cards(self):
        if not self._grid_frame:
            return
        for child in list(self._grid_frame.winfo_children()):
            child.destroy()

        self._plugins = discover_plugins()
        if not self._plugins:
            lbl = Label(master=self._grid_frame,
                         text="No apps found — add plugins/ folders with manifest.json",
                         font=theme.label_font, bg=theme.frame_bg, fg=theme.grey)
            lbl.pack(expand=True)
            return

        for i, p in enumerate(self._plugins):
            row = i // CARD_COLS
            col = i % CARD_COLS
            self._create_card(p, row, col)

        rows = (len(self._plugins) - 1) // CARD_COLS + 1
        for r in range(rows):
            self._grid_frame.grid_rowconfigure(r, weight=0)
        for c in range(CARD_COLS):
            self._grid_frame.grid_columnconfigure(c, weight=1, uniform='card')

    def _create_card(self, plugin, row, col):
        card = Canvas(master=self._grid_frame, bg=theme.primary, cursor='hand2',
                       highlightthickness=0)
        card.grid(row=row, column=col, padx=6, pady=6, sticky='nsew')
        card.grid_propagate(False)
        card.config(width=CARD_WIDTH, height=CARD_HEIGHT)

        name = plugin.get('name', 'App')
        desc = plugin.get('description', '')

        name_id = card.create_text(0, 0, text=name, anchor='center',
                                    font=(theme.font_family, 12, 'bold'), fill=theme.neutral)
        desc_id = None
        if desc:
            desc_id = card.create_text(0, 0, text=desc, anchor='center',
                                        font=theme.slider_font, fill=theme.neutral,
                                        width=CARD_WIDTH - 24)

        def _recenter(event=None):
            w = card.winfo_width()
            h = card.winfo_height()
            if w < 10 or h < 10:
                return
            if desc_id:
                card.coords(name_id, w // 2, h * 0.38)
                card.coords(desc_id, w // 2, h * 0.62)
                card.itemconfig(desc_id, width=w - 24)
            else:
                card.coords(name_id, w // 2, h // 2)

        card.bind('<Configure>', _recenter)
        card.after_idle(_recenter)

        def on_enter(e):
            card.config(bg=theme.secondary)

        def on_leave(e):
            card.config(bg=theme.primary)

        def on_click(e=None):
            self._launch(plugin)

        card.bind('<Enter>', on_enter)
        card.bind('<Leave>', on_leave)
        card.bind('<Button-1>', on_click)

    # ── Theme ─────────────────────────────────────────────

    def _toggle_theme(self):
        theme.toggle_mode()
        self._app.root.configure(bg=theme.window_bg)
        self.update()
        self._grid_frame = self._find_grid_frame()
        self._build_cards()

    # ── Actions ───────────────────────────────────────────

    def _launch(self, plugin):
        if self._launching:
            return
        self._launching = True
        name = plugin.get('name', 'App')
        self.status.set(f"> Launching {name}...")
        self._app.root.update()
        ok, err = launch_plugin(plugin)
        if ok:
            self.status.set(f"> {name} launched")
        else:
            self.status.set(f"> Failed: {err}")
        self._launching = False

    def refresh(self):
        if self._launching:
            return
        self._build_cards()
        self.status.set(f"> Refreshed — {len(self._plugins)} app(s) found")


def _make_icon():
    size = 64
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([2, 2, 62, 62], radius=14, fill=(46, 46, 46))
    draw.rounded_rectangle([8, 10, 56, 18], radius=4, fill=(100, 180, 240))
    draw.rounded_rectangle([8, 23, 56, 31], radius=4, fill=(107, 142, 35))
    draw.rounded_rectangle([8, 36, 56, 44], radius=4, fill=(181, 166, 66))
    draw.rounded_rectangle([8, 49, 38, 57], radius=4, fill=(200, 100, 100))
    return img


def main():
    app = App(title="Clemapps", width=660, height=420, icon=_make_icon())
    app.mount(LauncherApp())
    app.run()
