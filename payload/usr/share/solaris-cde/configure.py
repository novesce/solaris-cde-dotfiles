"""Apply the desktop presets and the app themes using their native config formats."""

import argparse
from configparser import ConfigParser, Error as ConfigError
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from tempfile import NamedTemporaryFile
from time import sleep, time

ASSETS = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state")) / "solaris-cde"
KWIN = ("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager")
GTK_CONFIG = ("org.kde.GtkConfig", "/GtkConfig")
GTK_DIRS = ("gtk-3.0", "gtk-4.0")
SOUND_THEME = "solaris-cde"


def command(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout


def read_workspaces():
    for attempt in range(20):
        try:
            data = json.loads(command("busctl", "--user", "--json=short", "get-property", *KWIN, "desktops"))
            return sorted(data["data"])
        except subprocess.CalledProcessError:
            if attempt == 19:
                raise
            sleep(0.25)


def workspaces():
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "workspaces.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        desktops = read_workspaces()
        names = ("One", "Two", "Three", "Four")
        for position, name in enumerate(names):
            if position >= len(desktops):
                command("busctl", "--user", "call", *KWIN, "createDesktop", "us", str(position), name)
                continue
            _, desktop_id, current_name = desktops[position]
            if current_name == name:
                continue
            index = position + 1
            configured_name = command("kreadconfig6", "--file", "kwinrc", "--group", "Desktops", "--key", f"Name_{index}").strip()
            if not configured_name or current_name in (f"Desktop {index}", f"Workspace {index}", ""):
                command("busctl", "--user", "call", *KWIN, "setDesktopName", "ss", desktop_id, name)
        rows = command("busctl", "--user", "get-property", *KWIN, "rows").strip()
        if len(desktops) <= len(names) and rows != "u 2":
            command("busctl", "--user", "set-property", *KWIN, "rows", "u", "2")


def backup_file(path, backup):
    if path.is_file() and not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def write_text(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".solaris-cde-", delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(contents)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode)
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def running(process_name):
    return subprocess.run(
        ["pgrep", "-u", str(os.getuid()), "-x", process_name],
        stdout=subprocess.DEVNULL,
        check=False,
    ).returncode == 0


def gtk_decorations(use_breeze_colors=False):
    begin = "/* Solaris CDE window decorations */"
    end = "/* End Solaris CDE window decorations */"
    css = (ASSETS / "gtk" / "window-decorations.css").read_text(encoding="utf-8").rstrip()
    block = f"{begin}\n{css}\n{end}\n"
    for directory in GTK_DIRS:
        path = CONFIG / directory / "gtk.css"
        original = path.read_text(encoding="utf-8") if path.is_file() else ""
        before, marker, rest = original.partition(begin)
        if marker and end in rest:
            updated = before + block.rstrip("\n") + rest.partition(end)[2]
        else:
            separator = "\n" if original.endswith("\n") else "\n\n"
            updated = original + separator + block if original else block
        if use_breeze_colors and not updated.startswith("@import 'colors.css';\n"):
            # GTK only reads imports that appear before style rules.
            updated = re.sub(r"(?m)^[ \t]*@import ['\"]colors\.css['\"];[^\S\n]*\n?", "", updated)
            updated = "@import 'colors.css';\n" + updated
        if updated != original:
            backup_file(path, STATE / "original-desktop-apps" / directory / path.name)
            write_text(path.resolve(), updated)


def gtk_appearance():
    # Breeze GTK uses the colors supplied by Plasma's selected color scheme.
    if subprocess.run(["busctl", "--user", "status", GTK_CONFIG[0]], capture_output=True).returncode:
        subprocess.run(["qdbus6", "org.kde.kded6", "/kded", "org.kde.kded6.loadModule", "gtkconfig"], capture_output=True)
    theme = subprocess.run(["qdbus6", *GTK_CONFIG, "org.kde.GtkConfig.gtkTheme"], capture_output=True, text=True)
    files = [Path(directory) / "settings.ini" for directory in GTK_DIRS]
    if theme.returncode == 0 and any(
        command("kreadconfig6", "--file", str(CONFIG / file), "--group", "Settings", "--key", "gtk-theme-name").strip() != "Breeze"
        for file in files
    ):
        for file in files:
            backup_file(CONFIG / file, STATE / "original-desktop-apps" / file)
        command("qdbus6", *GTK_CONFIG, "org.kde.GtkConfig.setGtkTheme", "Breeze")
    gtk_decorations(use_breeze_colors=theme.returncode == 0)


def gtk_close_button():
    gtk_css = CONFIG / "gtk-3.0/gtk.css"
    if not gtk_css.is_file() or "/* Solaris CDE window decorations */" not in gtk_css.read_text(encoding="utf-8"):
        return
    read_kwin = ("kreadconfig6", "--file", "kwinrc", "--group", "org.kde.kdecoration2", "--key")
    if command(*read_kwin, "theme").strip() != "__aurorae__svg__solaris-cde-default":
        return
    if command(*read_kwin, "ButtonsOnRight").strip() != "IA" or command(*read_kwin, "ButtonsOnLeft").strip() != "M":
        return

    # Plasma mirrors KWin's menu-only layout to GTK, which has no equivalent menu.
    layouts = ("icon:minimize,maximize", ":minimize,maximize")
    settings = ("gsettings", "get", "org.gnome.desktop.wm.preferences", "button-layout")
    if shutil.which("gsettings"):
        result = subprocess.run(settings, check=False, capture_output=True, text=True)
        current = result.stdout.strip().strip("'")
        if result.returncode == 0 and current in layouts:
            if command("gsettings", "writable", *settings[2:]).strip() == "true":
                command("gsettings", "set", *settings[2:], current + ",close")

    for directory in GTK_DIRS:
        path = CONFIG / directory / "settings.ini"
        args = ("--file", str(path), "--group", "Settings", "--key", "gtk-decoration-layout")
        current = command("kreadconfig6", *args).strip()
        if current in layouts:
            backup_file(path, STATE / "original-desktop-apps" / directory / path.name)
            command("kwriteconfig6", *args, current + ",close")


def konsole_defaults():
    file = "konsolerc"
    read = ("kreadconfig6", "--file", file, "--group")
    settings = (
        ("Desktop Entry", "DefaultProfile", "Solaris9Modern.profile"),
        ("KonsoleWindow", "RememberWindowSize", "false"),
        ("MainWindow", "MenuBar", "Enabled"),
    )
    for group, key, value in settings:
        current = command(*read, group, "--key", key).strip()
        if key == "DefaultProfile" and current == "Solaris9Dtterm.profile":
            continue
        if current != value:
            backup_file(CONFIG / file, STATE / "original-desktop-apps" / file)
            command("kwriteconfig6", "--file", file, "--group", group, "--key", key, value)


def session_defaults():
    konsole_defaults()
    workspaces()
    cursor_defaults()
    animation_defaults()


def startup_defaults():
    # XDG autostart and each new panel can request the same work at sign-in.
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or STATE)
    runtime.mkdir(parents=True, exist_ok=True)
    with (runtime / "solaris-cde-startup.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        last = os.fstat(lock.fileno())
        if last.st_size and 0 <= time() - last.st_mtime < 10:
            return
        session_defaults()
        sound_theme(defaults_only=True)
        gtk_appearance()
        vivaldi_defaults()
        firefox_defaults()
        lock.truncate(0)
        lock.write("done\n")


def animation_defaults():
    args = ("--file", "kdeglobals", "--group", "KDE", "--key", "AnimationDurationFactor")
    if command("kreadconfig6", *args).strip():
        return
    backup_file(CONFIG / "kdeglobals", STATE / "original-desktop-apps" / "kdeglobals")
    command("kwriteconfig6", "--notify", *args, "0")
    command("qdbus6", "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure")


def overview_hot_corner(lightweight):
    standard = "overview"
    solaris = "solaris-cde-switcher"
    source, target = (standard, solaris) if lightweight else (solaris, standard)
    effects = ("qdbus6", "org.kde.KWin", "/Effects")
    if command(*effects, "isEffectLoaded", target).strip() != "true":
        if command(*effects, "loadEffect", target).strip() != "true":
            raise RuntimeError(f"KWin could not load {target}.")

    def border_arguments(effect):
        return ("--file", "kwinrc", "--group", f"Effect-{effect}", "--key", "BorderActivate")

    corners = []
    for effect in (source, target):
        # KWin reserves ElectricTopLeft (7) for its Overview when no entry exists.
        default = "7" if effect == standard else ""
        edges = command("kreadconfig6", *border_arguments(effect), "--default", default)
        corners.extend(edge for edge in edges.strip().split(",") if edge in tuple("01234567"))

    backup_file(CONFIG / "kwinrc", STATE / "original-overview" / "kwinrc")
    command("kwriteconfig6", *border_arguments(target), ",".join(dict.fromkeys(corners)))
    command("kwriteconfig6", *border_arguments(source), "")
    command("kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", f"{solaris}Enabled",
            "true" if lightweight else "false")
    if not lightweight:
        command("kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", "overviewEnabled", "true")

    command("qdbus6", "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure")
    command(*effects, "reconfigureEffect", standard)
    if lightweight:
        command(*effects, "reconfigureEffect", solaris)


def cursor_defaults():
    args = ("--file", "kcminputrc", "--group", "Mouse", "--key")
    if command("kreadconfig6", *args, "cursorTheme").strip() != "SolarisCDECursors":
        return
    if command("kreadconfig6", *args, "cursorSize").strip():
        return
    backup_file(CONFIG / "kcminputrc", STATE / "original-desktop-apps" / "kcminputrc")
    command("kwriteconfig6", "--notify", *args, "cursorSize", "16")
    # KWin and Plasma's Qt integration reload their Wayland cursors on CursorChanged.
    command("busctl", "--user", "emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange", "ii", "5", "0")
    setup_xwayland = Path("/usr/lib/plasma-setup-xwayland")
    if os.environ.get("DISPLAY") and setup_xwayland.is_file():
        subprocess.run([setup_xwayland], check=False)


def sound_theme(defaults_only=False):
    args = ("--file", "kdeglobals", "--group", "Sounds", "--key", "Theme")
    current = command("kreadconfig6", *args).strip()
    if current == SOUND_THEME or (defaults_only and current):
        return
    backup_file(CONFIG / "kdeglobals", STATE / "original-desktop-apps" / "kdeglobals")
    command("kwriteconfig6", "--notify", *args, SOUND_THEME)


def desktop_apps():
    session_defaults()
    sound_theme()
    file = "dolphinrc"
    backup_file(CONFIG / file, STATE / "original-desktop-apps" / file)
    command("kwriteconfig6", "--file", file, "--group", "UiSettings", "--key", "ColorScheme", "SolarisCDEFileManager")
    gtk_appearance()
    vivaldi_defaults()
    firefox_defaults()


def firefox_styles(defaults_only):
    profiles = set()
    for root in (CONFIG / "mozilla" / "firefox", HOME / ".mozilla" / "firefox"):
        settings = ConfigParser(interpolation=None)
        settings.read(root / "profiles.ini", encoding="utf-8")
        for name in settings.sections():
            if name.startswith("Profile") and settings[name].get("Path"):
                path = root / settings[name]["Path"]
                if path.is_dir():
                    profiles.add(path.resolve())

    if not profiles:
        return
    css = (ASSETS / "vivaldi" / "web-fonts" / "web-fonts.css").read_text(encoding="utf-8")
    web_only = '@-moz-document url-prefix("http://"), url-prefix("https://") {\n' + css + "}\n"
    interface = (ASSETS / "firefox" / "userChrome.css").read_text(encoding="utf-8")
    button_assets = ASSETS.parent / "aurorae" / "themes" / "solaris-cde-default"
    buttons = {name + ".svg": (button_assets / (name + ".svg")).read_text(encoding="utf-8")
               for name in ("close", "minimize", "maximize", "restore")}
    styles = (("userContent.css", "solaris-cde-web-fonts.css", web_only),
              ("userChrome.css", "solaris-cde-interface.css", interface))
    titlebar_key = "browser.tabs.inTitlebar"
    old_titlebar_pref = f'user_pref("{titlebar_key}", 0);'
    preferences = {"toolkit.legacyUserProfileCustomizations.stylesheets": "true", titlebar_key: "1"}
    for profile in sorted(profiles):
        chrome = profile / "chrome"
        prefs = profile / "user.js"
        backup = STATE / "original-browser-fonts" / "firefox" / profile.name
        initialize = any(not (chrome / name).is_file() for _, name, _ in styles)
        for filename, name, css in styles:
            firefox_stylesheet(chrome / filename, chrome / name, css, backup, defaults_only)
        for filename, svg in buttons.items():
            asset = chrome / "solaris-cde-buttons" / filename
            if not asset.is_file() or asset.read_text(encoding="utf-8") != svg:
                write_text(asset.resolve(), svg)
        original_prefs = prefs.read_text(encoding="utf-8") if prefs.is_file() else ""
        updated = original_prefs
        for key, value in preferences.items():
            pref = f'user_pref("{key}", {value});'
            declarations = list(re.finditer(rf'''(?m)^[ \t]*user_pref\(\s*["']{re.escape(key)}["'].*''', updated))
            current = declarations[-1] if declarations else None
            previous = current[0].strip() if current else ""
            migrate = key == titlebar_key and previous == old_titlebar_pref
            if previous == pref or (defaults_only and not initialize and not migrate):
                continue
            if migrate:
                updated = updated[:current.start()] + pref + updated[current.end():]
            else:
                separator = "" if not updated or updated.endswith("\n") else "\n"
                updated += separator + pref + "\n"
        if updated != original_prefs:
            backup_file(prefs, backup / prefs.name)
            write_text(prefs.resolve(), updated)


def firefox_stylesheet(path, stylesheet, css, backup, defaults_only):
    original = path.read_text(encoding="utf-8") if path.is_file() else ""
    include = f'@import url("{stylesheet.name}");'
    if include not in original.splitlines():
        # Removing the import after setup opts out of that stylesheet.
        if defaults_only and stylesheet.is_file():
            return
        charset = re.match(r'@charset "[^"]+";\n?', original)
        insertion = charset.end() if charset else 0
        prefix = original[:insertion].rstrip("\n") + "\n" if charset else ""
        backup_file(path, backup / path.name)
        write_text(path.resolve(), prefix + include + "\n" + original[insertion:])
    if not stylesheet.is_file() or stylesheet.read_text(encoding="utf-8") != css:
        write_text(stylesheet.resolve(), css)


def firefox(defaults_only=False):
    if not any(shutil.which(binary) for binary in ("firefox", "firefox-nightly")):
        if not defaults_only:
            print("Open Firefox or Firefox Nightly once to create a profile before applying the theme.")
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "browser-fonts.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        firefox_styles(defaults_only)


def firefox_defaults():
    try:
        firefox(defaults_only=True)
    except (OSError, ValueError, ConfigError) as exc:
        print(f"Firefox defaults: {exc}", file=os.sys.stderr)


def vivaldi(defaults_only=False):
    if not any(shutil.which(name) for name in ("vivaldi", "vivaldi-stable")):
        if not defaults_only:
            print("Vivaldi theme installed. Vivaldi is optional.")
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "vivaldi.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        vivaldi_website_fonts(defaults_only)
        if running("vivaldi(-bin|-stable)?"):
            if defaults_only:
                return
            raise RuntimeError("Quit Vivaldi before applying its theme.")
        vivaldi_profile(defaults_only)


def vivaldi_website_fonts(defaults_only):
    applied = STATE / "vivaldi-website-fonts"
    if defaults_only and applied.is_file():
        return

    flags = CONFIG / "vivaldi-stable.conf"
    original = flags.read_text(encoding="utf-8") if flags.is_file() else ""
    extension = ASSETS / "vivaldi" / "web-fonts"
    local_copy = DATA / "vivaldi" / "solaris-cde-web-fonts"
    existing = {str(extension)}
    if (local_copy / "manifest.json").is_file():
        existing.add(str(local_copy))

    lines = original.splitlines(keepends=True)
    # Vivaldi reads whitespace-separated flags and Chromium uses the last value.
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index]
        if line.lstrip().startswith("#"):
            continue
        matches = list(re.finditer(r"(?<!\S)--load-extension=([^\s]*)", line))
        if matches:
            paths = matches[-1]
            if existing.isdisjoint(paths[1].split(",")):
                value = ",".join(filter(None, (paths[1], str(extension))))
                lines[index] = line[:paths.start(1)] + value + line[paths.end(1):]
            break
    else:
        if original and not original.endswith("\n"):
            lines.append("\n")
        lines.append(f"--load-extension={extension}\n")

    updated = "".join(lines)
    if updated != original:
        backup_file(flags, STATE / "original-vivaldi" / flags.name)
        write_text(flags.resolve(), updated)
    write_text(applied, "Solaris CDE Website Fonts\n")


