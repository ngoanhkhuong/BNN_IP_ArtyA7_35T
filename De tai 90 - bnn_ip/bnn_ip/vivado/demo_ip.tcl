# Run in a new Vivado instance after package_ip.tcl succeeds.
set here [file dirname [file normalize [info script]]]
set out [file normalize [file join $here .. ip_output]]
set repo [file join $out repo]
if {[llength [get_projects -quiet]] != 0} {error "Close the current project first."}
if {![file exists [file join $repo bnn_ip_1_0 component.xml]]} {error "Run package_ip.tcl first."}
if {[file exists [file join $out demo_project]]} {error "demo_project already exists; rename it before rerunning."}
create_project bnn_demo [file join $out demo_project] -part xc7a35ticsg324-1L
set_property ip_repo_paths [list $repo] [current_project]
update_ip_catalog
set defs [get_ipdefs -all edu.bnn:user:bnn_ip:1.0]
if {[llength $defs] == 0} {error "BNN IP not found in catalog; inspect component.xml and packaging logs."}
create_bd_design bnn_demo
create_bd_cell -type ip -vlnv edu.bnn:user:bnn_ip:1.0 bnn_ip_0
save_bd_design
puts "BNN_DEMO_BLOCK_CREATED: Open the bnn_demo block design. This is an unconnected IP illustration, not a functional integrated system."
