# IC-9700: CI-V command 29

Control MAIN and SUB directly, whichever receiver is selected on the radio. Same format as command 29 of the IC-7610.
Needs the [patched firmware](https://m6c7l.github.io/ic9700/) from DF4MC.

## Format

```
FE FE A2 E0  29 rr  <normal command>  FD
rr = 00 MAIN, 01 SUB        A2 = radio, E0 = your program
```

| Answer | Bytes |
|---|---|
| Setting was accepted | `FE FE E0 A2 FB FD` (without 29) |
| Not accepted | `FE FE E0 A2 FA FD` (without 29) |
| Value that was read | `FE FE E0 A2 29 rr <normal answer> FD` |

- The selected receiver does not change. `07 D2` gives the same answer before and after.
- `29 01` answers `FA` while SUB is switched off (dualwatch off). `29 00` always works.
- Send the next command only after the answer to the last one.
- All commands without 29 work as before.

## Commands behind 29

`S` = set (add data), `R` = read (no data). The data is the same as in Icom's CI-V guide for the IC-9700.

| Command | | Meaning |
|---|---|---|
| `03` / `05` | R / S | frequency, 5 bytes, lowest digits first |
| `04` / `06` | R / S | mode and filter |
| `25 vv` | S R | frequency of a VFO, vv as in Icom's guide |
| `26 vv` | S R | mode, data mode, filter of a VFO |
| `07`, `07 00`, `07 01`, `07 A0` | S | VFO mode, VFO A, VFO B, A=B |
| `08`, `08 cc cc` | S | memory mode, memory channel (not tested on a radio yet) |
| `0C` / `0D` | R / S | duplex offset |
| `0F` / `0F 10`, `11`, `12` | R / S | duplex: simplex, minus, plus |
| `10` | S R | tuning step |
| `11` | S R | attenuator: `00` off, `10` on |
| `14 01`, `02`, `03` | S R | AF level, RF gain, squelch (`00 00` to `02 55`) |
| `14 06`, `07`, `08`, `0D`, `12` | S R | NR level, PBT inner, PBT outer, notch position, NB level |
| `15 01`, `02`, `05`, `07` | R | squelch open, S-meter, tone squelch open, overflow |
| `16 02`, `12`, `22`, `40`, `41`, `48` | S R | preamp, AGC, NB, NR, auto notch, manual notch |
| `16 42`, `43`, `4B`, `5B`, `5D` | S R | tone, TSQL, DTCS, digital squelch, tone type |
| `16 4A`, `4F`, `56`, `57`, `65` | S R | AFC, twin peak filter, filter shape, notch width, IP+ |
| `1A 03`, `04`, `06`, `0A` | S R | filter width, AGC time, DATA mode, overflow (`0A` only R) |
| `1B 00`, `01`, `02`, `07` | S R | tone frequency, TSQL frequency, DTCS code, CSQL code |
| `21 00`, `01` | S R | RIT frequency, RIT on/off |

Everything else behind 29 answers `FA`: transmit, scan, memory write and clear, exchange, receiver selection, settings menu, service commands.

The radio stores the AGC time (`1A 04`) and the filter shape (`16 56`) once per mode for both receivers, so a change on one also changes the other when both use the same mode. This is the same without 29.

The radio's own rules stay: both receivers cannot be on the same band, some settings depend on the mode, and in satellite mode `25` and `26` answer `FA`.

## Examples

MAIN on 145.000 MHz USB and selected, SUB on 433.000 MHz FM.

```
FE FE A2 E0 07 D2 FD                           which receiver is selected?  00 = MAIN
  -> FE FE E0 A2 07 D2 00 FD
FE FE A2 E0 29 01 03 FD                        read SUB frequency: 433.000.000
  -> FE FE E0 A2 29 01 03 00 00 00 33 04 FD
FE FE A2 E0 29 01 05 00 50 43 32 04 FD         set SUB to 432.435.000
  -> FE FE E0 A2 FB FD
FE FE A2 E0 29 01 03 FD                        read it again
  -> FE FE E0 A2 29 01 03 00 50 43 32 04 FD
FE FE A2 E0 29 00 03 FD                        MAIN is still on 145.000.000
  -> FE FE E0 A2 29 00 03 00 00 00 45 01 FD
FE FE A2 E0 29 01 04 FD                        read SUB mode: 05 = FM, filter 2
  -> FE FE E0 A2 29 01 04 05 02 FD
FE FE A2 E0 29 01 06 01 01 FD                  set SUB to USB, FIL1
  -> FE FE E0 A2 FB FD
FE FE A2 E0 29 01 04 FD                        read it again
  -> FE FE E0 A2 29 01 04 01 01 FD
FE FE A2 E0 29 01 14 02 01 28 FD               set SUB RF gain to 128 (50 %)
  -> FE FE E0 A2 FB FD
FE FE A2 E0 29 01 14 02 FD                     read SUB RF gain
  -> FE FE E0 A2 29 01 14 02 01 28 FD
FE FE A2 E0 29 00 14 02 FD                     read MAIN RF gain: not changed
  -> FE FE E0 A2 29 00 14 02 00 00 FD
FE FE A2 E0 29 01 16 02 01 FD                  SUB preamp on
  -> FE FE E0 A2 FB FD
FE FE A2 E0 29 01 16 02 FD                     read it
  -> FE FE E0 A2 29 01 16 02 01 FD
FE FE A2 E0 29 01 1C 00 FD                     transmit commands are refused
  -> FE FE E0 A2 FA FD
FE FE A2 E0 07 D2 FD                           MAIN is still selected
  -> FE FE E0 A2 07 D2 00 FD
```
