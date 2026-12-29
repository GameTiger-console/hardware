# Third-party components

The MIT license in [LICENSE](LICENSE) covers GameTiger's own design. These components keep their own terms.

| Component | Location | License |
|---|---|---|
| Copper areas around the core regulator of the RP2350, from the *Minimal* KiCad design by Raspberry Pi Ltd | `pcb/GameTiger.kicad_pcb` | MIT, Copyright 2026 Raspberry Pi Ltd, https://datasheets.raspberrypi.com/rp2350/ |
| Symbols, footprints and 3D models of the KiCad libraries, which the board uses | Not here, except as copies inside the board and schematic | CC-BY-SA 4.0 with an exception for designs that use them, https://www.kicad.org/libraries/license/ |

The following were also taken from elsewhere, and their license has not been recorded here yet:

- The symbol and footprint of the Molex 503398-1892 card holder, in `pcb/GameTiger.kicad_sym` and `pcb/GameTiger.pretty`
- 3D model of the JUSHUO AFC07-S15ECC-00 LCD connector (LCSC C262240), downloaded from EasyEDA, in `pcb/3dmodels/FPC_JUSHUO_AFC07-S15ECC-00.step`
- 3D model of the JST S2B-PH-SM4-TB battery connector, in `pcb/3dmodels/S2B-PH-SM4-TB.step`

Where the other models in `pcb/3dmodels` come from is not recorded either, except `MicroSD_SHOUHAN_SH-TF-01A.step` and `SW_Alps_SKRW.step`, which `scripts/models` made.
