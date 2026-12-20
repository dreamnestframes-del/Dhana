# Science notes and accuracy rules

This file explains what each scene claims, and where the picture is a simplification. It also records how the brief's accuracy rules were applied.

## Accuracy rules from the brief and how they were applied

| Rule | How it is applied |
|---|---|
| Multiple ropes, never a single rope | Six suspension ropes are modelled everywhere: car hitch, sheave grooves, counterweight. Scene 2 and scene 16a state it explicitly ("ஒரே கயிற்றுல தொங்கல", ✗ ஒரே ஒரு கயிறு). |
| Machine brake ≠ governor | They are separate scenes (7 and 8–9), separate parts in the model (the drum brake on the motor shaft versus the governor on its own stand), and appear separately in the list in scene 8. |
| Power failure ≠ overspeed | Scene 8 shows the list "Machine Brake → மின்சாரம் போனால் / Overspeed Governor → அளவுக்கு மீறிய வேகம்". The narration for scenes 7 and 8 keeps the two situations apart. |
| The safety gear grips the rails | The wedges move up a tapered housing and clamp both faces of the guide-rail blade (scenes 1f and 11). The car, not the rope, is stopped on the rail. |
| The counterweight moves opposite to the car | Driven by one relation in `world.js`: cwtBottom = K − carY. It is shown with arrows in 5b. In the hook, after the ropes part, the counterweight falls onto its own pit buffer. |
| Buffers are in the pit | Oil buffers stand in the pit under the car, with a separate buffer under the counterweight (scenes 13, 14, 18). |
| Elevators are not all the same | Scene 15 shows traction (motor, ropes, counterweight) next to hydraulic (pump, oil, cylinder, piston, no counterweight). Scene 7 says "this design". |
| Never claim elevators cannot fail | Scene 16 says "எந்த இயந்திரமும் பழுதே ஆகாதுன்னு சொல்ல முடியாது" with the tag "பழுதே ஆகாத இயந்திரம் இல்லை · பராமரிப்பு அவசியம்". Scene 17 explains why maintenance matters. The hook is tagged "உருவகக் காட்சி · நிஜத்தில் இது மிக அரிது". |
| No invented numbers | The narration and the screen contain no speeds, loads, safety factors, rope counts required by code, trip speeds or statistics. The model's dimensions are only for drawing and are never shown. |

## What each mechanism does, as shown

1. **Suspension ropes.** Steel wire ropes: wires laid into strands, strands laid around a core. Several ropes share the load. The macro in 2b is a drawing model of a typical 8-strand construction, tagged as enlarged.
2. **Traction sheave.** It drives the ropes by friction between the rope and the groove. The ropes are not fixed to the sheave. The cutaway in 3b shows the ropes seated in the grooves.
3. **Electric motor.** The current in the stationary stator windings creates a rotating magnetic field, which turns the rotor. The rotating coil glow in 4b is an illustration of that field, not a measurement.
4. **Counterweight.** It balances the weight of the car plus part of the rated load, so the motor only has to move the difference. Its travel is opposite to the car's.
5. **Machine brake.** In the common spring-applied, electrically released design shown here:
   - With power on, the electromagnet holds the shoes off the drum.
   - When power is lost or the controller stops the car, springs press the shoes onto the drum on the motor shaft.

   The shoe gap is exaggerated on screen, and the tag says so.
6. **Overspeed governor.** A sheave driven by its own governor rope, which moves with the car.
   - Above a set tripping speed, centrifugal flyweights swing out, trip a latch, and the jaws grip the governor rope.
   - Many governors also open an electrical overspeed switch first. The switch is modelled but not stressed in the narration.
   - No tripping speed is given.
7. **Governor rope and safety lever.** Once the governor rope is held, the car's continued downward movement pulls the safety lever up. The lever lifts the safety-gear wedges.
8. **Safety gear.** A progressive (wedge) type is shown. The wedges are drawn up between the tapered housing and the rail and clamp the blade. Friction brings the car to a stop gradually rather than instantly. Instantaneous types also exist; we show one typical type only.
9. **Guide rails.** Steel T-rails fixed to the shaft. Guide shoes or rollers keep the car aligned. The safety gear acts on the same rails.
10. **Buffers.** In the pit. The oil buffer shown pushes oil through an orifice as the plunger is compressed, which dissipates the remaining kinetic energy. Spring and polyurethane buffers are also used; they are not shown.
11. **Traction vs hydraulic.**
    - Traction: a motor-driven sheave, ropes and a counterweight.
    - Hydraulic (direct-acting, in-ground cylinder shown): a pump pushes oil into a cylinder and the piston lifts the car; lowering is by releasing oil. Other hydraulic arrangements exist.
12. **Maintenance.** It is shown as an inspection of ropes, brake, governor, safety gear and door locks while the lift is out of service. Intervals and procedures depend on local regulations and the manufacturer, so none are stated.

## Simplifications (deliberate, and declared on screen where they matter)

- **Hook physics.**
  - Free fall uses g. Deceleration after engagement is a constant chosen only for the drawing (not a quoted figure).
  - The rope-break scenario is a dramatized, very rare event. Real ropes are inspected and replaced long before such a failure.
  - Tags: "உருவகக் காட்சி · நிஜத்தில் இது மிக அரிது" and "மெதுவாக்கப்பட்ட காட்சி".
- **Proportions.** The governor, safety gear and buffer are slightly enlarged relative to the car so that they read on a phone screen.
- **One example of each.** Only one design is shown for each part: a gearless machine with a drum brake, a centrifugal flyweight governor, a progressive wedge safety gear and an oil buffer. Real installations vary.
- **The machine room on top.** Many modern lifts are machine-room-less; the principle is the same.

## References for further reading

These sources are for background reading. They were **not** fetched or quoted during production, and no figures were taken from them:
- EN 81-20 / EN 81-50: European safety rules for the construction and installation of lifts.
- ASME A17.1 / CSA B44: Safety Code for Elevators and Escalators (North America).
- Elevator engineering handbooks and manufacturer technical literature on traction machines, governors, safety gear and buffers.
- Historical note (not used in the video): the elevator safety brake was famously demonstrated by Elisha Otis in the 1850s.
