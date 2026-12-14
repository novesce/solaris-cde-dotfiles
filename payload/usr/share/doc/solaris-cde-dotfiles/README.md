# Solaris CDE dotfiles for Plasma

This package is for an Arch-based system with Plasma 6.8 or newer. It includes the custom Front Panel and clock, Commonality-based appearance, four workspaces, the Patchouli wallpaper, and themes for Vivaldi and Spicetify. It installs shared assets under `/usr/share`. Each user applies the desktop settings from their own Plasma session.

## Install

Clone this repository and build as a regular user with Arch's `base-devel` tools installed.

```bash
git clone https://github.com/novesce/solaris-cde-dotfiles.git
cd solaris-cde-dotfiles
makepkg -si
```

Open **System Settings → Appearance → Global Theme** and select **Solaris CDE**. In **Choose what to apply**, select **Desktop layout** for the Front Panel, the One, Two, Three, and Four workspaces, the Patchouli wallpaper, and the auto-hiding top taskbar. Select the title-bar layout to put the one-click Close button on the top left and Minimize and Maximize on the right. Plasma replaces your current panels and desktop widgets when you select a desktop layout.

From a Plasma terminal, `solaris-cde-apply --desktop-only` is the alternative that keeps your existing taskbar widgets and sets up the four workspaces and the lock wallpaper. Run `solaris-cde-apply --with-login` to also apply installed app themes and configure the active display manager with sudo.

The desktop layout and terminal setup apply the CDE title-bar colors, bevels, and pixel font to GTK 3 and GTK 4. If you apply the theme’s appearance only, the GTK styling is applied when you next sign in. Reopen running GTK apps to see their updated fonts and title bars.

The Front Panel and the Solaris CDE sign-in setup both configure the four workspaces and select the `Solaris 9 Modern` Konsole profile. It uses the Solaris indigo palette and a wider terminal with 14 px Lucida Typewriter. If you have already selected the white `Solaris 9 dtterm` profile, the setup keeps it selected. Run `solaris-cde-apply --session-defaults` to apply the workspaces and Konsole profile immediately while keeping your panels and widgets. Reopen Konsole to load the updated profile. The full terminal setup also applies the bundled `Solaris CDE File Manager` scheme to Dolphin.

The desktop layout creates the top bar with the CDE Applications icon, quick launchers, a text task list, and the system tray. Pinned apps and open windows share one row. To update an existing top bar and keep its pinned apps, use `solaris-cde-apply --desktop-only`. The setup retains custom workspace names and extra workspaces. The dock gets a crimson frame when it has focus or when the current workspace has no visible application windows. Plasma's default Meta+Alt+P shortcut cycles focus through the panels.

## Performance Meter

The CPU and disk bars start when the Front Panel loads. Click `cpu disk` to open Plasma System Monitor. A native sampler reads the Linux CPU and physical-drive counters every two seconds inside Plasma. Sampling stops when the meter is hidden. The bars switch from blue to red above 50% CPU and 20 disk operations per second. The disk bar has a 40 operations/s scale, and the tooltip shows the full measured rate.

Solaris CDE defaults to instant desktop transitions, including KDE Overview. Set a different animation speed in System Settings to override the default.

For a faster hot corner, run `solaris-cde-apply --lightweight-overview`. It opens the Solaris CDE workspace and window switcher, which uses titles and app icons instead of live previews. Enter opens the selected window and Esc closes the switcher. KDE Overview stays available on Meta+W. Run `solaris-cde-apply --standard-overview` to return the corner to KDE Overview.

## Hyfetch

The optional trans preset uses truecolor stripes and a compact Fastfetch layout sized for the modern terminal profile. With Hyfetch and Fastfetch installed, run this in Konsole.

```bash
hyfetch --config-file=/usr/share/solaris-cde/hyfetch/transgender.json
```

## Login screen

`sudo solaris-cde-login` can be run independently. It applies the wallpaper and palette to Plasma Login Manager. On SDDM it selects the stock Breeze greeter and applies the wallpaper. It keeps the existing display manager, session settings, and authentication behavior. The lock screen uses the same wallpaper and inherits the session palette.

## App themes

Vivaldi, Spotify, and Spicetify are optional. The desktop layout, sign-in check, and Front Panel browser launcher apply the Vivaldi theme as a default the first time they find the browser closed. To reapply it manually, quit Vivaldi and run `solaris-cde-apply --vivaldi-only`. To apply both app themes, quit Vivaldi and Spotify and run `solaris-cde-apply --apps-only`. The Vivaldi settings apply to its last-used profile under the standard Linux config path. The importable `Solaris-CDE-Vivaldi.zip` and CSS are in `/usr/share/solaris-cde/vivaldi`.

Both app themes use the bundled Solaris CDE Pixel fonts, traced from the same 14 px X.Org bitmap glyphs used in the Front Panel. Vivaldi applies the font to its interface and Start Page. Spicetify also uses the matching fixed-width face for playback times.

