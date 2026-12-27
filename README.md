# Icom IC-9700 firmware patcher

| Amber | Blue | Icom | Dark |
|:---:|:---:|:---:|:---:|
| <a href="docs/images/amber-dual.png"><img src="docs/images/amber-dual.png" width="200" alt="Amber theme"></a> | <a href="docs/images/blue-dual.png"><img src="docs/images/blue-dual.png" width="200" alt="Blue theme"></a> | <a href="docs/images/icom-dual.png"><img src="docs/images/icom-dual.png" width="200" alt="Icom theme"></a> | <a href="docs/images/dark-dual.png"><img src="docs/images/dark-dual.png" width="200" alt="Dark theme"></a> |
| <a href="docs/images/amber-menu.png"><img src="docs/images/amber-menu.png" width="200" alt="Amber theme, main menu"></a> | <a href="docs/images/blue-menu.png"><img src="docs/images/blue-menu.png" width="200" alt="Blue theme, main menu"></a> | <a href="docs/images/icom-menu.png"><img src="docs/images/icom-menu.png" width="200" alt="Icom theme, main menu"></a> | <a href="docs/images/dark-menu.png"><img src="docs/images/dark-menu.png" width="200" alt="Dark theme, main menu"></a> |

The patcher adds six features to the firmware of the Icom IC-9700 (E):

- **Selectable display themes:** Amber, Blue, Icom (the original look) and Dark, chosen via Display Type
- **Memory name in the scope:** the title bar shows the channel name instead of the words SPECTRUM SCOPE
- **Wider scope spans:** 1, 2 and 3 MHz after 500 kHz
- **Hidden scope keys:** with the scope open, a short press of M.SCOPE hides or shows the keys at the bottom, and the scope uses their space
- **Expanded meter:** 47 segments instead of 31, and each transmit meter has its own scale
- **Two band memory scan:** scans all channels of both bands the other receiver is not using

In the centered scope view (CENTER), the labels at both band edges, such as -500k and +500k, are removed. The middle of the scale shows the unit instead, k or M. FIX and the other views with real frequencies keep their edge labels.

Holding M.SCOPE for 1 second opens or closes the scope, as before. Icom's mini scope no longer appears. The keys CENT/FIX and EXPD/SET are now called CEN/FIX and EXP/SET.

## Use

Open my [Icom IC-9700 firmware patcher](https://m6c7l.github.io/ic9700/) in a current browser, choose your firmware file and save the result.

All files stay on your computer.

* **From Icom's version**
  * Input: `9700E150.dat` - MD5: `6f04fd2248ba39254ed01b30b52ce36a`
  * Output: `9700E150_DF4MC.dat` - MD5: `30e1d36ffc0abe3d5d851f8b51c544d6`

* **From SQ6EMM's version** - You can create this version with the [Icom firmware patcher](https://sq6emm.github.io/icom-custom-firmware/) and install SD card apps as described there.
  * Input: `9700E150_20261119v14.dat` - MD5: `348d1d6118c94e05df0b3027f2dbd103`
  * Output: `9700E150_20261119v14_DF4MC.dat` - MD5: `3988bd0d47ec8518bf4cb78c6ee4eec8`

Other files are refused, and the result is only offered if its MD5 is the one above.

## Install

1. Save your settings: MENU > SET > SD Card > Save Setting.
2. Copy the patched file into `IC-9700/` on the SD card.
3. Use a stable power supply, and don't switch off during the update.
4. MENU > SET > SD Card > Firmware Update, then choose the file.
5. Choose a theme: MENU > SET > Display > Display Type.

## Going back

* The radio keeps the previous firmware.
* Hold POWER while you connect the DC supply, for about 5 seconds.
* Before you install a version without this patch, set the span to ±500k or less.

## At your own risk

* This is not Icom software and may void your warranty.
* If the power fails while the bootloader is being written, the radio may need repair with a flash programmer.
* Only for the European version (E).

## Credits

- [Dawid SQ6EMM](https://github.com/sq6emm/icom-custom-firmware): file format, tools, bootloader and start screen code, MIT license (`docs/LICENSE-SQ6EMM`)
- [Barlow](https://github.com/jpt/barlow) by Jeremy Tribby, SIL Open Font License (`docs/fonts/OFL.txt`)
- Manfred DF4MC: everything else, MIT license (`docs/LICENSE-DF4MC`)

## Disclaimer

* Icom is a trademark of Icom Incorporated.
* No Icom firmware is in this repository.
* This project has no connection with the company.
