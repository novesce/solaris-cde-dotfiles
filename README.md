# Solaris CDE dotfiles for Plasma

This package is for an Arch-based system with Plasma 6.8 or newer. It includes the custom Front Panel and clock, Commonality-based appearance, four workspaces, the Patchouli wallpaper, and themes for Vivaldi and Spicetify. It installs shared assets under `/usr/share`. Each user applies the desktop settings from their own Plasma session.

## Install

Clone this repository and build as a regular user with Arch's `base-devel` tools installed.

```bash
git clone https://github.com/novesce/solaris-cde-dotfiles.git
cd solaris-cde-dotfiles
makepkg -si
solaris-cde-apply --with-login
```

The last command applies the desktop, lock screen, and installed app themes, then asks for sudo to configure the active display manager. Use `solaris-cde-apply` for the user settings alone or `solaris-cde-apply --desktop-only` to skip the app themes. Log out and back in to refresh open applications and see the greeter changes.

On the usual single-panel Plasma layout, the existing taskbar moves to the top and auto-hides. The dock sits at the bottom. Existing custom workspace names are retained. Stock workspaces are named One through Four. The dock gets a crimson frame when it has focus or when the current workspace has no visible application windows. Plasma's default Meta+Alt+P shortcut cycles focus through the panels.

## Login screen

`sudo solaris-cde-login` can be run independently. It applies the wallpaper and palette to Plasma Login Manager. On SDDM it selects the stock Breeze greeter and applies the wallpaper. It keeps the existing display manager, session settings, and authentication behavior. The lock screen uses the same wallpaper and inherits the session palette.

## App themes

Vivaldi, Spotify, and Spicetify are optional. Their themes are included even if the apps are absent. For automatic activation, quit Vivaldi and Spotify before running `solaris-cde-apply --apps-only`. The Vivaldi settings apply to its last-used profile under the standard Linux config path. The importable `Solaris-CDE-Vivaldi.zip` and CSS are in `/usr/share/solaris-cde/vivaldi`.

Spotify and Spicetify are available separately from the AUR. With a working Spicetify installation, setup copies the theme into its theme directory and runs its standard apply command. If Spicetify requires a Spotify build it can write to, follow its Linux setup for that build. The package does not change permissions on Spotify. The theme files are also in `/usr/share/solaris-cde/spicetify`.

## Settings and backups

The first application of each component saves existing files under `${XDG_STATE_HOME:-$HOME/.local/state}/solaris-cde`. Greeter backups are in `/var/lib/solaris-cde/original-greeter`. The package excludes browser profiles, Spotify account data, and existing user config files. When restoring the desktop files, copy them back while logged out of Plasma so the running shell cannot overwrite them.

## Editing the dotfiles

The package installs the contents of `payload/usr`. Edit the theme and configuration files there, then build again with `makepkg -f`.

## Sources

The Front Panel uses [public CDE artwork and behavior](https://github.com/cdesktopenv/cde), screenshot-derived colors and spacing, and X.Org bitmap fonts. The desktop and window decoration use the installed Commonality Sol theme as their base. Its license and the CDE and font notices are included. The Patchouli image is a personal wallpaper supplied for this setup. The bundle does not grant rights to redistribute that image.
