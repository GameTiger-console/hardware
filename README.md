# GameTiger hardware

The circuit board of [GameTiger](https://github.com/codetiger/GameTiger), a handheld console with an RP2040, a 320x240 ST7789 display and a microSD card. The firmware and games are in the GameTiger repository.

This is version 3, made with KiCad and built in 2023.

| Folder | Contents |
|---|---|
| `pcb` | The KiCad project, its exports (STEP, Blender, SVG of the copper and silkscreen) and `parts`, the symbols, footprints and 3D models of vendors |
| `docs` | The schematic as PDF and PNG, and photos of the board |
| `orders/v3` | The files that went to JLCPCB: Gerber files, BOM and positions |

![Front of the board](docs/pcb-front.png)

## License

MIT, see [LICENSE](LICENSE). Parts from elsewhere are listed in [THIRD_PARTY.md](THIRD_PARTY.md).
