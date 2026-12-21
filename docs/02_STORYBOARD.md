# Storyboard – HOW ELEVATORS PREVENT FALLING

1080×1920 · 9:16 · 30 fps · 180 s (natural timing, before voice sync) · 18 scenes / 32 shots.
All shots are defined in `web/src/shots.js` and are pure functions of time, so the preview, the stills and the final frames are identical.

**On-screen rules used throughout**
- English component labels with a leader line and arrowhead. Each label is anchored to a 3D point *inside* the real part, so it follows the part when the part moves.
- One or two labels at a time. Summary scenes (6, 14, 15, 18) bring their labels in one after another, timed to the spoken list.
- A Tamil chapter tag at the top.
- Honesty tags at the bottom whenever a shot is simulated, slowed down, cut away, enlarged or exaggerated.
- No human body. The technician is a translucent "ghost" figure.
- No music, no siren-like gliding tones, and no non-diegetic sounds: no UI ticks, transition whooshes, cinematic hits or drones. Only real-world sounds of the machine and its spaces, plus the narration. Every visible action has its own synthesized sound (see `audio/gen_sfx.py`). No bell-like rings and no hiss. While the narrator speaks, all other sound is ducked under the voice (`audio/mix_voice.py`).

**Chapters**
- இயக்கம் · TRACTION SYSTEM (2–6)
- பாதுகாப்பு அமைப்புகள் (7–14)
- ஒப்பீடு (15)
- ஏன் பாதுகாப்பானது? (16)
- பராமரிப்பு (17)
- முழுமையான பார்வை (18)

---

## Scene 1 · HOOK (0:00 – 0:20)

Tags: "உருவகக் காட்சி · நிஜத்தில் இது மிக அரிது" and "மெதுவாக்கப்பட்ட காட்சி".

The physics is simulated:
- Free fall, v = v₀ + g·τ.
- The governor trips, then its jaw closes.
- The governor rope lifts the safety lever.
- The wedges bite.
- The car decelerates progressively to a stop.

Screen time is slowed with a labelled time-warp so that the mechanism can be seen.

| Shot | Time | Picture | Labels / text | Sound |
|---|---|---|---|---|
| 1a | 0.0–3.0 | Low angle up the dark shaft. The car rides on its rope set and the counterweight passes. | Title: "லிஃப்ட் கயிறு அறுந்தால் / என்ன ஆகும்?" | Shaft room tone, travel rumble, rope creak |
| 1b | 3.0–6.0 | Close on the ropes above the car. Wires fray and ping, then all ropes part at 5.6 s and the upper ends whip away. | — | Rope creak, wire pings, rope snap (crack, twang, ring), rope whip |
| 1c | 6.0–7.8 | Wide: the car drops away down the shaft. The counterweight falls the opposite way onto its pit buffer (distant thud). | — | Air rush of the fall, distant thud |
| 1d | 7.8–10.6 | Machine room: the governor sheave over-speeds, the flyweights fly out, the pawl trips and the jaw clamps the governor rope. | OVERSPEED GOVERNOR | Governor whirr and ticks speeding up, govClick, jaw clamp |
| 1e | 10.6–11.8 | Car top: the governor rope stops and the falling car pulls the safety lever up. | — | Lever clack |
| 1f | 11.8–15.2 | Cutaway of the safety gear: the wedges ride up and grip the rail blade on both sides. The car slows to a stop. | SAFETY GEAR | Wedge bite, metal-on-rail grinding that dies away as the car slows, heavy stop |
| 1g | 15.2–20.0 | The car hangs still on the rails. Slow push-in. | Title: "லிஃப்ட் ஏன் / விழவில்லை?" + "கல்வி நோக்கத்திற்கான முப்பரிமாண மாதிரி" | Settle rattle, quiet shaft |

## Scene 2 · Steel Suspension Ropes (0:20 – 0:29.25)