def vivaldi_profile(defaults_only):
    root = CONFIG / "vivaldi"
    local_state_path = root / "Local State"
    local_state = read_json(local_state_path)
    name = local_state.get("profile", {}).get("last_used") or "Default"
    if Path(name).name != name or name in (".", ".."):
        raise RuntimeError(f"Vivaldi reported an invalid profile name: {name!r}")
    applied = STATE / "vivaldi-defaults" / name
    profile_path = root / name / "Preferences"
    preferences = read_json(profile_path)
    vivaldi_assets = ASSETS / "vivaldi"
    theme = read_json(vivaldi_assets / "theme.json")

    settings = preferences.setdefault("vivaldi", {})
    themes = settings.setdefault("themes", {})
    if defaults_only and applied.is_file():
        if themes.get("current") == theme["id"] and vivaldi_web_fonts(preferences, defaults_only=True):
            backup_file(profile_path, STATE / "original-vivaldi" / name / "Preferences")
            write_json(profile_path, preferences)
        return

    themes["user"] = [entry for entry in themes.get("user", []) if entry.get("id") != theme["id"]]
    themes["user"].append(theme)
    themes["current"] = theme["id"]
    settings.setdefault("theme", {}).setdefault("schedule", {})["enabled"] = 0
    settings.setdefault("appearance", {})["css_ui_mods_directory"] = str(vivaldi_assets / "css")
    settings.setdefault("windows", {})["use_native_decoration"] = True
    vivaldi_web_fonts(preferences, defaults_only)

    browser = local_state.setdefault("browser", {})
    flags = browser.setdefault("enabled_labs_experiments", [])
    flags[:] = [flag for flag in flags if flag.split("@", 1)[0] != "vivaldi-css-mods"]
    flags.append("vivaldi-css-mods@1")

    backups = STATE / "original-vivaldi"
    backup_file(local_state_path, backups / "Local State")
    backup_file(profile_path, backups / name / "Preferences")
    write_json(local_state_path, local_state)
    write_json(profile_path, preferences)
    write_text(applied, "Solaris CDE\n")
    print("Vivaldi theme applied.")


