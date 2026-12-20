# SO101 gripper variants and torque check (#105)

## Variants found

| Variant | Source | Notes |
|---|---|---|
| Stock moving jaw | [SO-ARM100 repo, `Moving_Jaw_SO101.stl`](https://github.com/adityachandrath/SO-ARM100) | base for a modified jaw, same mount |
| Fin-Ray gripper | [MakerWorld 2075813](https://makerworld.com/models/2075813) | soft compliant fingers, about 4.7 h print, license not seen |
| Parallel gripper | [Robonine SO-ARM100/101 parallel gripper](https://raw.githubusercontent.com/roboninecom/SO-ARM100-101-Parallel-Gripper/main/docs/specifications.md) | open source, PLA or PETG, parallel jaws |
| Flexible gripper | [Seeed SO-ARM101 Pro](https://openelab.io/products/seeed-studio-so-arm101-pro-flexible-gripper) | commercial, compatibility not promised |

No tool holder or lever jaw for opening bottles was found. The search results mention nothing dedicated, so it would be a custom print: a stock jaw with a hook or a slot that holds a lever.

## Torque check

Motor figures ([Waveshare ST3215](https://docs.waveshare.com/ST3215_Servo), [Seeed STS3215 datasheet](https://files.seeedstudio.com/Bazaar/product_pdf/108090023.pdf)):

| Version | Stall | Rated |
|---|---|---|
| 12 V | 30 kg.cm = 2.94 N.m | not listed |
| 7.4 V | 19.5 kg.cm = 1.91 N.m | 5 kg.cm = 0.49 N.m |

The force to remove a crown cap was not found: sources say it is not published and must be measured with a force gauge. The estimate below uses an assumed value.

Assumption, to measure: 20 N at the end of a 0.10 m opener handle pivoting on the cap rim.

- Torque on the joint that drives the handle: 20 N x 0.10 m = 2.0 N.m.
- That is above the 7.4 V stall torque (1.91 N.m) and under the 12 V stall (2.94 N.m), far above the 0.49 N.m rated torque.
- The gripper jaw is only a few centimeters long, so prying with the jaw itself is out. The shoulder or elbow motors carry more load through the arm geometry, so the pry should be a slow arm motion with the tool held rigid.

## Verdict

Not proven. With a lever of 0.10 m the needed torque is near the stall limit of the motors, so the real arm is risky for temperature and stall. Measure the removal force of a real cap first (a force gauge or a kitchen scale on a lever). If it is above about 10 N at the handle, switch to a longer lever or a plastic screw cap.

## Needs input

- Measure the crown cap removal force on a real bottle.
- The arm is 12 V (confirmed), so the 12 V stall of 2.94 N.m applies.
