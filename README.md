# ENCOM OS-12

A Linux text console inspired by the touch terminal in *TRON: Legacy*. The framed window holds your interactive shell on its own pseudoterminal. The sidebar shows live host data, a local file index and an excerpt of the running terminal implementation. The keyboard below the shell accepts taps and mouse clicks.

![ENCOM console running on Debian](docs/console.png)

## Run from a checkout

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

On the host, log in as the account you use over SSH. Start the shared console **on the physical VT** to enable direct touch there:

```sh
./encom-os12 --share
```

This creates or rejoins the `os12` session on a dedicated tmux socket named `encom`. Every attached client sees the same shell, output, active panel and typed command. The machine needs a reachable SSH server. On Debian or Ubuntu the package is `openssh-server` and the systemd unit is `ssh`. On Arch the package is `openssh` and the unit is `sshd`.

In Windows Terminal, PowerShell or a Linux terminal with OpenSSH installed, replace `user@host` with the same Linux account and the host's name or IP:

```sh
ssh -t user@host tmux -L encom attach -f ignore-size -t os12
```

For a view-only client:

```sh
ssh -t user@host tmux -L encom attach -r -t os12
```

The laptop can disconnect and rejoin while the shell continues. To detach, press Ctrl+B, release, then press D. Typing `exit` at the ENCOM shell ends the session for everyone. The host sets the shared terminal size. A smaller laptop window shows a cropped viewport. View-only applies to that attachment; anyone who can log in as the same Unix user already has that account's permissions.

## Install a local package

**Debian and Ubuntu** — install `make` and `dpkg-dev`, then:

```sh
make deb
sudo apt install ./dist/encom-os12_0.1.0_all.deb
```

**Arch** — install `base-devel`, then run the following as your normal user:

```sh
makepkg -si
```

After either install, run `encom-os12` or `encom-os12 --share` from any directory. To distribute updates later, publish the Debian package in a signed APT repository or the Arch package in a pacman repository. For the AUR, publish a downloadable tagged source archive, change the local-checkout PKGBUILD to build that archive under `$srcdir`, add its checksum and generate `.SRCINFO` with `makepkg --printsrcinfo`.

## Verification

The packaged launcher was exercised in Arch Linux, Debian 13 and Ubuntu 26.04 containers. Two SSH clients attached to the same session. The checks covered remote command execution visible on the host, a view-only attachment, file-index toggling, a terminal mouse click on an on-screen key, disconnect, reconnect and shell exit.

Run `python3 -m unittest discover -s tests -v` for the touch-event tests. They cover coordinate rotation, dropped frames, virtual-console switching and edge coordinates. Physical touchscreen calibration and the appearance of a hardware console font still need a device test.

## License

The original code and documentation are MIT licensed. See [LICENSE](LICENSE).
