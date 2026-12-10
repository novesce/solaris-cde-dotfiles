// Keep an existing taskbar when run from the setup command.
// The Global Theme picker clears the layout before running this script.
const widgetId = "local.solaris.frontpanel.clock";
const wallpaper = "file:///usr/share/wallpapers/SolarisCDE/contents/images/Patchouli.jpg";
if (panels().length === 0) {
    loadTemplate("org.kde.plasma.desktop.defaultPanel");
}
const existing = panels();
const stock = existing.find(panel => panel.location === "bottom" &&
    panel.widgets().some(widget => ["org.kde.plasma.icontasks", "org.kde.plasma.taskmanager"].includes(widget.type)));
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
    stock.opacity = "opaque";
    stock.hiding = "autohide";
}

for (const desktop of desktops()) {
    desktop.wallpaperPlugin = "org.kde.image";
    desktop.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktop.writeConfig("Image", wallpaper);
    desktop.writeConfig("FillMode", 2);
}

print("Solaris CDE Front Panel " + front.id);