KDE, Konsole, GTK, Vivaldi’s interface, Spotify, and Spicy Lyrics use the Solaris fonts for Latin. The bundled Solaris CDE Pixel International faces trace the non-Latin glyphs from [Google Sans 14.000](https://fonts.google.com/specimen/Google+Sans) on a 16-pixel grid and preserve their OpenType shaping. This includes looped Thai, Arabic, Hebrew, Greek, Cyrillic, and Indic scripts. Japanese uses [DotGothic16 1.101](https://github.com/fontworks-fonts/DotGothic16/tree/Version1.101) and Korean uses Noto Sans CJK KR.

Reopen apps after installing. To refresh the copied Spotify theme or apply the Vivaldi theme, close both apps and run `solaris-cde-apply --apps-only`.

Simplified and Traditional Chinese use pixel glyphs from [Fusion Pixel 12px](https://github.com/TakWolf/fusion-pixel-font/releases/tag/2026.11.10), with regional faces for Mainland China, Taiwan, and Hong Kong. Rebuild these faces with `python tools/build-chinese-pixel-fonts.py /path/to/fusion-pixel-font-12px-monospaced-otf-v2026.11.10.zip`.

Vivaldi applies the pixel fonts to its tabs and address bar. Theme setup also configures the browser’s generic webpage fonts on the next launch.

The desktop layout, sign-in setup, and Front Panel browser launcher enable **Solaris CDE Website Fonts** automatically for Vivaldi Stable. The extension takes effect the next time Vivaldi starts, including on sites that supply their own fonts. It applies a local stylesheet to HTTP and HTTPS pages, including mixed-language text. It keeps monospace code and leaves common icon fonts and SVGs to the site. To restore site fonts, remove the extension's path from the `--load-extension` option in `${XDG_CONFIG_HOME:-$HOME/.config}/vivaldi-stable.conf` and restart Vivaldi.

Firefox and Firefox Nightly use square beveled tabs, a crimson selected tab, pixel lettering, and a recessed address field. Both use the KDE theme’s button artwork, with Close at the top left and Minimize and Maximize or Restore at the top right. Website fonts use the same stylesheet as the bundled Vivaldi extension, including Thai and the Google Classroom icon fix. The desktop and sign-in setup style existing native profiles for both editions. If you install either edition later, open it once to create its profile and run `solaris-cde-apply --firefox-only`. Restart the browser to load the settings.

The setup adds imports to each profile's `chrome/userChrome.css` and `chrome/userContent.css`. Remove the corresponding Solaris CDE import to restore Firefox's standard interface or site fonts.

The **Solaris CDE** sound theme uses clips from the open CDE Help Demo and a recreated X bell. Plasma’s Sound Theme settings can preview and select it. Run `solaris-cde-apply --sound-only` to select it directly.

The **Solaris CDE (Cursors)** theme uses the [X11 cursor font](https://xorg.freedesktop.org/releases/individual/font/) selected by [CDE’s window manager](https://github.com/cdesktopenv/cde/blob/d35c607e3a722201c6cd3213491a9483d40ef13e/cde/programs/dtwm/WmInitWs.c#L1805) and the original Motif hourglass. Select it under System Settings → Colors & Themes → Cursors, or apply the Solaris CDE Global Theme. The original size is 16 px. Breeze supplies pointers for newer actions without a classic equivalent.

Spotify and Spicetify are available separately from the AUR. With a working Spicetify installation, setup copies the theme into its theme directory and runs its standard apply command. If Spicetify requires a Spotify build it can write to, follow its Linux setup for that build. The package does not change permissions on Spotify. The theme files are also in `/usr/share/solaris-cde/spicetify`.

## Settings and backups

The first application of each component saves existing files under `${XDG_STATE_HOME:-$HOME/.local/state}/solaris-cde`. Greeter backups are in `/var/lib/solaris-cde/original-greeter`. The package excludes browser profiles, Spotify account data, and existing user config files. Restore desktop files while logged out of Plasma. Restore the saved `kdedefaults` directory as well, or remove the generated directory if the backup has none.

## Editing the dotfiles

The package installs the contents of `payload` and builds the Front Panel sampler from `native/front-panel`. Build again with `makepkg -f` after editing either directory.

To rebuild the pixel fonts, run `python tools/build-pixel-fonts.py` with Pillow, FontTools, Fontconfig, and the X.Org 75 dpi fonts installed.

To rebuild the international faces, pass `--google-sans /path/to/GoogleSans-VariableFont_GRAD,opsz,wght.ttf` with the version 14.000 regular variable font from Google Fonts.

## Sources

The Front Panel uses [public CDE artwork and behavior](https://github.com/cdesktopenv/cde), screenshot-derived colors and spacing, and X.Org bitmap fonts. The desktop and window decoration use the installed Commonality Sol theme as their base. Its license and the CDE and font notices are included. The Patchouli image is a personal wallpaper supplied for this setup. The bundle does not grant rights to redistribute that image.

© 1989 Sun Microsystems, Inc. Sun design patents pending in the U.S. and foreign countries. OPEN LOOK is a trademark of AT&T. Used by written permission of the owners. © 1986, 1985 Bigelow & Holmes. Lucida is a registered trademark of Bigelow & Holmes. Permission to use the Lucida trademark is granted only in association with the images and fonts described in the [font notice](payload/usr/share/licenses/solaris-cde-dotfiles/LICENSE.font-bh).