| Shot | Picture | Labels | Sound |
|---|---|---|---|
| 2a | Six ropes run from the car hitch up into the dark. | STEEL SUSPENSION ROPES | Rope creak, shaft tone |
| 2b | Macro of a rope end: 8 strands, each of 1+6+9 wires, around a fibre core, with stepped cut layers. Tag: "பெரிதாக்கப்பட்ட மாதிரி". | STRAND · STEEL WIRES | Shaft tone |

## Scene 3 · Traction Sheave (0:29.25 – 0:38.5)

| Shot | Picture | Labels | Sound |
|---|---|---|---|
| 3a | Machine room: the sheave turns and the rope set runs over it. | TRACTION SHEAVE | Motor rumble, sheave |
| 3b | Front cutaway of the sheave rim showing the ropes seated in their grooves. Tag: "வெட்டுக் காட்சி (Cutaway)". | ROPE GROOVES | Motor rumble, sheave |

## Scene 4 · Electric Motor (0:38.5 – 0:47.75)

| Shot | Picture | Labels | Sound |
|---|---|---|---|
| 4a | The traction machine: housing, sheave and brake. | ELECTRIC MOTOR | Motor start, rumble |
| 4b | Quarter-section cutaway. The stator coils glow in a rotating phase pattern (illustrating the rotating magnetic field) and the magnet rotor turns. Tag: "வெட்டுக் காட்சி (Cutaway)". | STATOR · ROTOR | Motor rumble with speed |

## Scene 5 · Counterweight (0:47.75 – 0:57)

| Shot | Picture | Labels | Sound |
|---|---|---|---|
| 5a | Stacked steel plates in their frame, guide shoes on the counterweight rails. | COUNTERWEIGHT | Roller pass, shaft tone |
| 5b | Split view: the car rises and the counterweight descends (motion arrows ↑ ↓). | — | Travel rumble |

## Scene 6 · Complete traction system (0:57 – 1:06.25)

A transparent-wall overview from the machine down the shaft while the car travels. Labels appear one after another with the narration: ELECTRIC MOTOR → TRACTION SHEAVE → SUSPENSION ROPES → ELEVATOR CAR → COUNTERWEIGHT → GUIDE RAILS. Sound: motor, sheave and travel beds.

## Scene 7 · Machine Brake (1:06.25 – 1:15.5)

The drum brake beside the sheave. The power pill toggles:
- With power, the electromagnet lifts the arms and the shoes clear the drum.
- With power off, the springs close the shoes on the drum.

Labels: MACHINE BRAKE, SPRING, ELECTROMAGNET.

Tag: "இடைவெளி காட்சிக்காக மிகைப்படுத்தப்பட்டது" (the gap is exaggerated).

Sound: solenoid off, brake clack, motor stop.

## Scene 8 · Overspeed Governor (1:15.5 – 1:24.75)

The governor on its stand, its rope looping down the shaft.

Label: OVERSPEED GOVERNOR.

List "இரண்டு வெவ்வேறு நிலைமைகள்":
- Machine Brake → மின்சாரம் போனால்
- Overspeed Governor → அளவுக்கு மீறிய வேகம்

Sound: machine-room tone, governor whirr and ticks.

## Scene 9 · Centrifugal Flyweights (1:24.75 – 1:34)

A hood cutaway of the governor wheel. As speed rises, the crescent flyweights swing outward against their springs. At the trip point the pawl releases and the rope grip jaw closes.

Labels: CENTRIFUGAL FLYWEIGHTS, ROPE GRIP JAW.

Tag: "உருவகக் காட்சி · அதிக வேகம்".

Sound: governor whirr and ticks (faster with speed), trip click, jaw clamp.

## Scene 10 · Governor Rope (1:34 – 1:43.25)

The governor rope runs from the governor down to the car's safety lever (with a tension sheave in the pit). The rope is held, the car moves down, and the lever is pulled up (arrow).

Labels: GOVERNOR ROPE, SAFETY LEVER.

Tag: "மெதுவாக்கப்பட்ட காட்சி".

Sound: rope creak, lever clack.

