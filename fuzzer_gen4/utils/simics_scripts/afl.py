import cli
import random 

control_flow_instructions = ["ja", "jae", "jb", "jbe", "jc", "jcxz", "jecxz","jrcxz", "je", "jg", "jge", "jl", "jle", "jna", "jnae", "jnb", "jnbe","jnc", "jne", "jng", "jnge", "jnl", "jnle", "jno", "jnp", "jns", "jnz", "jo", "jp", "jpe", "jpo","js", "jz"]
call_instructions = ['call', 'callf']
jmp_instructions = ['jmp']
# ret_instructions =['ret']
# loop_instructions=['loop', 'loopnz', 'loopz','loope','loopne']


def is_control_flow_inst(instruction):
    for control_flow_inst in control_flow_instructions:
        if control_flow_inst in instruction.lower():
            return True
    return False


def is_call_inst(instruction):
    for call_inst in call_instructions:
        if call_inst in instruction.lower():
            return True
    return False


def is_jmp_inst(instruction,bytes_instr):
    for jmp_inst in jmp_instructions:
        if jmp_inst in instruction.lower() and bytes_instr[0]==0xff:
            return True
    return False


def afl_init():
    global prev
    global afl_bitmap
    prev=0
    afl_bitmap = bytearray(b'\x00'*65536)


def afl_start(cpu):
    global id
    id = cpu.iface.cpu_instrumentation_subscribe.register_cached_instruction_cb(None,cached_instruction,None)
    afl_init()


def check_instruction(current_pc):
    global prev
    global afl_bitmap
    random.seed(current_pc)
    current = random.randint(0, 65536)
    index=(current^(prev**2))%65536
    afl_bitmap[index]=min(afl_bitmap[index]+1,255)
    prev= current


def afl_end(file_name,cpu):
    global id
    cpu.iface.cpu_instrumentation_subscribe.remove_callback(id)
    get_feedback(file_name)


def get_feedback(file_name):    
    global afl_bitmap
    with open(file_name,"wb") as f:
        f.write(afl_bitmap)
    afl_init()


def cached_instruction(obj, cpu, ci_handle, iq_handle, data):
    executed_pc = cpu.iface.cpu_instruction_query.logical_address(iq_handle)
    bytes_instr = cpu.iface.cpu_instruction_query.get_instruction_bytes(iq_handle)
    last_run_instruction = SIM_disassemble_address(cpu, executed_pc, 1, 0)[1]
    if is_control_flow_inst(last_run_instruction) or is_call_inst(last_run_instruction)or is_jmp_inst(last_run_instruction,bytes_instr):
        cpu.iface.cpu_cached_instruction.register_instruction_after_cb(ci_handle, post_command, executed_pc, None)


def post_command(a, cpu, instruction_handle, d):
    current_pc = cpu.eip
    check_instruction(current_pc)


cli.new_command("afl_start", afl_start, args=[cli.arg(cli.obj_t('processor'),"cpu_name")],doc="""Start afl coverage collection""")
cli.new_command("afl_end", afl_end, args=[cli.arg(cli.str_t, "file_name"),cli.arg(cli.obj_t('processor'),"cpu_name")],doc="""end afl coverage collection""")