def vivaldi_web_fonts(preferences, defaults_only):
    international = "Solaris CDE Pixel International"
    fonts = dict.fromkeys((
        "Arab", "Armn", "Beng", "Cyrl", "Deva", "Ethi", "Geor", "Grek", "Gujr",
        "Guru", "Hebr", "Khmr", "Knda", "Laoo", "Mlym", "Orya", "Sinh", "Taml", "Telu", "Thai",
    ), international)
    fonts.update(Hans="Solaris CDE Chinese Simplified", Hant="Solaris CDE Chinese Traditional",
                 Jpan="DotGothic16", Hang="Noto Sans CJK KR")
    families = preferences.setdefault("webkit", {}).setdefault("webprefs", {}).setdefault("fonts", {})
    changed = False
    for group in ("standard", "sansserif", "serif", "fixed"):
        family = families.setdefault(group, {})
        default_face = "Solaris CDE Pixel Mono" if group == "fixed" else "Solaris CDE Pixel"
        for script, face in dict(fonts, Zyyy=default_face).items():
            if family.get(script) != face and (not defaults_only or script not in family):
                family[script] = face
                changed = True
    return changed


def vivaldi_defaults():
    try:
        vivaldi(defaults_only=True)
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Vivaldi defaults: {getattr(exc, 'stderr', None) or exc}", file=os.sys.stderr)


