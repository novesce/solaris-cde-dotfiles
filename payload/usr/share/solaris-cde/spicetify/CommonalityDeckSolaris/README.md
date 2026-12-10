# Commonality Deck Solaris

A Solaris CDE Default variant of Commonality Deck for the Spotify desktop app. It uses a gray-blue frame, white content areas, indigo lyrics, raspberry selections, and beveled controls. The dotfiles package installs the Solaris CDE Pixel fonts for the interface, Spicy Lyrics text, and playback times.

Copy the `CommonalityDeckSolaris` directory to your Spicetify `Themes` directory and run these commands.

```bash
spicetify config current_theme CommonalityDeckSolaris color_scheme SolarisDefault
spicetify apply
```

To return to the previous Commonality Deck theme on this machine, run these commands.

```bash
spicetify config current_theme CommonalityDeck color_scheme CommonalitySol
spicetify apply
```

The eight source colors and their CDE roles are documented in the [Solaris Default.dp reference](https://gist.github.com/winocm/49ecda2b62f9330c6dd948eeec30826f) and the [Solaris CDE User's Guide](https://docs.oracle.com/cd/E19683-01/806-4743/stylemanager-42451/index.html).
