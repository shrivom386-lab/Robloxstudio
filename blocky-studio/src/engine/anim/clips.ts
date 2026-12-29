// Animation clips as keyframe data (degrees, frames at 30 fps) and a seekable evaluator.
// Conventions: shoulderPitch 0 = arm down, 90 = forward, 180 = up; shoulderRoll 0 = against body, 90 = straight out;
// hipPitch + = leg forward; headYaw + = to the left of the character; headPitch + = down; torsoPitch + = lean forward.
// Timings measured on the reference (reconstruction report D, section 8); rig-space angles are estimates.
import { evalTrack, Key } from "../core/ease";
import { Registry } from "../core/registry";

export type Pose = Record<string, number>;
export type Clip = { loop?: boolean; period?: number; tracks: Record<string, Key[]> };

export const clips = new Registry<Clip>("clip");
const both = (name: string, keys: Key[]) => ({ ["L." + name]: keys, ["R." + name]: keys });

clips.add("rest", { tracks: {} });
clips.add("shrugOut", { tracks: both("shoulderRoll", [{ f: 0, v: 0 }, { f: 2, v: 40, ease: "backOut" }, { f: 3, v: 42 }, { f: 15, v: 35, ease: "settle" }]) });
clips.add("wave", {
  tracks: {
    "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 3, v: 165, ease: "snap" }, { f: 26, v: 165 }, { f: 28, v: 0, ease: "snap" }],
    "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 3, v: 72, ease: "snap" }, { f: 8.75, v: 24, ease: "sine" }, { f: 14.5, v: 72, ease: "sine" }, { f: 20.25, v: 24, ease: "sine" }, { f: 26, v: 72, ease: "sine" }, { f: 28, v: 0, ease: "snap" }],
  },
});
clips.add("handUpQuick", { tracks: { "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 2, v: 120, ease: "snap" }], "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 2, v: 15, ease: "snap" }] } });
clips.add("pointUp", {
  tracks: {
    "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 2, v: 135, ease: "snap" }, { f: 3, v: 145, ease: "backOut" }, { f: 5, v: 140 }, { f: 18, v: 140 }, { f: 20, v: 0, ease: "snap" }],
    "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 3, v: 20, ease: "snap" }, { f: 18, v: 20 }, { f: 20, v: 0, ease: "snap" }],
  },
});
clips.add("armsUp", { tracks: { ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 2, v: 160, ease: "backOut" }]), ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 2, v: 20, ease: "snap" }]) } });
clips.add("castForward", { tracks: { "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 7, v: 95, ease: "snap" }, { f: 9, v: 90 }], torsoPitch: [{ f: 0, v: 0 }, { f: 9, v: 0 }, { f: 11, v: -10, ease: "snap" }] } });
clips.add("castUpBoth", { tracks: { ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 150, ease: "snap" }]), ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 25, ease: "snap" }]) } });
clips.add("reachForward", { tracks: { "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 3, v: 62, ease: "snap" }] } }); // arm held forward and down, as in S24
clips.add("presentPlate", { tracks: { "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 14, v: 80, ease: "smooth" }] } });
clips.add("cheerLoop", {
  loop: true, period: 12,
  tracks: {
    "L.shoulderPitch": [{ f: 0, v: 150 }, { f: 6, v: 175, ease: "sine" }, { f: 12, v: 150, ease: "sine" }],
    "R.shoulderPitch": [{ f: 0, v: 175 }, { f: 6, v: 150, ease: "sine" }, { f: 12, v: 175, ease: "sine" }],
    ...both("shoulderRoll", [{ f: 0, v: 20 }]),
    rootY: [{ f: 0, v: 0 }, { f: 3, v: 0.15, ease: "sine" }, { f: 6, v: 0, ease: "sine" }, { f: 9, v: 0.15, ease: "sine" }, { f: 12, v: 0, ease: "sine" }],
  },
});
clips.add("walk", {
  loop: true, period: 20,
  tracks: {
    "L.shoulderPitch": [{ f: 0, v: -30 }, { f: 10, v: 30, ease: "sine" }, { f: 20, v: -30, ease: "sine" }],
    "R.shoulderPitch": [{ f: 0, v: 30 }, { f: 10, v: -30, ease: "sine" }, { f: 20, v: 30, ease: "sine" }],
    "L.hipPitch": [{ f: 0, v: 35 }, { f: 10, v: -35, ease: "sine" }, { f: 20, v: 35, ease: "sine" }],
    "R.hipPitch": [{ f: 0, v: -35 }, { f: 10, v: 35, ease: "sine" }, { f: 20, v: -35, ease: "sine" }],
  },
});
clips.add("runLeaning", {
  loop: true, period: 14,
  tracks: {
    torsoPitch: [{ f: 0, v: 28 }], ...both("shoulderPitch", [{ f: 0, v: -40 }]), headPitch: [{ f: 0, v: -25 }],
    "L.hipPitch": [{ f: 0, v: 55 }, { f: 7, v: -55, ease: "sine" }, { f: 14, v: 55, ease: "sine" }],
    "R.hipPitch": [{ f: 0, v: -55 }, { f: 7, v: 55, ease: "sine" }, { f: 14, v: -55, ease: "sine" }],
  },
});

// ---------------------------------------------------------------- story clips added for shadow-lunch-hi
// big open-mouthed bite: both arms forward, torso and head lean in, jaw down, then release
clips.add("chomp", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 100, ease: "snap" }, { f: 10, v: 88, ease: "snap" }, { f: 15, v: 0, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 18, ease: "snap" }, { f: 10, v: 18 }, { f: 15, v: 0, ease: "snap" }]),
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: 16, ease: "snap" }, { f: 10, v: 14 }, { f: 15, v: 0, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 14, ease: "snap" }, { f: 10, v: 10 }, { f: 15, v: 0, ease: "snap" }],
  },
});
// swallowing: chin drops, shoulders lift, a little rebound with the head up
clips.add("gulp", {
  tracks: {
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: 10, ease: "snap" }, { f: 9, v: 2 }, { f: 13, v: 0, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 20, ease: "snap" }, { f: 9, v: -8, ease: "backOut" }, { f: 15, v: 0, ease: "snap" }],
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 30, ease: "snap" }, { f: 12, v: 30 }, { f: 16, v: 0, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 34, ease: "snap" }, { f: 12, v: 30 }, { f: 16, v: 0, ease: "snap" }]),
  },
});
// both hands pat a round belly, head tilted down
clips.add("patBelly", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 64, ease: "snap" }, { f: 10, v: 58, ease: "sine" }, { f: 16, v: 64, ease: "sine" }, { f: 22, v: 58, ease: "sine" }, { f: 28, v: 60 }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 32, ease: "snap" }]),
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 9, ease: "snap" }],
    headRoll: [{ f: 0, v: 0 }, { f: 4, v: 6, ease: "sine" }, { f: 14, v: -6, ease: "sine" }, { f: 24, v: 6, ease: "sine" }],
  },
});
// startled recoil: lean back, head up, arms half raised
clips.add("recoil", {
  tracks: {
    torsoPitch: [{ f: 0, v: 0 }, { f: 3, v: -13, ease: "backOut" }, { f: 18, v: -11 }],
    headPitch: [{ f: 0, v: 0 }, { f: 3, v: -8, ease: "snap" }],
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 3, v: 42, ease: "snap" }, { f: 18, v: 38 }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 3, v: 22, ease: "snap" }]),
  },
});
// hold something up in front of the face like a shield
clips.add("hideFace", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 110, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 16, ease: "snap" }]),
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: -6, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 6, ease: "snap" }],
  },
});
// point at yourself: right arm snaps forward then back down
clips.add("pointSelf", {
  tracks: {
    "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 3, v: 116, ease: "snap" }, { f: 15, v: 116 }, { f: 19, v: 0, ease: "snap" }],
    "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 3, v: 36, ease: "snap" }, { f: 15, v: 36 }, { f: 19, v: 0, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 3, v: 8, ease: "snap" }, { f: 19, v: 0, ease: "snap" }],
  },
});
// drool: lolling head and greedy look toward the viewer
clips.add("drool", {
  tracks: {
    headPitch: [{ f: 0, v: 4 }, { f: 8, v: 10, ease: "sine" }, { f: 16, v: 5, ease: "sine" }, { f: 24, v: 10, ease: "sine" }],
    headRoll: [{ f: 0, v: -4 }, { f: 12, v: 4, ease: "sine" }, { f: 24, v: -4, ease: "sine" }],
    torsoPitch: [{ f: 0, v: 8 }, { f: 12, v: 11, ease: "sine" }, { f: 24, v: 8, ease: "sine" }],
  },
});
// a held wide bite: both arms stretched forward, body leaning in, and it stays held
clips.add("biteHold", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 5, v: 96, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 5, v: 14, ease: "snap" }]),
    torsoPitch: [{ f: 0, v: 0 }, { f: 5, v: 20, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 5, v: 10, ease: "snap" }],
  },
});
// lean in, curious, hands slightly forward
clips.add("leanIn", {
  tracks: {
    torsoPitch: [{ f: 0, v: 0 }, { f: 6, v: 17, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 6, v: 9, ease: "snap" }],
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 6, v: 28, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 6, v: 10, ease: "snap" }]),
  },
});
// both hands clamped over the ears
clips.add("coverEars", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 150, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 42, ease: "snap" }]),
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 9, ease: "snap" }],
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: 4, ease: "snap" }],
  },
});
// one hand flies to the mouth: shock
clips.add("handGasp", {
  tracks: {
    "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 3, v: 102, ease: "snap" }],
    "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 3, v: 34, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 3, v: 5, ease: "snap" }],
    torsoPitch: [{ f: 0, v: 0 }, { f: 3, v: -4, ease: "snap" }],
  },
});
// presenting something in both hands at chest height, held
clips.add("presentBoth", {
  tracks: {
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 6, v: 78, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 6, v: 12, ease: "snap" }]),
    torsoPitch: [{ f: 0, v: 0 }, { f: 6, v: -3, ease: "snap" }],
  },
});
// hands on hips / belly rub wobble: a happy little shake of the torso and arms out low
clips.add("shakeHappy", {
  loop: true, period: 12,
  tracks: {
    torsoPitch: [{ f: 0, v: 4 }, { f: 6, v: 7, ease: "sine" }, { f: 12, v: 4, ease: "sine" }],
    headRoll: [{ f: 0, v: -5 }, { f: 6, v: 5, ease: "sine" }, { f: 12, v: -5, ease: "sine" }],
    ...both("shoulderPitch", [{ f: 0, v: 58 }]), ...both("shoulderRoll", [{ f: 0, v: 30 }]),
  },
});
// a giant shadow reaching up and out toward something on its right (viewer's left), held
clips.add("reachHigh", {
  tracks: {
    "R.shoulderPitch": [{ f: 0, v: 0 }, { f: 5, v: 132, ease: "snap" }],
    "R.shoulderRoll": [{ f: 0, v: 0 }, { f: 5, v: 34, ease: "snap" }],
    "L.shoulderPitch": [{ f: 0, v: 0 }, { f: 5, v: 22, ease: "snap" }],
    torsoPitch: [{ f: 0, v: 0 }, { f: 5, v: 8, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 5, v: -6, ease: "snap" }],
  },
});
// a giant shadow pointing down at the kid on its left (viewer's right), held
clips.add("pointGiant", {
  tracks: {
    "L.shoulderPitch": [{ f: 0, v: 0 }, { f: 4, v: 118, ease: "snap" }],
    "L.shoulderRoll": [{ f: 0, v: 0 }, { f: 4, v: 22, ease: "snap" }],
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: 10, ease: "snap" }],
  },
});
// head swivels toward the kid on the character's left (viewer's right), held
clips.add("turnToKid", {
  tracks: {
    headYaw: [{ f: 0, v: 0 }, { f: 5, v: 34, ease: "snap" }],
    torsoPitch: [{ f: 0, v: 0 }, { f: 5, v: 4, ease: "snap" }],
  },
});
// pulling something back toward the chest while leaning away
clips.add("pullBack", {
  tracks: {
    torsoPitch: [{ f: 0, v: 0 }, { f: 4, v: -11, ease: "snap" }],
    headPitch: [{ f: 0, v: 0 }, { f: 4, v: 4, ease: "snap" }],
    ...both("shoulderPitch", [{ f: 0, v: 0 }, { f: 4, v: 82, ease: "snap" }]),
    ...both("shoulderRoll", [{ f: 0, v: 0 }, { f: 4, v: 14, ease: "snap" }]),
  },
});

/** pose of a clip at local frame f (frames since the clip started). Pure and seekable. */
export const evalClip = (id: string, f: number): Pose => {
  const c = clips.get(id);
  const lf = c.loop && c.period ? ((f % c.period) + c.period) % c.period : f;
  const pose: Pose = {};
  for (const [name, keys] of Object.entries(c.tracks)) pose[name] = evalTrack(keys, lf);
  return pose;
};
