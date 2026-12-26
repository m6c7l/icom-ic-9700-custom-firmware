# Icom IC-9700 firmware patcher

| Amber | Blue | Icom | Dark |
|:---:|:---:|:---:|:---:|
| <a href="docs/images/amber-dual.png"><img src="docs/images/amber-dual.png" width="200" alt="Amber theme"></a> | <a href="docs/images/blue-dual.png"><img src="docs/images/blue-dual.png" width="200" alt="Blue theme"></a> | <a href="docs/images/icom-dual.png"><img src="docs/images/icom-dual.png" width="200" alt="Icom theme"></a> | <a href="docs/images/dark-dual.png"><img src="docs/images/dark-dual.png" width="200" alt="Dark theme"></a> |

The patcher adds four features to the firmware of the Icom IC-9700 (E):

- **Selectable display themes:** Amber, Blue, Icom (the original look) and Dark, chosen with Display Type A to D
- **Memory name in the scope:** the title bar shows the channel name instead of the words SPECTRUM SCOPE
- **Wider scope spans:** 1, 2 and 3 MHz after 500 kHz
- **Two band memory scan:** scans all channels of a band, then moves to the band the other receiver is not using

## Use

Open my [Icom IC-9700 firmware patcher](https://m6c7l.github.io/ic9700/) in a current browser, choose your firmware file and save the result.

All files stay on your computer.

* **From Icom's version**
  * Input: `9700E150.dat` - MD5: `6f04fd2248ba39254ed01b30b52ce36a`
  * Output: `9700E150_DF4MC.dat` - MD5: `adca9b18565bfa93d50d79981e6a46c6`

* **From SQ6EMM's version** - You can create this version with the [Icom firmware patcher](https://sq6emm.github.io/icom-custom-firmware/) and install SD card apps as described there.
  * Input: `9700E150_20261119v14.dat` - MD5: `348d1d6118c94e05df0b3027f2dbd103`
  * Output: `9700E150_20261119v14_DF4MC.dat` - MD5: `e8ead7b7cf987097afc34cd2ffbb7703`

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
- Everything else: Manfred DF4MC, MIT license (`docs/LICENSE-DF4MC`)

## Disclaimer

* Icom is a trademark of Icom Incorporated.
* No Icom firmware is in this repository.
* This project has no connection with the company.
