// VESPER OS v11 — Parametric OpenSCAD Assembly: Build A 3D Humanoid Ai Robot
// Category: ai_robotics
$fn = 48;
joint1_deg = 35.0;
joint2_deg = -20.0;
joint3_deg = 15.0;
bolt_m3_radius = 1.6;

module vesper_gear(teeth=18, radius=12, thickness=5) {
  linear_extrude(height=thickness) {
    difference() {
      union() {
        circle(r=radius);
        for (i = [0:teeth-1]) rotate([0,0,i*(360/teeth)]) translate([radius,0,0]) square([3.2, 2.2], center=true);
      }
      circle(r=bolt_m3_radius * 2);
    }
  }
}

module vesper_assembly() {
}
vesper_assembly();