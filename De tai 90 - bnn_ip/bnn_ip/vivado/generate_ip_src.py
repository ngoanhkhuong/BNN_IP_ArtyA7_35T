from pathlib import Path
import re
root=Path(__file__).resolve().parents[2]
p=root/'bnn_ip'; v=p/'vivado'; pkg=v/'ip_src'; pkg.mkdir(exist_ok=True)
# Build a portable packaged copy with the same ROM words, no external .mem lookup.
def generate():
    rtl=p/'rtl'
    core=(rtl/'bnn_core.v').read_text()
    core=re.sub(r'module bnn_core #\(.*?\)\(', 'module bnn_core (',core,count=1,flags=re.S)
    names=[('w1','rom_w1',64,32),('th','rom_th',7,32),('w2','rom_w2',32,10),('b2','rom_b2',8,10)]
    assignments=[]
    for name,rom,bits,num in names:
        vals=(p/'mem'/f'{name}.mem').read_text().split()
        assert len(vals)==num and all(0<=int(x,16)<2**bits for x in vals)
        for i,x in enumerate(vals): assignments.append(f"        {rom}[{i}] = {bits}'h{x};")
    core=re.sub(r'    initial begin\n        \$readmemh.*?\n    end','    // ROM image copied from original mem/ files.\n    initial begin\n'+'\n'.join(assignments)+'\n    end',core,count=1,flags=re.S)
    assert '$readmemh' not in core and len(assignments)==84
    (pkg/'bnn_core.v').write_text(core)
    ip=(rtl/'bnn_ip.v').read_text()
    ip=re.sub(r'module bnn_ip #\(.*?\)\(', 'module bnn_ip (',ip,count=1,flags=re.S)
    ip=re.sub(r'bnn_core #\(.*?\) u_core', 'bnn_core u_core',ip,count=1)
    def annotate(m):
        line=m.group(0); port=m.group(1)
        if port=='s_axi_aclk':
            attr='(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 s_axi_aclk CLK", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axi_aclk, ASSOCIATED_BUSIF S_AXI, ASSOCIATED_RESET s_axi_aresetn, FREQ_HZ 100000000" *)'
        elif port=='s_axi_aresetn':
            attr='(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 s_axi_aresetn RST", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axi_aresetn, POLARITY ACTIVE_LOW" *)'
        elif port=='irq':
            attr='(* X_INTERFACE_INFO = "xilinx.com:signal:interrupt:1.0 irq INTERRUPT", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME irq, SENSITIVITY LEVEL_HIGH" *)'
        else:
            suffix=port.removeprefix('s_axi_').upper()
            attr=f'(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI {suffix}" *)'
            if suffix=='AWADDR': attr='(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI AWADDR", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S_AXI, PROTOCOL AXI4LITE, DATA_WIDTH 32, ADDR_WIDTH 5" *)'
        return '    '+attr+'\n'+line
    ip,n=re.subn(r'^    (?:input|output)\s+.*?\b(s_axi_\w+|irq)\s*,?$',annotate,ip,flags=re.M)
    assert n==22, n
    (pkg/'bnn_ip.v').write_text(ip)
    (pkg/'popcount64.v').write_bytes((rtl/'popcount64.v').read_bytes())
generate()
