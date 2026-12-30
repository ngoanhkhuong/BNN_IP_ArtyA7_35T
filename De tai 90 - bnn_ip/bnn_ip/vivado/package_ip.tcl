# Run in a NEW Vivado instance, or batch mode. Never use the current board project.
set here [file dirname [file normalize [info script]]]
set out [file normalize [file join $here .. ip_output]]
set repo [file join $out repo]
set ipdir [file join $repo bnn_ip_1_0]
if {[llength [get_projects -quiet]] != 0} {
    error "Close the existing project (or open a new Vivado instance) before packaging."
}
if {[file exists $out]} {
    error "ip_output already exists. Rename it to keep the old output, then rerun."
}
file mkdir $out
create_project bnn_pack [file join $out pack_project] -part xc7a35ticsg324-1L
set_property target_language Verilog [current_project]
add_files -norecurse [list [file join $here ip_src bnn_ip.v] [file join $here ip_src bnn_core.v] [file join $here ip_src popcount64.v]]
set_property top bnn_ip [current_fileset]
update_compile_order -fileset sources_1
ipx::package_project -root_dir $ipdir -vendor edu.bnn -library user -taxonomy /UserIP -import_files -set_current true
set core [ipx::current_core]
set_property name bnn_ip $core
set_property version 1.0 $core
set_property display_name {BNN 64-32-10 AXI4-Lite} $core
set_property description {Binary neural network 64-32-10 for handwritten digit recognition with 32-bit AXI4-Lite interface} $core
set_property supported_families {artix7 Production} $core
set axi [ipx::get_bus_interfaces -quiet S_AXI -of_objects $core]
if {[llength $axi] == 0} {
    set axi [ipx::add_bus_interface S_AXI $core]
    set_property abstraction_type_vlnv xilinx.com:interface:aximm_rtl:1.0 $axi
    set_property bus_type_vlnv xilinx.com:interface:aximm:1.0 $axi
    set_property interface_mode slave $axi
    foreach sig {AWADDR AWPROT AWVALID AWREADY WDATA WSTRB WVALID WREADY BRESP BVALID BREADY ARADDR ARPROT ARVALID ARREADY RDATA RRESP RVALID RREADY} {
        set map [ipx::add_port_map $sig $axi]
        set_property physical_name s_axi_[string tolower $sig] $map
    }
}
set_property interface_mode slave $axi
set protocol [ipx::get_bus_parameters -quiet PROTOCOL -of_objects $axi]
if {[llength $protocol] == 0} {set protocol [ipx::add_bus_parameter PROTOCOL $axi]}
set_property value AXI4LITE $protocol
foreach {port type} {s_axi_aclk clock s_axi_aresetn reset irq interrupt} {
    if {[llength [ipx::get_bus_interfaces -quiet $port -of_objects $core]] == 0} {
        ipx::infer_bus_interface $port xilinx.com:signal:${type}_rtl:1.0 $core
    }
}
ipx::associate_bus_interfaces -busif S_AXI -clock s_axi_aclk $core
ipx::associate_bus_interfaces -clock s_axi_aclk -reset s_axi_aresetn $core
set reset [ipx::get_bus_interfaces s_axi_aresetn -of_objects $core]
set param [ipx::get_bus_parameters -quiet POLARITY -of_objects $reset]
if {[llength $param] == 0} {set param [ipx::add_bus_parameter POLARITY $reset]}
set_property value ACTIVE_LOW $param
# Existing automatically generated map, or create a 32-byte register window.
set mmname [get_property slave_memory_map_ref $axi]
if {$mmname eq ""} {set mmname S_AXI}
set mm [ipx::get_memory_maps -quiet $mmname -of_objects $core]
if {[llength $mm] == 0} {set mm [ipx::add_memory_map $mmname $core]}
set_property slave_memory_map_ref $mmname $axi
set blocks [ipx::get_address_blocks -of_objects $mm]
if {[llength $blocks] == 0} {set blocks [ipx::add_address_block Reg $mm]}
set block [lindex $blocks 0]
set_property base_address 0 $block
set_property range 32 $block
set_property width 32 $block
set_property usage register $block
set_property core_revision 2 $core
ipx::create_xgui_files $core
ipx::update_checksums $core
ipx::check_integrity $core
ipx::save_core $core
if {![file exists [file join $ipdir component.xml]]} {error "component.xml not generated"}
puts "BNN_PACKAGE_CREATED: [file join $ipdir component.xml]"
puts "Review IP Packager warnings/errors before using the IP. Repo: $repo"
