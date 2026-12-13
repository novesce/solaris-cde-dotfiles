// Keep an existing taskbar when run from the setup command.
// The Global Theme picker clears the layout before running this script.
const widgetId = "local.solaris.frontpanel.clock";
const wallpaper = "file:///usr/share/wallpapers/SolarisCDE/contents/images/Patchouli.jpg";
const launcherIcon = "/usr/share/plasma/plasmoids/" + widgetId + "/contents/images/applications.png";
const taskManagers = ["org.kde.plasma.taskmanager", "org.kde.plasma.icontasks"];
const existing = panels();
let stock = existing.find(panel => panel.location === "top" &&
    panel.widgets().some(widget => taskManagers.includes(widget.type))) ||
    existing.find(panel => panel.location === "bottom" &&
        panel.widgets().some(widget => taskManagers.includes(widget.type)));

if (existing.length === 0) {
    stock = new Panel;
    const launcher = stock.addWidget("org.kde.plasma.kicker");
    launcher.globalShortcut = "Alt+F1";

    const quickLaunch = stock.addWidget("org.kde.plasma.quicklaunch");
    quickLaunch.currentConfigGroup = ["General"];
    quickLaunch.writeConfig("launcherUrls", [
        "file:///usr/share/applications/solaris-cde-browser.desktop",
        "file:///usr/share/applications/org.kde.dolphin.desktop",
        "file:///usr/share/applications/org.kde.konsole.desktop"
    ]);
    quickLaunch.writeConfig("maxSectionCount", 1);

    const tasks = stock.addWidget("org.kde.plasma.taskmanager");
    tasks.currentConfigGroup = ["General"];
    tasks.writeConfig("launchers", "");
    tasks.writeConfig("onlyGroupWhenFull", false);
    stock.addWidget("org.kde.plasma.systemtray");
}

let front = existing.find(panel => panel.widgets(widgetId).length > 0);
if (!front) {
    front = new Panel;
    if (stock && stock.screen >= 0) {
        front.screen = stock.screen;
    }
    front.location = "bottom";
    const widget = front.addWidget(widgetId);
    if (!widget || widget.type !== widgetId) {
        front.remove();
        throw new Error("The packaged Front Panel widget could not be loaded.");
    }
}

front.location = "bottom";
front.alignment = "center";
front.height = 96;
front.lengthMode = "fit";
front.floating = false;
front.floatingApplets = false;
front.opacity = "opaque";
front.hiding = "none";

if (stock && stock.id !== front.id) {
    stock.location = "top";
    stock.height = 35;
    stock.floating = false;
    stock.floatingApplets = false;
    stock.lengthMode = "fill";
    stock.opacity = "translucent";
    stock.hiding = "autohide";

    for (const tasks of stock.widgets().filter(widget => taskManagers.includes(widget.type))) {
        tasks.currentConfigGroup = ["General"];
        tasks.writeConfig("forceStripes", false);
        tasks.writeConfig("maxStripes", 1);
    }

    for (const launcher of stock.widgets("org.kde.plasma.kicker")) {
        launcher.currentConfigGroup = ["General"];
        launcher.writeConfig("useCustomButtonImage", true);
        launcher.writeConfig("customButtonImage", launcherIcon);
    }
    for (const launcher of stock.widgets("org.kde.plasma.kickoff")) {
        launcher.currentConfigGroup = ["General"];
        launcher.writeConfig("icon", launcherIcon);
    }
}

for (const desktop of desktops()) {
    desktop.wallpaperPlugin = "org.kde.image";
    desktop.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktop.writeConfig("Image", wallpaper);
    desktop.writeConfig("FillMode", 2);
}

print("Solaris CDE Front Panel " + front.id);
