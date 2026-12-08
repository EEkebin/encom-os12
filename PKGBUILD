# Local checkout build. Run makepkg from the project root.
pkgname=encom-os12
pkgver=0.1.0
pkgrel=1
pkgdesc="ENCOM-inspired touchscreen terminal with a shared live shell"
arch=('any')
url="https://github.com/EEkebin/encom-os12"
license=('MIT')
depends=('python' 'python-pyte' 'python-evdev' 'tmux>=3.2')
optdepends=('openssh: attach to the console from another machine')
makedepends=('make')

package() {
    make -C "$startdir" install DESTDIR="$pkgdir" PREFIX=/usr
}
