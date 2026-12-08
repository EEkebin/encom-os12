# ENCOM OS-12

A text console for Windows, macOS and Linux inspired by the touch terminal in *TRON: Legacy*. Its framed window runs PowerShell on Windows or your interactive shell on macOS and Linux. The sidebar shows live host data and a file index. The keyboard below the shell accepts taps and mouse clicks.

![ENCOM console running on Debian](docs/console.png)

## Windows

From a checkout in PowerShell, install the app in a virtual environment. Python 3.14 x64 has wheels for both Windows terminal dependencies.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\encom-os12.exe
```

To host a shared **Windows** session, install psmux with `winget install -e --id marlocarlo.psmux`, reopen PowerShell and use `.\.venv\Scripts\encom-os12.exe --share`. This runs Windows processes using ConPTY. To open the **Ubuntu WSL** version from Windows Terminal, use `wsl -d Ubuntu -- encom-os12 --share` after installing the Debian package in that distro.

## macOS

From a checkout, use Homebrew Python and tmux:

```sh
brew install python tmux
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/encom-os12 --share
```

## Linux

On Arch, install the runtime packages with `sudo pacman -S --needed python python-pyte python-evdev tmux`. On Debian or Ubuntu, use `sudo apt install python3 python3-pyte python3-evdev tmux`.

From the checkout, run:

```sh
./encom-os12
```

Use a UTF-8 terminal. A wide window around 160–200 columns and 45–60 rows comes closest to the reference. Below 92 columns the shell and keyboard take the full width. The minimum size is 60 × 20. Colors and glyphs follow the capabilities and font of the display.

Your keyboard goes straight to your shell. Try `pwd`, `ls`, pipelines, or Ctrl+C. The touch keyboard includes one-shot Shift and Ctrl, a second symbol layer and a space bar. Type `exit` to close the shell and console. F2 or the sidebar title toggles the file index. On a narrow display, tap the shell's status bar to open the index. Use the arrow keys and Enter to inspect entries, Backspace for the parent directory and Escape to return to typing. The touch controls provide the same navigation.

## Use the physical touchscreen

Log in on a local Linux virtual console such as `/dev/tty2` and start the program there. ENCOM discovers udev touchscreen devices and maps a single contact to terminal cells. It supports screens reporting `BTN_TOUCH`, `ABS_X` and `ABS_Y`, including multi-touch devices that expose a primary pointer. In a desktop terminal, taps work when the terminal translates them into mouse clicks.

```sh
./encom-os12 --list-touch
./encom-os12 --touch /dev/input/event7 --rotate 90
```

Replace the event path with your device. Rotation accepts 0, 90, 180 and 270 degrees clockwise. The user running ENCOM needs read access to that event node. For a one-session test with the `acl` tools installed, use `sudo setfacl -m "u:$(id -un):r" /dev/input/event7` on the identified touchscreen. Run ENCOM as your normal user. Use `--no-touch` for keyboard and terminal mouse input only.

## Share the same screen over SSH

On the host, use the same account that you will log into over SSH. Start the installed launcher with `--share`. For direct Linux touchscreen input, do this on the physical VT.

```sh
encom-os12 --share
```

Every client sees the same shell, output and open panel. The host needs a reachable SSH server and the ENCOM launcher on the SSH account's PATH. For a virtual environment install, add its `bin` directory (macOS) or `Scripts` directory (Windows) to that account's PATH, or give SSH the full launcher path. macOS provides SSH through Remote Login. Windows provides the OpenSSH Server optional feature. On Debian and Ubuntu the server package is `openssh-server`. On Arch it is `openssh`.

From Windows, macOS or Linux, use the host's SSH account and address:

```sh
ssh -t user@host encom-os12 --attach
```

For a view-only client:

```sh
ssh -t user@host encom-os12 --attach --view-only
```

If ENCOM is installed on your laptop too, `encom-os12 --connect user@host` wraps the same SSH command. Add `--view-only` to observe. SSH aliases in your client config work here. For another machine to reach WSL directly, its SSH server and listening port must be reachable from that machine.

To detach, press Ctrl+B, release, then press D. You can reconnect while the shell continues. Typing `exit` at the ENCOM shell ends the session for everyone. A smaller laptop window may show a cropped viewport. View-only applies to that attachment. Anyone logged in as the host account already has its permissions.

## Install a local package

**Debian and Ubuntu** — install `make` and `dpkg-dev`, then:

```sh
make deb
sudo apt install ./dist/encom-os12_0.2.0_all.deb
```

**Arch** — install `base-devel`, then run the following as your normal user:

```sh
makepkg -si
```

After either install, run `encom-os12` or `encom-os12 --share` from any directory. To distribute updates later, publish the Debian package in a signed APT repository or the Arch package in a pacman repository. For the AUR, publish a downloadable tagged source archive, change the local-checkout PKGBUILD to build that archive under `$srcdir`, add its checksum and generate `.SRCINFO` with `makepkg --printsrcinfo`.

## Verification

For an installed Linux or macOS build, `python3 tests/smoke_posix.py` launches two isolated terminals, runs shell arithmetic, checks read-only input and opens the file index. This passed on a macOS runner and in Ubuntu WSL 2. The native Windows build also passed a two-client test using a live PowerShell process. Windows OpenSSH was exercised against a Linux-hosted console, and Windows Terminal's WSL entry route was tested using a Windows pseudoterminal.

The packaged launcher was exercised in Arch Linux, Debian 13 and Ubuntu 26.04 containers. Two SSH clients attached to the same session. The checks covered remote command execution visible on the host, a view-only attachment, file-index toggling, a terminal mouse click on an on-screen key, disconnect, reconnect and shell exit.

Run `python3 -m unittest discover -s tests -v` for the touch-event tests. They cover coordinate rotation, dropped frames, virtual-console switching and edge coordinates. Physical touchscreen calibration and the appearance of a hardware console font still need a device test.

## License

The original code and documentation are MIT licensed. See [LICENSE](LICENSE).
