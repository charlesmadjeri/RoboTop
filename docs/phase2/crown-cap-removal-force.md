# Crown cap removal force and the 12 V motor margin (#105)

The arm uses 12 V STS3215 motors: stall 30 kg.cm = 2.94 N.m ([Waveshare](https://docs.waveshare.com/ST3215_Servo)). The MuJoCo model limits each motor to 2.94 N.m on the `sts3215` class and 3.35 N.m on the actuators.

## What the sources give

- No standard or study with a lever pry-off force in newtons was found. Beverage pages that quote a figure (for example 120 to 180 N or 1.8 to 2.3 N.m) cite ISO 8672 and ASTM F2987 without a way to check them, so they are not used.
- The only measured removal data found is the [US 5,458,253 patent](https://patents.google.com/patent/US5458253A/en) (a crown cap design study, 1995). Its tables give the torque to remove a cap with a torque tester, in inch-pounds, 5 samples per cap type, 21 to 32 corrugations:

| Cap | Range of readings (in.lb) | In N.m (x 0.113) |
|---|---|---|
| Twist-off crown | 6.4 to 8.9 | 0.72 to 1.01 |
| Pry-off crown | 7.1 to 11.8 | 0.80 to 1.33 |

- Fewer corrugations (21 or 24) need more torque. The patent does not say how a pry-off cap is turned by the tester, so read these as the order of magnitude of the seal resistance, not as a lever force.
- Applying the cap takes 480 to 567 lbf (2.1 to 2.5 kN) for pry-off caps with 21 to 32 corrugations (crowning force, not removal).

## Margin with a lever (estimate, to measure)

Assumption: the seal resists with a moment of about 1.3 N.m about the cap rim, the worst tester reading above. Not measured on a lever.

| Opener handle length | Force at the handle | Joint torque if the joint is 0.20 m from the handle | If 0.30 m |
|---|---|---|---|
| 0.10 m | 13 N | 2.6 N.m (88% of the 2.94 N.m stall) | 3.9 N.m (over stall) |
| 0.20 m | 6.5 N | 1.3 N.m (44%) | 2.0 N.m (66%) |

## Verdict

Marginal with 12 V motors: a short lever puts the joints near stall, a long lever (0.20 m) leaves a margin of about 2 if the motor joints stay within 0.20 m of the handle. Heat is the other limit: the stall current is about 2.7 A, so the pry must be short. Measure the real removal force on one bottle (a luggage scale on the handle) before any print or real arm run, and rerun this table with the measured value.
