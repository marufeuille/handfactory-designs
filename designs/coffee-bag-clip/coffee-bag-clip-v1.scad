// コーヒーバッグクリップ v1（日本の200g袋サイズ）
// 機構: 袋口の中にコア（中子）を入れ、外からシェル（∩型チャネル）を横から
//       スライドさせて被せ、フィルムをコアとシェルの間で挟んで封をする。
//       中央はコアに隙間があり、シェル天面の注ぎ口から豆が出る。蓋はスナップ式。
//       開いている端はプラグで塞ぐ。
// 単位: mm / Z-up / 組立位置で出力（ビューア登録と共通の座標系）
// 寸法は全て起点値（仮）。特に bag_w は実測で確定する。

$fn = 64;

part = "all"; // "core" | "shell" | "lid" | "plug" | "all"

// ---- パラメータ（仮） ----
bag_w    = 120;   // 仮：対応する袋の折り口幅（実測待ち）
film_t   = 0.15;  // 仮：袋フィルム1枚の厚さ

core_t   = 4.2;   // コア厚（Y）
core_h   = 15;    // コア全高（レール含む）
rail_h   = 3;     // レール高さ
rail_t   = 3.2;   // レール厚
post_l   = 40;    // ポスト（挟み部）1本の長さ
gap_w    = 38;    // 中央の注ぎゾーン幅
core_l   = bag_w - 2;        // 118

cav_w    = 5.2;   // シェル内腔幅（Y）
cav_h    = 15.9;  // シェル内腔高さ
wall     = 2.2;   // シェル肉厚
shell_l  = 126;   // シェル全長
shell_w  = cav_w + 2 * wall; // 9.6
shell_h  = cav_h + wall;     // 18.1
rib_p    = 0.3;   // 挟みリブの出っ張り

spout_id = 26;    // 注ぎ口内径
spout_od = 31;    // ネック外径
plat_h   = 4;     // 注ぎ口土台（台座）の厚さ
neck_h   = 6.5;   // 土台から上のネック直筒部（蓋のグリップ部）
spout_top = shell_h + plat_h + neck_h;  // 注ぎ口天面のZ（28.6）

lid_od    = 36;
lid_id    = 31.6;
lid_skirt = 6.5;  // 蓋スカート高さ
lid_top   = 2.2;  // 蓋天面の厚さ

plug_l    = 8;

// 組立オフセット
core_x = -shell_l/2 + wall + 0.5 + core_l/2;  // コア中心のX（左端を閉端側に寄せる）
core_z = cav_h - core_h - 0.4;                // 0.5
plug_x = core_x + core_l/2 + plug_l/2;        // プラグ本体中心のX

module core() {
  // レール
  translate([0, 0, rail_h/2])
    cube([core_l, rail_t, rail_h], center = true);
  // ポスト2本（YZ断面はスタジアム形：断面の上下が丸い）
  for (sx = [-1, 1])
    translate([sx * (gap_w/2 + post_l/2), 0, 0])
      hull() {
        for (zz = [rail_h + 1.2, core_h - core_t/2])
          translate([0, 0, zz])
            rotate([0, 90, 0])
              cylinder(h = post_l, r = core_t/2, center = true);
      }
}

module shell() {
  difference() {
    union() {
      // 本体
      translate([0, 0, shell_h/2])
        cube([shell_l, shell_w, shell_h], center = true);
      // 注ぎ口の土台（チャネル天面に乗る小さい台座）
      translate([0, 0, shell_h])
        linear_extrude(plat_h)
          offset(r = 3)
            square([28, 10], center = true);
      // ネック直筒部
      translate([0, 0, shell_h + plat_h - 1])
        cylinder(h = neck_h + 1, d = spout_od);
      // 挟みリブ（ポストのゾーンだけ、両側の内壁に）
      for (sx = [-1, 1], sy = [-1, 1])
        translate([core_x + sx * (gap_w/2 + post_l/2), sy * (cav_w/2 - rib_p/2), 8])
          cube([post_l - 4, rib_p, 4], center = true);
    }
    // 内腔（下面と +X 端が開く）
    translate([(-shell_l/2 + wall) + (shell_l - wall + 2)/2, 0, cav_h/2 - 1])
      cube([shell_l - wall + 2, cav_w, cav_h + 2], center = true);
    // 注ぎ口の穴
    translate([0, 0, shell_h - 2])
      cylinder(h = plat_h + neck_h + 6, d = spout_id, center = true);
    // ネック上端の面取り（蓋の入り口）
    translate([0, 0, spout_top - 0.5])
      cylinder(h = 1.2, d1 = spout_od - 2.2, d2 = spout_od - 0.2, center = true);
  }
}

module lid() {
  difference() {
    cylinder(h = lid_skirt + lid_top, d = lid_od);
    // スナップリブ帯（下部は内径を絞る）
    translate([0, 0, -1])
      cylinder(h = 3.0, d = lid_id - 0.8);
    // 主空洞
    translate([0, 0, 2.0])
      cylinder(h = lid_skirt - 2.0 + 1, d = lid_id);
  }
}

module plug() {
  // 本体（内腔に差し込む）
  translate([0, 0, (cav_h - 0.3)/2])
    cube([plug_l, cav_w - 0.15, cav_h - 0.3], center = true);
  // 摘み
  translate([plug_l/2 + 1.5, 0, (cav_h - 0.3)/2])
    cube([3, 12, cav_h - 0.3], center = true);
}

module assembled() {
  translate([core_x, 0, core_z]) core();
  shell();
  translate([0, 0, spout_top - lid_skirt]) lid();
  translate([plug_x, 0, 0.15]) plug();
}

if (part == "core")
  translate([core_x, 0, core_z]) core();
else if (part == "shell")
  shell();
else if (part == "lid")
  translate([0, 0, spout_top - lid_skirt]) lid();
else if (part == "plug")
  translate([plug_x, 0, 0.15]) plug();
else
  assembled();
