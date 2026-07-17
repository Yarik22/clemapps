import subprocess
import sys

from PIL import Image, ImageDraw

from clemui import App, Signal, Component, VNode, VBox, HBox, Padding
from clemui.widgets import Frame, Label, Button, Treeview, Menu
from clemui.theme import theme
from phoneviewer.devices import (
    get_adb_path,
    get_scrcpy_path,
    list_available,
    connect_wireless,
    load_devices,
    save_devices,
    Device,
    get_tcpip_port,
    tcpip_enable,
    get_device_ip,
    _run,
)


WINGET_CMD = "winget install Genymobile.scrcpy"

COLUMNS = ("Type", "Name", "Address", "Status")
COL_WIDTHS = (50, 220, 220, 80)

THEME_ICONS = {
    "dark": "☀",
    "light": "☾",
}


class PhoneViewerApp(Component):
    def __init__(self):
        super().__init__()
        self._auto_scan_id = None
        self._prev_connected_count = -1
        self._launch_proc = None
        self._tree = None
        self._tcpip_done = set()

        self.status = Signal("> Checking scrcpy...")
        self.has_scrcpy = Signal(False)
        self.is_launching = Signal(False)
        self.selected_serial = Signal("")
        self.device_count = Signal(0)

        self._can_launch = Signal('disabled')
        self._can_remember = Signal('disabled')

    # ── Layout ────────────────────────────────────────────

    def render(self):
        return VNode(VBox, spacing=0, pack={'fill': 'both', 'expand': True}, children=[
            VNode(Padding, padx=8, pady=(8, 8), children=[
                VNode(HBox, spacing=8, children=[
                    VNode(Button, text="[ Remember USB ]", command=self.remember_usb,
                          state=self._can_remember),
                    VNode(Button, text="[ Launch ]", command=self.launch_selected,
                          state=self._can_launch),
                    VNode(Label, text="", pack={'side': 'left', 'fill': 'x', 'expand': True}),
                    VNode(Button, text=THEME_ICONS[theme.mode],
                          font=(theme.font_family, 12), command=self._toggle_theme,
                          bg=theme.primary, fg=theme.neutral),
                ]),
            ]),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(6, 0), children=[
                VNode(Label, text="Devices", font=(theme.font_family, 11, "bold"),
                      fg=theme.primary, anchor='w'),
            ]),
            VNode(Treeview,
                  props={"columns": COLUMNS, "show": "headings", "height": 8},
                  pack={"fill": "both", "expand": True, "padx": 8, "pady": 4}),
            self._notice_section(),
            VNode(Frame, height=1, bg=theme.grey),
            VNode(Padding, padx=8, pady=(4, 4), children=[
                VNode(Label, text=self.status, font=theme.slider_font, fg=theme.grey),
            ]),
        ])

    def _notice_section(self):
        if not self.has_scrcpy.value:
            return self._notice_install()
        if self.device_count.value > 0:
            return VNode(Padding, padx=8, pady=(4, 0), children=[
                VNode(Label, text="Select a device and click [ Launch ]",
                      font=theme.label_font, fg=theme.grey, anchor='n'),
            ])
        return VNode(Padding, padx=8, pady=(20, 0), children=[
            VNode(Label, text="Connect your phone via USB, [ Remember USB ] to save for wireless (enable usb debugging mode)",
                  font=theme.label_font, fg=theme.grey, anchor='n'),
        ])

    def _notice_install(self):
        return VNode(Padding, padx=16, pady=(20, 0), pack={'fill': 'both'}, children=[
            VNode(Frame, bg=theme.tertiary, pack={'padx': 8, 'pady': 8, 'expand': True, 'fill': 'both'}, children=[
                VNode(VBox, spacing=6, children=[
                    VNode(Label, text="SCRCPY NOT FOUND", font=(theme.font_family, 14, "bold"),
                          fg=theme.neutral, anchor='center', bg=theme.tertiary),
                    VNode(Label, text="PhoneViewer requires scrcpy to stream your device screen.",
                          font=theme.label_font, fg=theme.neutral, anchor='center', bg=theme.tertiary),
                    VNode(Label, text=f"Install it with winget:",
                          font=theme.label_font, fg=theme.neutral, anchor='center', bg=theme.tertiary),
                    VNode(Label, text=f"  {WINGET_CMD}",
                          font=(theme.font_family, 11, "bold"), fg=theme.secondary,
                          anchor='center', bg=theme.tertiary),
                    VNode(Button, text="[ Install scrcpy ]", command=self.install_scrcpy),
                ]),
            ]),
        ])

    # ── Lifecycle ─────────────────────────────────────────

    def startup_check(self):
        scrcpy_path = get_scrcpy_path()
        self.has_scrcpy.set(scrcpy_path is not None)

        if scrcpy_path:
            adb_path = get_adb_path()
            parts = [f"scrcpy: {scrcpy_path}"]
            if adb_path:
                parts.append(f"adb: {adb_path}")
            else:
                parts.append("adb: not found")
            self.status.set(f"> {' | '.join(parts)}")
        else:
            self.status.set(f"> scrcpy not found — install it to get started")

    def _recalc_launch(self, _=None):
        self._can_launch.set(
            'normal' if (self.has_scrcpy.value and not self.is_launching.value and bool(self.selected_serial.value)) else 'disabled'
        )

    def _recalc_remember(self, _=None):
        serial = self.selected_serial.value
        is_usb = bool(serial) and ':' not in serial and not serial.startswith('adb-')
        self._can_remember.set(
            'normal' if (self.has_scrcpy.value and not self.is_launching.value and is_usb) else 'disabled'
        )

    def _find_treeview(self, parent=None):
        if parent is None:
            parent = self._tk_widget
        for child in parent.winfo_children():
            try:
                if child.winfo_class() == 'Treeview':
                    return child
            except Exception:
                pass
            found = self._find_treeview(child)
            if found:
                return found
        return None

    def did_mount(self):
        self._tree = self._find_treeview()
        if self._tree:
            for i, col in enumerate(COLUMNS):
                self._tree.heading(col, text=col)
                self._tree.column(col, width=COL_WIDTHS[i])
            self._tree.bind('<<TreeviewSelect>>', self._on_tree_select)
            self._tree.bind('<Button-3>', self._show_context_menu)

        self.has_scrcpy.watch(self._recalc_launch)
        self.has_scrcpy.watch(self._recalc_remember)
        self.is_launching.watch(self._recalc_launch)
        self.is_launching.watch(self._recalc_remember)
        self.selected_serial.watch(self._recalc_launch)
        self.selected_serial.watch(self._recalc_remember)
        self._signal_cleanups.append(lambda: self.has_scrcpy.unwatch(self._recalc_launch))
        self._signal_cleanups.append(lambda: self.has_scrcpy.unwatch(self._recalc_remember))
        self._signal_cleanups.append(lambda: self.is_launching.unwatch(self._recalc_launch))
        self._signal_cleanups.append(lambda: self.is_launching.unwatch(self._recalc_remember))
        self._signal_cleanups.append(lambda: self.selected_serial.unwatch(self._recalc_launch))
        self._signal_cleanups.append(lambda: self.selected_serial.unwatch(self._recalc_remember))

        self._recalc_launch()
        self._recalc_remember()
        self._schedule_auto_scan()

    def _schedule_auto_scan(self):
        self.scan()
        if self.has_scrcpy.value:
            self._auto_scan_id = self._app.root.after(3000, self._schedule_auto_scan)

    def did_unmount(self):
        super().did_unmount()
        if self._auto_scan_id:
            self._app.root.after_cancel(self._auto_scan_id)

    # ── Treeview ──────────────────────────────────────────

    def _on_tree_select(self, event):
        if not self._tree:
            return
        sel = self._tree.selection()
        self.selected_serial.set(sel[0] if sel else "")

    def _show_context_menu(self, event):
        if not self._tree:
            return
        item = self._tree.identify_row(event.y)
        if not item:
            return
        self._tree.selection_set(item)
        self.selected_serial.set(item)
        saved = load_devices()
        if not any(d.serial == item for d in saved):
            return
        menu = Menu(master=self._app.root, tearoff=False)
        menu.add_command(label="Forget device", command=lambda: self._forget_device(item))
        menu.post(event.x_root, event.y_root)

    def _forget_device(self, serial):
        saved = load_devices()
        saved = [d for d in saved if d.serial != serial]
        save_devices(saved)
        adb = get_adb_path()
        if adb:
            _run([adb, 'disconnect', serial], timeout=5)
        self._prev_connected_count = -1
        self.scan()

    def _enable_tcpip(self, serial):
        if serial in self._tcpip_done:
            return
        port = get_tcpip_port(serial)
        if port is None or port != "5555":
            ok, err = tcpip_enable(serial)
            if ok:
                self.status.set(f"> Enabled tcpip:5555 on {serial}")
                self._tcpip_done.add(serial)
            else:
                self.status.set(f"> tcpip failed on {serial}: {err}")
        else:
            self._tcpip_done.add(serial)

    def scan(self):
        if not self._tree:
            return

        adb = get_adb_path()
        available = []
        err = ""
        if adb:
            available, err = list_available()
            if err:
                self.status.set(f"> scan: {err}")

        usb_devices = [d for d in available if ':' not in d.serial and not d.serial.startswith('adb-')]
        wifi_devices = [d for d in available if d not in usb_devices]
        saved = load_devices()
        connected_serials = {d.serial for d in available}

        for d in usb_devices + wifi_devices:
            if not d.serial.startswith('adb-'):
                self._enable_tcpip(d.serial)

        count = len(available)
        if count != self._prev_connected_count:
            self._prev_connected_count = count
            if count == 0:
                self.status.set("> No devices connected")
            else:
                parts = []
                if usb_devices:
                    parts.append(f"{len(usb_devices)} USB")
                if wifi_devices:
                    parts.append(f"{len(wifi_devices)} WiFi")
                self.status.set(f"> {', '.join(parts)} connected — scanning every 3s")

        rows = []
        for d in usb_devices:
            label = d.name if d.name != d.serial else d.serial
            rows.append(('USB', label, d.serial, 'Connected', d.serial))
        for d in wifi_devices:
            if d.serial.startswith('adb-'):
                continue
            rows.append(('WiFi', d.name, d.serial, 'Connected', d.serial))
        for d in saved:
            if d.serial in connected_serials:
                continue
            if d.serial.startswith('adb-'):
                continue
            rows.append(('WiFi', d.name, d.serial, 'Saved', d.serial))

        rows.sort(key=lambda r: (r[0], r[1].lower()))

        prev = self.selected_serial.value
        self._tree.delete(*self._tree.get_children())
        for type_, name, addr, status, serial in rows:
            self._tree.insert('', 'end', iid=serial, values=(type_, name, addr, status))

        self.device_count.set(len(rows))

        if prev:
            all_serials = connected_serials | {d.serial for d in saved}
            if prev in all_serials:
                try:
                    self._tree.selection_set(prev)
                except Exception:
                    self.selected_serial.set("")
            else:
                self.selected_serial.set("")

    # ── Remember USB ──────────────────────────────────────

    def remember_usb(self):
        serial = self.selected_serial.value
        if not serial or ':' in serial or serial.startswith('adb-'):
            return

        self.status.set(f"> Enabling tcpip on {serial}...")
        self._app.root.update()
        ok, err = tcpip_enable(serial)
        if not ok:
            self.status.set(f"> tcpip failed on {serial}: {err}")
            return

        self._app.root.after(1500, lambda: self._finish_remember(serial))

    def _finish_remember(self, serial):
        ip = get_device_ip(serial)
        if not ip:
            self.status.set(f"> Could not get IP — is WiFi on?")
            return

        wifi_serial = f"{ip}:5555"
        saved = load_devices()
        saved = [d for d in saved if d.serial != wifi_serial]
        saved.append(Device(serial=wifi_serial, name=serial, ip=ip, port=5555))
        save_devices(saved)

        ok, err = connect_wireless(ip, 5555)
        if ok:
            self.status.set(f"> Saved {serial} as {wifi_serial} — wireless connect OK, you can now disconnect USB")
        else:
            self.status.set(f"> Saved {serial} as {wifi_serial} — verify step: {err}")

        self._tcpip_done.add(serial)
        self._prev_connected_count = -1
        self._app.root.after(500, self.scan)

    # ── Launch ────────────────────────────────────────────

    def launch_selected(self):
        serial = self.selected_serial.value
        if not serial:
            self.status.set("> Select a device first")
            return

        adb = get_adb_path()
        if not adb:
            self.status.set("> adb not found")
            return

        available, _ = list_available()
        connected_serials = {d.serial for d in available}

        if serial not in connected_serials:
            self.status.set(f"> Connecting to {serial}...")
            self._app.root.update()
            if ':' in serial:
                ip, port_str = serial.rsplit(':', 1)
                port = int(port_str) if port_str.isdigit() else 5555
            else:
                ip, port = serial, 5555
            ok, err = connect_wireless(ip, port)
            if not ok:
                self.status.set(f"> Failed to connect — {err}")
                return
            self.is_launching.set(True)
            self._poll_connect(serial, 0)
        else:
            self._launch(serial)

    def _poll_connect(self, serial, attempt):
        if attempt > 10:
            self.status.set(f"> Timed out waiting for {serial} — try again")
            self.is_launching.set(False)
            return
        adb = get_adb_path()
        ok, out, _ = _run([adb, 'devices', '-l'], timeout=5) if adb else (False, "", "")
        if ok and serial in out:
            self.status.set(f"> Connected! Launching scrcpy for {serial}...")
            self._launch(serial)
        else:
            self._app.root.after(500, lambda: self._poll_connect(serial, attempt + 1))

    def _launch(self, serial):
        if self.is_launching.value:
            return
        scrcpy = get_scrcpy_path()
        if not scrcpy:
            self.status.set("> scrcpy not found — click [ Install scrcpy ]")
            return
        self.status.set(f"> Launching scrcpy for {serial}...")
        self.is_launching.set(True)
        self._launch_proc = subprocess.Popen(
            [scrcpy, '-s', serial, '--window-title', f'scrcpy - {serial}'],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self._poll_launch()

    def _poll_launch(self):
        if self._launch_proc is None:
            return
        rc = self._launch_proc.poll()
        if rc is not None:
            self._launch_proc = None
            self.is_launching.set(False)
            self.status.set(f"> scrcpy exited (code {rc})")
        else:
            self._app.root.after(500, self._poll_launch)

    # ── Install ───────────────────────────────────────────

    def install_scrcpy(self):
        self.status.set("> Installing scrcpy via winget...")
        self._app.root.update()
        result = subprocess.run(WINGET_CMD.split(), capture_output=True, text=False,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode == 0:
            self.status.set("> scrcpy installed! Restarting...")
            self._app.root.update()
            self._app.root.after(500, self._restart_app)
        else:
            err = result.stderr.decode('utf-8', errors='replace')[:200]
            self.status.set(f"> Installation failed: {err}")

    def _restart_app(self):
        self._app.root.destroy()
        python = sys.executable
        subprocess.Popen([python, '-m', 'phoneviewer', '--theme', theme.mode],
                         creationflags=subprocess.CREATE_NO_WINDOW)
        sys.exit()

    # ── Theme ─────────────────────────────────────────────

    def _toggle_theme(self):
        theme.toggle_mode()
        self._app.root.configure(bg=theme.window_bg)
        self.update()
        self._tree = self._find_treeview()
        if self._tree:
            for i, col in enumerate(COLUMNS):
                self._tree.heading(col, text=col)
                self._tree.column(col, width=COL_WIDTHS[i])
            self._tree.bind('<<TreeviewSelect>>', self._on_tree_select)
            self._tree.bind('<Button-3>', self._show_context_menu)
        self._recalc_launch()
        self._recalc_remember()


def _make_icon():
    size = 64
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    dark = (46, 46, 46)
    screen = (100, 180, 240)
    accent = (107, 142, 35)
    yellow = (181, 166, 66)
    draw.rounded_rectangle([8, 4, 56, 60], radius=8, fill=dark)
    draw.rectangle([14, 12, 50, 54], fill=screen)
    draw.ellipse([29, 6, 35, 10], fill=accent)
    draw.rectangle([24, 56, 40, 58], fill=dark)
    draw.ellipse([30, 57, 34, 58], fill=yellow)
    return img


def main():
    for i, arg in enumerate(sys.argv):
        if arg == '--theme' and i + 1 < len(sys.argv):
            theme.set_mode(sys.argv[i + 1])
            break
    app = App(title="PhoneViewer", width=800, height=600, icon=_make_icon())
    comp = PhoneViewerApp()
    comp.startup_check()
    app.mount(comp)
    app.run()