## Scene 11 · Safety Gear (1:43.25 – 1:52.5)

Section through the progressive safety gear. The serrated wedges move up the tapered housing and close on both faces of the rail blade.

Labels: SAFETY GEAR, WEDGE, GUIDE RAIL.

Tag: "வெட்டுக் காட்சி · மெதுவாக்கப்பட்டது".

Sound: wedge bite, metal grinding on the rail, heavy stop.

## Scene 12 · Guide Rails (1:52.5 – 2:01.75)

T-section rails on brackets, running the full shaft height. The roller guide shoes run on the blade; the safety gear sits on the same rail.

Labels: GUIDE RAILS, GUIDE SHOE, SAFETY GEAR.

Sound: roller passes, travel.

## Scene 13 · Elevator Buffer (2:01.75 – 2:11)

In the pit, an oil buffer is shown in section. The car over-travels (simulated), the plunger is pushed down and oil is forced through the orifice.

Label: ELEVATOR BUFFER.

Tag: "உருவகக் காட்சி · கீழ் எல்லையைத் தாண்டுதல்".

Sound: pit tone, buffer hit, oil hiss.

## Scene 14 · Complete safety system (2:11 – 2:20.25)

Translucent shaft walls with a camera crane from the machine room to the pit. Labels follow the spoken list:
MULTIPLE ROPES → MACHINE BRAKE → OVERSPEED GOVERNOR → GOVERNOR ROPE → SAFETY GEAR → GUIDE RAILS → BUFFER.

Tag: "ஒளிபுகும் சுவர் · முழுப் பார்வை".

## Scene 15 · Traction vs Hydraulic (2:20.25 – 2:29.5)

Side-by-side models:
- **Traction:** motor and sheave, ropes, a side counterweight, and a deflector.
- **Hydraulic:** a pump unit, oil flow, an in-ground cylinder in a sectioned ground, and a piston lifting the car.

Labels: TRACTION / HYDRAULIC, MOTOR, ROPES, COUNTERWEIGHT, HYDRAULIC PUMP, CYLINDER, PISTON.

Sound: motor and pump only (no invented room tone).

## Scene 16 · Why is it safe? (2:29.5 – 2:38.75)

| Shot | Picture | Text |
|---|---|---|
| 16a | Ropes on the car hitch | ✗ ஒரே ஒரு கயிறு · ✓ பல Suspension Ropes |
| 16b | Shaft overview | "அடுக்கடுக்கான பாதுகாப்பு": 1 பல Suspension Ropes · 2 Machine Brake · 3 Governor + Safety Gear · 4 Buffer. Tag: "பழுதே ஆகாத இயந்திரம் இல்லை · பராமரிப்பு அவசியம்" |

## Scene 17 · Maintenance (2:38.75 – 2:48)

The ghost technician works with a flashlight. A checklist "பராமரிப்புச் சோதனை" ticks off each item:
- Suspension Ropes
- Machine Brake
- Overspeed Governor
- Safety Gear
- Door Locks

Tag: "பராமரிப்பு நேரம் · லிஃப்ட் சேவையில் இல்லை".

| Shot | Picture | Sound |
|---|---|---|
| 17a | Rope gauge on the ropes, then a brake check | Footsteps, flash click, gauge click |
| 17b | Governor inspection | Click |
| 17c | Pit, safety gear check | Pit tone |
| 17d | Landing door lock (label DOOR LOCK) | Latch click |

## Scene 18 · Final reveal (2:48 – 3:00)

| Shot | Picture | Sound |
|---|---|---|
| 18a | One continuous move from the traction machine, past the governor and counterweight, down the rails to the buffer. Labels appear in sequence: TRACTION MACHINE, OVERSPEED GOVERNOR, COUNTERWEIGHT, SAFETY GEAR, GUIDE RAILS, BUFFER. | Machine room → shaft, travel |
| 18b | Ground-floor lobby. The car arrives and the car and landing doors open. | Lobby room sound, car arrive, doors rolling (no chime) |
