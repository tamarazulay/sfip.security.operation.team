import time

def compute_afl_bitmap_address(cpu, elf):
    debugger = simics.SIM_get_debugger()
    err_r, file_desc = debugger.iface.debug_symbol_file.open_symbol_file(elf, 0, False)

    for global_variable in debugger.iface.debug_symbol.list_global_variables(file_desc)[1]:
        if global_variable['symbol']=='_afl_bitmap_start':
            _afl_bitmap_start_address = global_variable['address']

    for global_variable in debugger.iface.debug_symbol.list_global_variables(file_desc)[1]:
        if global_variable['symbol']=='_afl_bitmap_end':
            _afl_bitmap_end_address=global_variable['address']

    global _afl_bitmap_start_address_physical
    global _afl_bitmap_end_address_physical
    global afl_bitmapt_len

    _afl_bitmap_start_address_physical=cpu.iface.x86.linear_to_physical(Sim_DI_Data,_afl_bitmap_start_address)
    _afl_bitmap_end_address_physical=cpu.iface.x86.linear_to_physical(Sim_DI_Data,_afl_bitmap_end_address)
    afl_bitmapt_len=_afl_bitmap_end_address-_afl_bitmap_start_address

#compute_afl_bitmap_address(conf.esesbx.ese.processor0.core[0][0],'/workspace/core/build/efw.elf')
def zero_bitmap(mem):
    global afl_bitmapt_len
    global _afl_bitmap_start_address_physical
    start_zero_address=_afl_bitmap_start_address_physical
    print(afl_bitmapt_len//1024)
    if (afl_bitmapt_len%1024) ==0:
        for  i in range(afl_bitmapt_len//1024):
            mem.cli_cmds.write(address=start_zero_address,value=0,size=1024)
            start_zero_address+=1024

#get_covergae(conf.esesbx.ese.processor0.mem[0][0], 'afl_coverage.bin18')
def get_covergae(mem, coverage_file):
    global _afl_bitmap_start_address_physical
    global afl_bitmapt_len
    mem.cli_cmds.save_file(filename=coverage_file ,start=_afl_bitmap_start_address_physical, length=afl_bitmapt_len)
    zero_bitmap(mem)
