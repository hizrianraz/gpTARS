// gpTARS J01-D. External passive gauge study only. Dimensions in millimetres.
// Review only. Local Y=0 at gauge axis. 0 and 0 give neutral.
// Change slide and swing to inspect extremes, or show only one ID.
slide=0; // [-2.95:0.05:4.55]
swing=0; // [-3.85:0.05:3.85]
datum=false;
guard=true;
only="";
$fn=192;
assert(slide>=-2.95 && slide<=4.55 && abs(swing)<=3.85 && (!datum || (slide==0 && swing==0)));
module cyl(x,l,d) {translate([x,0,0]) rotate([0,90,0]) cylinder(d=d,h=l);}
module piece(id,g) {
 if((guard || id[0]!="G") && (only=="" || only==id) && (g!="D" || datum))
 color(id[0]=="G"?"#86b5ff33":id=="J06"?"#25344d":g=="F"?"#86b5ff":g=="L"?"#2465df":"#d6dce4")
 translate([0,(g=="F" || g=="D")?0:slide,0]) rotate([g=="R"?swing:0,0,0]) children();
}
// fixed slot
piece("J01","F") difference(){
 translate([-55,-26,-42.0]) cube([1.9,52,84]);
 hull(){ translate([0,-3.2,0]) cyl(-55.1,2.1,30.0); translate([0,4.8,0]) cyl(-55.1,2.1,30.0); }
}
// leg witness
piece("J02","R") difference(){
 translate([-58.3,-26,-24.0]) cube([1.9,52,48]);
 cyl(-58.4,2.1,30.0);
}
// surrogate sleeve
piece("J03","L") difference(){
 cyl(-60,9,28.48);
 cyl(-60.1,9.2,8.02);
}
// locator web
piece("J04","R") difference(){
 translate([-92.42,-205.415,-18.0]) cube([7.04,225.415,36]);
 cyl(-92.52,7.24,22.008);
}
// float ear
piece("J04b","R") difference(){
 translate([-72.55,-20,-18.0]) cube([7.3,40,36]);
 cyl(-72.65,7.5,22.008);
}
// backing
piece("J05","R") difference(){
 translate([-120.95,-209.415,-32.45]) cube([64.1,4.0,64.9]);
}
// pad incl bond
piece("J06","R") difference(){
 translate([-120.95,-212.965,-32.45]) cube([64.1,3.55,64.9]);
}
// locating 608 envelope
piece("J07","R") difference(){
 cyl(-92.4,7.0,22);
 cyl(-92.5,7.2,8);
}
// floating 608 envelope
piece("J07b","R") difference(){
 cyl(-72.4,7.0,22);
 cyl(-72.5,7.2,8);
}
// plain pin
piece("J08","L") difference(){
 cyl(-121,100,7.996);
}
// left cheek
piece("B01","L") difference(){
 translate([-106,-16,-16.0]) cube([8,56,32]);
 cyl(-106.1,8.2,8.02);
}
// right cheek
piece("B02","L") difference(){
 translate([-43,-16,-16.0]) cube([8,56,32]);
 cyl(-43.1,8.2,8.02);
}
// carriage bar
piece("B03","L") difference(){
 translate([-106,40,-16.0]) cube([71,10,32]);
}
// lower stop
piece("B04","F") difference(){
 translate([-79,29.05,-24.0]) cube([10,8.0,48]);
}
// upper stop
piece("B05","F") difference(){
 translate([-79,54.55,-24.0]) cube([10,8.0,48]);
}
// left collar
piece("B06","L") difference(){
 cyl(-118.05,12.0,28);
 cyl(-118.15,12.2,7.996);
}
// right collar
piece("B07","L") difference(){
 cyl(-34.95,12.0,28);
 cyl(-35.05,12.2,7.996);
}
// left spacer
piece("B08","L") difference(){
 cyl(-98,5.58,11);
 cyl(-98.1,5.78,8.04);
}
// inter bearing spacer
piece("B09","L") difference(){
 cyl(-85.4,13.0,11);
 cyl(-85.5,13.2,8.04);
}
// link spacer
piece("B09b","L") difference(){
 cyl(-65.38,5.38,11);
 cyl(-65.48,5.58,8.04);
}
// right spacer
piece("B10","L") difference(){
 cyl(-51,8,11);
 cyl(-51.1,8.2,8.04);
}
// locator lip L
piece("B11","R") difference(){
 cyl(-93.92,1.5,30);
 cyl(-94.02,1.7,19.6);
}
// locator lip R
piece("B12","R") difference(){
 cyl(-85.38,1.5,30);
 cyl(-85.48,1.7,19.6);
}
// floating lip L
piece("B11b","R") difference(){
 cyl(-74.05,1.5,30);
 cyl(-74.15,1.7,19.6);
}
// floating lip R
piece("B12b","R") difference(){
 cyl(-65.25,1.5,30);
 cyl(-65.35,1.7,19.6);
}
// witness bridge inner
piece("B13","R") difference(){
 translate([-85.38,16,-10.0]) cube([12.83,4,20]);
}
// witness bridge outer
piece("B13b","R") difference(){
 translate([-65.25,16,-10.0]) cube([6.95,4,20]);
}
// lower tie
piece("B14","R") difference(){
 translate([-85.38,-20,-10.0]) cube([12.83,4,20]);
}
// base
piece("C01","F") difference(){
 translate([-171,-242.965,-114.0]) cube([200,12.0,200]);
}
// rear column
piece("C02","F") difference(){
 translate([-151,-230.965,-96.0]) cube([160,338.965,16]);
}
// MGNR12R rail
piece("C03r","F") difference(){
 translate([-103,-5,-80.0]) cube([12,100,8]);
}
// MGN12H cap proxy
piece("C04","L") difference(){
 translate([-110.5,22.3,-72.0]) cube([27.0,45.4,5]);
}
// block leg left
piece("C05","L") difference(){
 translate([-110.5,22.3,-77.0]) cube([7.5,45.4,5]);
}
// block leg right
piece("C06","L") difference(){
 translate([-91,22.3,-77.0]) cube([7.5,45.4,5]);
}
// adapter
piece("C07","L") difference(){
 translate([-112,29,-67.0]) cube([30,32,6]);
}
// carriage reach
piece("C08","L") difference(){
 translate([-105,40,-61.0]) cube([16,10,45]);
}
// fixed wall tab
piece("C09","F") difference(){
 translate([-53.1,-23,-80.0]) cube([18.1,46,49]);
}
// left cheek tail
piece("C12","L") difference(){
 translate([-106,-95,-12.0]) cube([8,79,24]);
}
// shoe carrier
piece("C13","L") difference(){
 translate([-106,-116,-34.0]) cube([8,21,68]);
}
// front limit
piece("C14","L") difference(){
 translate([-98,-110,25.443327461735215]) cube([17,8,8.556672538264785]);
}
// rear limit
piece("C15","L") difference(){
 translate([-98,-110,-34.0]) cube([17,8,8.556672538264785]);
}
// datum REMOVE TO SWEEP
piece("C16","D") difference(){
 translate([-132,-230.965,-45.0]) cube([86,18.0,90]);
}
// common stop buttress
piece("C17","F") difference(){
 translate([-81,20,-80.0]) cube([14,50,56]);
}
// hold spine
piece("H01","F") difference(){
 translate([-145,-5,-80.0]) cube([28,100,11]);
}
// holding strip
piece("H02","F") difference(){
 translate([-136,-5,-69.0]) cube([10,100,8]);
}
// holder body
piece("H03","L") difference(){
 translate([-141,30,-61.0]) cube([20,30,13]);
}
// left jaw
piece("H04","L") difference(){
 translate([-141,30,-69.0]) cube([5,30,8]);
}
// right jaw
piece("H05","L") difference(){
 translate([-126,30,-69.0]) cube([5,30,8]);
}
// holder link
piece("H06","L") difference(){
 translate([-121,37,-67.0]) cube([9,16,6]);
}
// front panel
piece("G01","F") difference(){
 translate([-162,-230.965,70.0]) cube([182,355.965,4]);
}
// left panel
piece("G02","F") difference(){
 translate([-162,-230.965,-104.0]) cube([4,355.965,174]);
}
// right panel
piece("G03","F") difference(){
 translate([16,-230.965,-104.0]) cube([4,355.965,174]);
}
// back panel
piece("G04","F") difference(){
 translate([-162,-230.965,-108.0]) cube([182,355.965,4]);
}
// top panel
piece("G05","F") difference(){
 translate([-162,125,-108.0]) cube([182,4,182]);
}
// left foot
piece("A01","F") difference(){
 translate([-203,-242.965,-96.0]) cube([32,12.0,166]);
}
// right foot
piece("A02","F") difference(){
 translate([29,-242.965,-96.0]) cube([32,12.0,166]);
}
