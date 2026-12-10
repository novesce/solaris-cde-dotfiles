# Solaris CDE dotfiles for Plasma

This package is for an Arch-based system with Plasma 6.8 or newer. It includes the custom Front Panel and clock, Commonality-based appearance, four workspaces, the Patchouli wallpaper, and themes for Vivaldi and Spicetify. It installs shared assets under `/usr/share`. Each user applies the desktop settings from their own Plasma session.

## Install

Clone this repository and build as a regular user with Arch's `base-devel` tools installed.

```bash
git clone https://github.com/novesce/solaris-cde-dotfiles.git
cd solaris-cde-dotfiles
makepkg -si
```

Open **System Settings → Appearance → Global Theme** and select **Solaris CDE**. The appearance settings apply the Solaris palette, Plasma style, icon theme, Lucida fonts, and window decoration. In **Choose what to apply**, select **Desktop layout** for the Front Panel, Patchouli wallpaper, and auto-hiding top taskbar. Choose the titlebar layout option to apply the CDE button placement. Plasma replaces your current panels and desktop widgets when you select a desktop layout.

From a Plasma terminal, `solaris-cde-apply --desktop-only` is the alternative that keeps your existing taskbar widgets and sets up the four workspaces and the lock wallpaper. Run `solaris-cde-apply --with-login` to also apply installed app themes and configure the active display manager with sudo.

The terminal setup selects the `Solaris 9 Modern` Konsole profile, which uses the Solaris indigo palette and a wider terminal with 14 px Lucida Typewriter. The white `Solaris 9 dtterm` profile remains available in Konsole. Dolphin uses the bundled `Solaris CDE File Manager` scheme. The setup also applies the CDE title-bar colors, bevels, and pixel font to GTK 3 and GTK 4. A session unit restores the GTK Close button when Plasma syncs the stock CDE button layout. Reopen running GTK apps to see their updated fonts and title bars.

The dock sits at the bottom and the taskbar auto-hides at the top. The terminal setup retains custom workspace names and names stock workspaces One through Four. The dock gets a crimson frame when it has focus or when the current workspace has no visible application windows. Plasma's default Meta+Alt+P shortcut cycles focus through the panels.

## Performance Meter

Click `cpu disk` on the Front Panel to open Plasma System Monitor and activate the bars. Once enabled, the meter stays active across sessions. It samples CPU use and completed physical-drive transfers every two seconds. The bars switch from blue to red above 50% CPU and 20 disk operations per second. The disk bar has a 40 operations/s scale, and the tooltip shows the full measured rate.

## Hyfetch

The optional trans preset uses truecolor stripes and a compact Fastfetch layout sized for the modern terminal profile. With Hyfetch and Fastfetch installed, run this in Konsole.

```bash
hyfetch --config-file=/usr/share/solaris-cde/hyfetch/transgender.json
```

## Login screen

`sudo solaris-cde-login` can be run independently. It applies the wallpaper and palette to Plasma Login Manager. On SDDM it selects the stock Breeze greeter and applies the wallpaper. It keeps the existing display manager, session settings, and authentication behavior. The lock screen uses the same wallpaper and inherits the session palette.

## App themes

Vivaldi, Spotify, and Spicetify are optional. Their themes are included even if the apps are absent. For automatic activation, quit Vivaldi and Spotify before running `solaris-cde-apply --apps-only`. The Vivaldi settings apply to its last-used profile under the standard Linux config path. The importable `Solaris-CDE-Vivaldi.zip` and CSS are in `/usr/share/solaris-cde/vivaldi`.

Both app themes use the bundled Solaris CDE Pixel fonts, traced from the same 14 px X.Org bitmap glyphs used in the Front Panel. Vivaldi applies the font to its interface and Start Page. Spicetify also uses the matching fixed-width face for playback times.

Spotify and Spicetify are available separately from the AUR. With a working Spicetify installation, setup copies the theme into its theme directory and runs its standard apply command. If Spicetify requires a Spotify build it can write to, follow its Linux setup for that build. The package does not change permissions on Spotify. The theme files are also in `/usr/share/solaris-cde/spicetify`.

## Settings and backups

The first application of each component saves existing files under `${XDG_STATE_HOME:-$HOME/.local/state}/solaris-cde`. Greeter backups are in `/var/lib/solaris-cde/original-greeter`. The package excludes browser profiles, Spotify account data, and existing user config files. Restore desktop files while logged out of Plasma. Restore the saved `kdedefaults` directory as well, or remove the generated directory if the backup has none.

## Editing the dotfiles

The package installs the contents of `payload/usr`. Edit the theme and configuration files there, then build again with `makepkg -f`.

To rebuild the pixel fonts, run `python tools/build-pixel-fonts.py` with Pillow, FontTools, Fontconfig, and the X.Org 75 dpi fonts installed.

## Sources

The Front Panel uses [public CDE artwork and behavior](https://github.com/cdesktopenv/cde), screenshot-derived colors and spacing, and X.Org bitmap fonts. The desktop and window decoration use the installed Commonality Sol theme as their base. Its license and the CDE and font notices are included. The Patchouli image is a personal wallpaper supplied for this setup. The bundle does not grant rights to redistribute that image.

© 1989 Sun Microsystems, Inc. Sun design patents pending in the U.S. and foreign countries. OPEN LOOK is a trademark of AT&T. Used by written permission of the owners. © 1986, 1985 Bigelow & Holmes. Lucida is a registered trademark of Bigelow & Holmes. Permission to use the Lucida trademark is granted only in association with the images and fonts described in the [font notice](payload/usr/share/licenses/solaris-cde-dotfiles/LICENSE.font-bh).
