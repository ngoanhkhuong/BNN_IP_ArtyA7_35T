# Tao bitstream cho Arty A7-35T. Chay tu thu muc goc cua du an:
#   vivado -mode batch -source vivado/build.tcl
# CHUA CHAY THU voi Vivado that.
set part xc7a35ticsg324-1L
file mkdir build
read_verilog [glob rtl/*.v]
read_mem     [list mem/w1.mem mem/th.mem mem/w2.mem mem/b2.mem]
read_xdc     constraints/arty_a7_35.xdc
synth_design -top arty_top -part $part -flatten_hierarchy rebuilt
opt_design
place_design
route_design
report_utilization                -file build/arty_util.txt
report_utilization -hierarchical  -file build/arty_util_hier.txt
report_timing_summary             -file build/arty_timing.txt
report_power                      -file build/arty_power.txt
write_checkpoint -force build/arty_routed.dcp
set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
puts "WNS = $wns ns, Fmax = [expr {1000.0 / (10.0 - $wns)}] MHz"
if {$wns < 0} { error "Khong dat dinh thoi 100 MHz, khong tao bitstream" }
write_bitstream -force build/arty_top.bit
