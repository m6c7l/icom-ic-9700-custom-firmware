# Icom IC-9700 custom firmware patcher

<a href="https://m6c7l.github.io/ic9700/#video"><img src="docs/images/video.jpg" width="800" alt="Watch the video: the new features on a real IC-9700"></a>

This [custom firmware patcher](https://m6c7l.github.io/ic9700/) adds eight features to the firmware of the Icom IC-9700 (E):

- **Selectable display themes:** Amber, Blue, Icom (the original look) and Dark, chosen via Display Type
- **Memory name in the scope:** the title bar shows the channel name instead of the words SPECTRUM SCOPE
- **Wider scope spans:** 1, 2 and 3 MHz after 500 kHz (see Note 1)
- **Hidden scope keys:** short press of M.SCOPE hides or shows the keys at the bottom (see Note 2)
- **Thinner lines in the waterfall:** RBW menu with Narrow, Mid and Wide like on the IC-7610 (see Note 3)
- **Expanded meter:** 47 segments instead of 31, and each transmit meter has its own scale
- **Two band memory scan:** scans all channels of both bands the other receiver is not using
- **CAT control of MAIN and SUB:** new CI-V command 29, like on the IC-7610 (see Note 4)

Note 1: In the centered scope view (CENTER), the labels at both band edges, such as -500k and +500k, are removed. The middle of the scale shows the unit instead, k or M. FIX and the other views with real frequencies keep their edge labels.

Note 2: Holding M.SCOPE for 1 second opens or closes the scope, as before. Icom's mini scope no longer appears. The keys CENT/FIX and EXPD/SET are now called CEN/FIX and EXP/SET.

Note 3: Hold EXP/SET for 1 second to open the scope settings. RBW is on page 2, above VBW. Icom's firmware always uses Mid. In CENTER with a span of 2 MHz, Wide works like Mid.

Note 4: `29 00` (MAIN) or `29 01` (SUB) in front of a normal CAT command controls this receiver, whichever is selected. All other commands work as before. See [CAT29.md](CAT29.md) for the commands and examples. `ic9700_cat29.py` tests it on the radio.

How all this was found and built, with examples to try on your own: [Inside the IC-9700 firmware](RE.md).

> [!WARNING]
> **Don't install Icom's version 1.60.**
> Icom says that the radio cannot go back to version 1.50 or older after the update to 1.60.
> This patch only works with E 1.50, so you would lose it.
> Icom has added a digital signature to 1.60. The radio may then refuse every patched firmware.
> It is not known yet whether starting the previous firmware with the POWER key still works after 1.60.
>
> The other changes Icom lists are small: firmware updates over the network, a better grid display for D-STAR pictures, a changed clock backup setting, and new rules for the network name. For most users it is not worth updating.

## Use

Open my [Icom IC-9700 custom firmware patcher](https://m6c7l.github.io/ic9700/) in a current browser, choose your firmware file and save the result.

All files stay on your computer.

* **From Icom's version**
  * Input: `9700E150.dat` - MD5: `6f04fd2248ba39254ed01b30b52ce36a`
  * Output: `9700E150_DF4MC.dat` - MD5: `89a28e9baf75b5dff2482ce6ffce6239`

* **From SQ6EMM's version** - You can create this version with the [Icom firmware patcher](https://sq6emm.github.io/icom-custom-firmware/) and install SD card apps as described there.
  * Input: `9700E150_20261119v14.dat` - MD5: `348d1d6118c94e05df0b3027f2dbd103`
  * Output: `9700E150_20261119v14_DF4MC.dat` - MD5: `22d63d673af2454fc27275e5f038b1d7`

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
* Before you install a version without this patch, set the span to ±500k or less and RBW to Mid.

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
