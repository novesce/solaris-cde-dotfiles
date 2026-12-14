pkgname=solaris-cde-dotfiles
pkgver=1.4.2
pkgrel=18
pkgdesc='Solaris CDE appearance, Front Panel and app themes for Plasma 6'
arch=('any')
url='https://github.com/novesce/solaris-cde-dotfiles'
license=('GPL-2.0-or-later' 'LGPL-2.1-or-later' 'OFL-1.1' 'CC-BY-SA-3.0' 'custom:font-notices' 'custom:wallpaper')
depends=('plasma-desktop>=6.8' 'plasma-workspace>=6.8' 'aurorae>=6.8'
         'plasma5support' 'plasma-systemmonitor' 'systemsettings' 'kde-cli-tools' 'kde-gtk-config' 'breeze-gtk' 'kdeplasma-addons'
         'dolphin' 'kate' 'konsole' 'qt6-tools' 'python' 'procps-ng' 'util-linux'
         'xorg-fonts-75dpi' 'xorg-fonts-100dpi' 'xorg-fonts-misc'
         'noto-fonts' 'noto-fonts-cjk')
optdepends=('plasma-login-manager: greeter palette and wallpaper support'
            'sddm: alternate greeter with Breeze wallpaper support'
            'sudo: apply greeter settings from the desktop setup'
            'print-manager: printer control in the Front Panel'
            'vivaldi: apply the included browser theme'
            'firefox: apply the browser theme and website pixel fonts'
            'firefox-nightly-bin: apply the browser theme and website pixel fonts to Nightly'
            'spotify: use the included Spotify theme'
            'spicetify-cli: apply the Spotify theme'
            'hyfetch: render the optional trans preset'
            'fastfetch: compact backend for the Hyfetch preset')
install=solaris-cde-dotfiles.install
options=('!strip' '!debug')

package() {
    cp -a "$startdir/payload/etc" "$startdir/payload/usr" "$pkgdir/"
}
