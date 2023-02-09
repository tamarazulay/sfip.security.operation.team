DEBUG = "debug"
Ring0 = ["rom.elf", "rbe.elf", "kernel.elf", "idlm.elf", "dnxmodule.elf", "dnxmod.elf", 'pgrm.elf']
PRE_KERNEL = [x for x in Ring0 if "kernel" not in x]

class ElfCfiCtx(object):

    def __init__(self,name):
        self.name = name

        if DEBUG in self.name.lower() or self.name.lower() in Ring0:
            self.ignored = True
        else:
            self.ignored = False

        self.elf_path = None
        self.dump_path = None
        self.total_number_of_func_with_tag = None
        self.fucntions_tags = list()  # List of tuples: (Function name (str), has tag (bool))

        self.cfi_test_result = None
        self.list_of_ctx_fucn_cfi_inst_ctx_indirec_calls = list() # should be FuncCfiIntrumentationCtx class

        self.tag_test_result = None
        self.func_that_should_have_tag = list()

        self.tag_count_test_result = None

        self.ring_0 = name.lower() in Ring0
        self.pre_kernel = name.lower() in PRE_KERNEL

class FuncCfiIntrumentationCtx(object):
    def __init__(self,functio_name):
        self.__name__ = functio_name
        self.num_of_instrumentation_on_func = None
        self.is_fully_instrumented = None