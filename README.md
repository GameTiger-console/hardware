# GameTiger hardware

The circuit board of [GameTiger](https://github.com/codetiger/GameTiger), a handheld console. The firmware and games are in the GameTiger repository.

This is version 4, with an RP2350, made with KiCad 10. It is in development: the board has not been built or tested yet. Version 3, with an RP2040, was built in 2023 and is the tag [`v3`](https://github.com/GameTiger-console/hardware/tree/v3), with the files that went to JLCPCB.

| Folder | Contents |
|---|---|
| `pcb` | The KiCad project, with its own symbols (`GameTiger.kicad_sym`), footprints (`GameTiger.pretty`) and 3D models (`3dmodels`) |
| `scripts` | `fab.sh`, which checks the board and makes the files for its manufacture, and the scripts it uses |
| `scripts/models` | CadQuery scripts that made two of the 3D models in `pcb/3dmodels` |

## Files for manufacture

Every push and pull request runs [`.github/workflows/board.yml`](.github/workflows/board.yml) in the Docker image of KiCad 10.0.9. It fails if a check fails:

- ERC of the schematic, and DRC of the board with parity to the schematic, with warnings counted as errors
- Zone fills saved in the board must be up to date
- Every part needs a 3D model, except SW2 and SW3, as KiCad's library has none for the XKB TS-1187A switch

When all checks pass, the run keeps these artifacts:

| Artifact | Files |
|---|---|
| `GameTiger-jlcpcb` | `GameTiger-gerbers.zip` (Gerber and drill files), `jlc/bom.csv` and `jlc/positions.csv` for assembly by JLCPCB |
| `GameTiger-3d` | `GameTiger.step` and `GameTiger.glb`, whose origin is the center of mass of the board |
| `GameTiger-docs` | The schematic and the board as PDF |
| `GameTiger-checks` | The reports of ERC and DRC, also when a check failed |

A tag such as `v4` makes a release with these files.

The same runs on a computer with KiCad 10 installed, and writes the files to `fab`:

```sh
scripts/fab.sh
```

`jlc_positions.py` corrects the rotation and center of parts whose footprint at JLCPCB differs from the one in KiCad, by LCSC part number. Check the table there when a part changes. The BOM lists only parts with an `LCSC` field, so parts without one are left to be soldered by hand.

## License

MIT, see [LICENSE](LICENSE). Parts from elsewhere are listed in [THIRD_PARTY.md](THIRD_PARTY.md).
