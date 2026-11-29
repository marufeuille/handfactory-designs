// Comandante C40 spine stand v1 (AeroStack-style: back spine, front-open)
// Proto design. All unmeasured clearances are marked 仮 (provisional).
// part: "all" | "base" | "top"
part = "all";

$fn = 96;

// ---- parameters (mm) ----
body_bore   = 64;   // body seat inner (v3 flat stand value)
body_h      = 160;  // body height (nominal)
cup_bore    = 63;   // catch cup recess (cup nominal Ø60)
cup_h       = 65;   // catch cup height (nominal)

// base plate
plate_w = 100; plate_d = 110; plate_t = 8; plate_r = 6;
// plate spans y in [-66, +44]; body axis at origin

// body seat (owner's revision 4): back wall 10mm + centre catch as a
// RING (outer Ø52, wall 2mm, hollow middle) — the grind-adjust dial
// sits in the hollow, so the centre stays flat where the dial is.
wall_ri = 32;       // back wall inner face Ø64
wall_ro = 40;       // back wall outer Ø80
wall_top = 18;      // 10mm above plate top (z=8)
wall_arc = 130;     // back wall arc (deg, centred on -y)
ring_ro = 26;       // centre ring outer Ø52
ring_ri = 24;       // centre ring inner Ø48 (wall 2mm)
ring_top = 10;      // 2mm above plate top

// spine
spine_w = 20; spine_d = 22;
spine_y0 = -62; spine_y1 = -40;       // front face at y=-40 (tangent to claw back)
spine_top_base = 120;                  // base part spine top
socket_w = 13; socket_d = 15; socket_depth = 28;
tenon_w = 12.4; tenon_d = 14.4;        // 0.3/side clearance

// cup shelf (on top part)
shelf_z0 = 126; shelf_t = 8;           // body alone 100 (measured) + stub allowance 14 + clearance 4
shelf_r  = 40;
shelf_hole = 30;                       // centre hole so the axle stub can poke through (仮)
cup_recess = 2.5;

// top arm (crank hook, provisional — fit unverified)
arm_z0 = 202; arm_t = 10;              // top at 212
arm_w = 64; arm_y1 = 36;               // extends forward from spine
slot_w = 24; slot_back = -6;           // U-notch for crank shaft, lid rests on arm

module rounded_plate() {
  hull() for (sx = [-1, 1], sy = [-1, 1])
    translate([sx * (plate_w/2 - plate_r), -11 + sy * (plate_d/2 - plate_r), 0])
      cylinder(h = plate_t, r = plate_r);
}

module back_wall() {
  // low arc wall at the back only; front and sides stay open
  rotate([0, 0, 270 - wall_arc/2])
    rotate_extrude(angle = wall_arc)
      polygon([[wall_ri, 8], [wall_ro, 8], [wall_ro, wall_top],
               [wall_ri, wall_top]]);
}

module centre_ring() {
  // hollow ring catch: wall 2mm, middle open for the grind dial
  difference() {
    translate([0, 0, 8]) cylinder(h = ring_top - 8, r = ring_ro);
    translate([0, 0, 7]) cylinder(h = 5, r = ring_ri);
  }
}

module spine_block(z0, z1) {
  translate([-spine_w/2, spine_y0, z0])
    cube([spine_w, spine_d, z1 - z0]);
}

module base_part() {
  difference() {
    union() {
      rounded_plate();
      back_wall();
      centre_ring();
      spine_block(plate_t, spine_top_base);
    }
    // centre well: the grind-adjust screw protrudes below the body's
    // rim (owner's finding), so the centre needs a 3mm escape
    translate([0, 0, 5]) cylinder(h = 4, r = 23);
    // tenon socket at spine top
    translate([-socket_w/2, (spine_y0+spine_y1)/2 - socket_d/2,
               spine_top_base - socket_depth])
      cube([socket_w, socket_d, socket_depth + 1]);
  }
}

module top_part() {
  yc = (spine_y0 + spine_y1) / 2;
  union() {
    // tenon
    translate([-tenon_w/2, yc - tenon_d/2, spine_top_base - socket_depth])
      cube([tenon_w, tenon_d, socket_depth]);
    // spine continuation
    spine_block(spine_top_base, arm_z0 + arm_t);
    // cup shelf: disc + neck to spine, centre hole, cup recess
    difference() {
      union() {
        translate([0, 0, shelf_z0]) cylinder(h = shelf_t, r = shelf_r);
        translate([-16, -52, shelf_z0]) cube([32, 34, shelf_t]); // neck
      }
      translate([0, 0, shelf_z0 - 1]) cylinder(h = shelf_t + 2, d = shelf_hole);
      translate([0, 0, shelf_z0 + shelf_t - cup_recess])
        cylinder(h = cup_recess + 1, d = cup_bore);
    }
    // top arm with U-notch (crank lid rests on top, shaft in slot) — 仮
    difference() {
      translate([-arm_w/2, spine_y0, arm_z0])
        cube([arm_w, arm_y1 - spine_y0, arm_t]);
      translate([-slot_w/2, slot_back, arm_z0 - 1])
        cube([slot_w, arm_y1 - slot_back + 1, arm_t + 2]);
    }
  }
}

// exported in positive octant (min corner at origin), repo convention
translate([plate_w/2, 66, 0]) {
  if (part == "base") base_part();
  else if (part == "top") top_part();
  else { base_part(); top_part(); }
}