def spicetify():
    cli = shutil.which("spicetify")
    if cli is None:
        print("Spotify theme installed. Spotify and Spicetify are optional.")
        return

    config = Path(command(cli, "-c").strip())
    if not config.is_absolute():
        raise RuntimeError("Spicetify did not return an absolute config path.")
    if not config.is_file():
        raise RuntimeError("Initialize Spicetify for your Spotify installation first.")
    if running("spotify"):
        raise RuntimeError("Quit Spotify before applying its theme.")

    theme_name = "CommonalityDeckSolaris"
    backup_file(config, STATE / "original-spicetify" / config.name)
    shutil.copytree(ASSETS / "spicetify" / theme_name, config.parent / "Themes" / theme_name, dirs_exist_ok=True)
    subprocess.run(
        [cli, "config", "current_theme", theme_name, "color_scheme", "SolarisDefault",
         "inject_css", "1", "replace_colors", "1"],
        check=True,
    )
    subprocess.run([cli, "backup", "apply"], check=True)
    print("Spicetify theme applied.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("component", choices=("workspace", "desktop-apps", "session-defaults", "panel-defaults", "app-appearance", "gtk-buttons",
                                              "sound", "vivaldi", "vivaldi-defaults", "firefox", "apps",
                                              "lightweight-overview", "standard-overview"))
    args = parser.parse_args()
    if args.component != "apps":
        try:
            if args.component == "workspace":
                workspaces()
            elif args.component == "session-defaults":
                session_defaults()
            elif args.component in ("lightweight-overview", "standard-overview"):
                overview_hot_corner(lightweight=args.component == "lightweight-overview")
            elif args.component == "panel-defaults":
                startup_defaults()
            elif args.component == "app-appearance":
                theme = command("kreadconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "LookAndFeelPackage")
                if theme.strip() == "org.novesce.solariscde.desktop":
                    startup_defaults()
            elif args.component == "vivaldi":
                vivaldi()
            elif args.component == "firefox":
                firefox()
            elif args.component == "vivaldi-defaults":
                vivaldi_defaults()
            elif args.component == "gtk-buttons":
                gtk_close_button()
            elif args.component == "sound":
                sound_theme()
            else:
                desktop_apps()
        except (RuntimeError, OSError, ValueError, ConfigError, subprocess.CalledProcessError) as exc:
            raise SystemExit(getattr(exc, "stderr", None) or str(exc)) from exc
        return 0

    failures = 0
    for apply in (vivaldi, firefox, spicetify):
        try:
            apply()
        except (RuntimeError, OSError, ValueError, ConfigError, subprocess.CalledProcessError) as exc:
            print(f"{apply.__name__}: {getattr(exc, 'stderr', None) or exc}", file=os.sys.stderr)
            failures += 1
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
