
from .monitor import Monitor
from .utility import MyRandom, Argument, FlowToFuzz
from .log_wrapper import *
import gdb  #assuming runner.py will call gdb

class GdbValue:
    def __init__(self,name, result, gdb_value, size, type, code_type, address, parents= None, parents_gdb_values = None):
        self.name = name
        self.result = result
        self.gdb_value = gdb_value
        self.size = size
        self.type = type
        self.code_type = code_type
        self.address = address
        self.parent_names = [] if parents is None else parents # list of parents name
        self.parents_gdb_values = parents_gdb_values # list of parents gdb values


class GdbHandler:
    def __init__(self, fw_breakpoint = ""):
        self.current_flow_to_fuzz = ""
        self.breakpoint_dict = {}
        self.is_breakpoint_hit = False
        self.is_the_first_boot = True
        self.is_stop_event = False
        self.rng = MyRandom().rng
        self.args_list = []
        self.RESULT_INIT_VALUE = -1
        self.fw_breakpoint = fw_breakpoint
        self.current_event = None

    def breakpoint_handler_in_con(self,event):
        if isinstance(event, gdb.continueevent):
            add_info_message("[GdbHandler] Continue Event")

    def gdb_set_breakpoint(self, func_list, temporary_bk=True):
        try:
            add_info_message(f'[GdbHandler] Now setting breakpoint in {func_list},\
                                is_temp={temporary_bk}')
            for func_name in func_list:
                index = 1
                for func_name in func_list:
                    gdb.Breakpoint(func_name,temporary=temporary_bk)
                    self.breakpoint_dict.update({func_name:index})
                    index = index + 1
        except Exception as e:
            add_error_message(f'[GdbHandler] Exception in gdb set breakpoint\n{e}')

    def get_size(self, s):
        x = gdb.parse_and_eval(s)
        add_info_message(f'[GdbHandler] Size: {x}')

    def connect_debugger_using_gdb(self, efw_elf, hostname = 'localhost', port = '1235'):
        is_connected = False
        while not is_connected:
            try:
                gdb.execute(f"file {efw_elf}")
                gdb.execute(f"target remote {hostname}:{port}")
                is_connected = True
            except Exception as err:
                add_exception_message(f'[GdbHandler] Cannot create connection with \
                                        {hostname}:{port}\n{err}')
        add_info_message('[GdbHandler] Connection Created Successfully')
        
            
    def gdb_change_function_parameters(self, arg):
        try:
            add_info_message(f'[GdbHandler] Now Changing: {arg.name}')
            data = arg.value_data_list[0]   #{'value': None, 'size': 0, 'address': <gdb.Value object at 0x7f97d398f730>}  
            arg_type = gdb.lookup_type(str(arg.type))
            addr = data["address"].cast(arg_type.pointer())
            addr_str = str(addr).split(' ')[0]
            
            if isinstance(data.get("value"), int) : #   i.e. chaning int value
                val = data.get("value")
                gdb.execute (f'set *(({arg_type} *) {addr_str}) = {val}')
            else:
                for i in range(0,data.get('size')):
                    
                    val = data.get("value")[i]
                    gdb.execute (f'set *(({arg_type} *) {addr_str}) = {val}')
                    addr = addr + 1
                    addr_str = str(addr).split(' ')[0]
                                   
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_change_functoin_parameters function\n{e}')
            raise Exception(e)

    def gdb_get_data_for_variables(self, dynamic_field_name, gdb_value_list): #gdb_value_list = list of GdbValue
        try:
            size_of_entries = 1
            var = None
            list_of_gdb_complex_data_code = [gdb.TYPE_CODE_PTR,
                                             gdb.TYPE_CODE_STRUCT,
                                             gdb.TYPE_CODE_ARRAY,
                                             gdb.TYPE_CODE_UNION]
            if gdb_value_list is None:
                return None
      
            for item in gdb_value_list:
                # recursive end condition
                if item.type.code not in list_of_gdb_complex_data_code:   #primitve object
                    values =[]
                    if item.result == self.RESULT_INIT_VALUE:
                        val = int(item.gdb_value)
                    else:
                        val = item.result#int(item.result)

                    value_dict = {"value": val,
                                  "size": item.size,
                                  "address": item.address}
                    values.append(value_dict)
                    var = Argument(item.name, item.type,values)
                    self.args_list.append(var)

                if item.type.code == gdb.TYPE_CODE_PTR:
                    self.gdb_handle_parse_pointer(item)

                if item.type.code == gdb.TYPE_CODE_STRUCT:
                    values, size_of_entries = self.gdb_handle_parse_struct(item,dynamic_field_name=dynamic_field_name)
                    self.gdb_get_data_for_variables(dynamic_field_name=dynamic_field_name,
                                                    gdb_value_list=values)

                if item.type.code == gdb.TYPE_CODE_UNION:
                    values = self.gdb_handle_parse_union(item)
                    self.gdb_get_data_for_variables(dynamic_field_name=dynamic_field_name,
                                                    gdb_value_list=values)

                if item.type.code == gdb.TYPE_CODE_ARRAY:
                    values = self.gdb_handle_parse_array(item, size_of_entries)
                    self.gdb_get_data_for_variables(dynamic_field_name=dynamic_field_name,
                                                    gdb_value_list=values)

        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_get_data_for_variables function\n{e}')

    def gdb_get_function_parameters_data(self, dynamic_field_name , fuzz_varriable, is_fuzz_parameters):
        try:
            add_info_message(f'[GdbHandler] gdb_get_function_parameters_data')
            if len(self.args_list) > 0:
                self.args_list = []
            get_variables_list = self.get_variables_list(fuzz_varriable, is_fuzz_parameters)
            self.gdb_get_data_for_variables(dynamic_field_name, get_variables_list)
            for item in self.args_list:
                add_info_message(f'[GdbHandler] gdb_get_function_parameters_data \
                                    {item.value_data_list} ---- {item.type}  ---- {item.name}')
            if self.args_list is not None:
                return self.args_list
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_get_function_parameters_data function\n{e}')

    #TODO: need to figure out how to get the name : arr = gdb.parse_and_eval(f"{obj_name}.{arr_name}").dereference() 
    def gdb_handle_parse_array(self, gdb_value, size_of_entries = 1):
        try:
            values = []
            unsigned_char_ptr = gdb.lookup_type('unsigned char')

            g = gdb_value.gdb_value.dereference() # inside of the array
            # todo: understand if its array of structs or arrays of uint 
            array_derefernce_code_type = gdb_value.gdb_value.dereference().type.code #this means enter inside and know which kind of type we handle here!!!! 
            if array_derefernce_code_type == gdb.TYPE_CODE_STRUCT:
                for i in range(0, size_of_entries):
                    all_parents_names = gdb_value.parent_names.copy()
                    all_parents_names[-1] = all_parents_names[-1] + f'[{i}]'
                    current_val = GdbValue(
                            name= g.type.name, 
                            result=0, 
                            gdb_value=g,
                            size = g.type.sizeof,
                            type=g.type,
                            code_type=g.type.code,
                            address=g.address,
                            parents=all_parents_names)
                    values.append(current_val)
                    g = g.address.__add__(1).dereference()
                return values
            else: 
                
                val = gdb_value.gdb_value
            
            addr = val.dereference().address.cast(unsigned_char_ptr.pointer())
            sub_values_list = []

            if val.type.code == gdb.TYPE_CODE_ARRAY:
                for j in range(0, val.type.sizeof): #for on the size of item (4 for example ) too get the value byte by byte
                    sub_values_list.append((int((addr + j).dereference().cast(unsigned_char_ptr))))
                
                current_val = GdbValue(
                    name=gdb_value.name, 
                    result=sub_values_list,#int.from_bytes(bytes(sub_values_list),"little"), 
                    gdb_value=addr,
                    size = val.type.sizeof,
                    type=addr.dereference().type,
                    code_type=addr.dereference().type.code,#gdb.TYPE_CODE_TYPEDEF,
                    address=addr,
                    parents=gdb_value.name)  #the name is not good
                
                values.append(current_val)
                
            return values
            
        except Exception as e: 
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_handle_parse_array function\n{e}')

    def gdb_handle_parse_pointer(self, item):
        try:
            if "void" not in str(item.type):
                item.parent_names.append(item.name) # need to check
                item.gdb_value = item.gdb_value.dereference()
                item.address = item.gdb_value.address
                item.type = item.gdb_value.type
                item.size = item.type.sizeof
                item.code_type = item.type.code
                
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_handle_parse_pointer function\n{e}')

    def gdb_handle_parse_union(self, item): # the item is most likley to be struct becuase we couldnt fetch the union from it so we are doing it in this functions
        try:
            add_info_message(f'[GdbHandler] Now checking item has union inside it, becuase the union is inside struct')
            values = []
            union_list = []
            if item.gdb_value.type.code == gdb.TYPE_CODE_STRUCT:
                for field in item.gdb_value.type.fields():
                    if field.type.code == gdb.TYPE_CODE_UNION:
                        union_list.append(field)
            elif item.gdb_value.type.code == gdb.TYPE_CODE_UNION:
                union_list.append(item.gdb_value)  

            for union in union_list:
                for field in union.type.fields():
                    subfield_gdb_value = self.get_gdb_value_by_hierarchy(item, field)
                    
                    if subfield_gdb_value is None:
                        add_exception_message(f'[GdbHandler] gdb_handle_parse_union subfield_gdb_value is None')
                    
                    lst = item.parent_names.copy()
                    if field.name is not None:
                        lst.append(field.name)
                    # the problem is type != gdb_value need to see how we get he specidic data == unoin in this case

                    gdb_value = GdbValue(
                        name=field.type.name,
                        result=self.RESULT_INIT_VALUE,
                        gdb_value=subfield_gdb_value,
                        size=field.type.sizeof,
                        type=field.type,
                        code_type=field.type.code,
                        address=subfield_gdb_value.address,
                        parents=lst)
                    values.append(gdb_value)
            
            return values
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_handle_parse_union function\n{e}')

    def gdb_handle_parse_struct(self, item_data, dynamic_field_name):
        try:
            unsigned_char_ptr = gdb.lookup_type('unsigned char')
            size_of_entries = 0
            base_addr_deref = item_data.gdb_value.address.cast(unsigned_char_ptr.pointer())
            values = []
            location = 0
            
            for subfield in item_data.gdb_value.type.fields():
                if str(subfield) != 'None':
                    location = int(subfield.bitpos / 8) # 8bits = 1 Byte 
                    sub_values_list = []
                    sub_field_address = base_addr_deref + location
                    for i in range(0, subfield.type.sizeof):
                        sub_values_list.append(int((sub_field_address + i).dereference().cast(unsigned_char_ptr)))
                    
                    subfield_gdb_values_lists = self.get_gdb_value_by_hierarchy(item_data, subfield)
                    for dict in subfield_gdb_values_lists:
                        parent_names_lst = item_data.parent_names.copy()
                        parent_names_lst.append(dict.get('name'))
                        # the problem is type != gdb_value need to see how we get he specidic data == unoin in this case
                        gdb_value = GdbValue(
                            name=dict.get('name'),
                            result=(int.from_bytes(bytes(sub_values_list), "little")),
                            gdb_value=dict.get('gdb_value'),
                            size=dict.get('gdb_value').type.sizeof,
                            type=dict.get('gdb_value').type,
                            code_type=dict.get('gdb_value').type.code,
                            address=dict.get('gdb_value').address,
                            parents=parent_names_lst)
                        values.append(gdb_value)
                        
                        if subfield.name == dynamic_field_name:
                            size_of_entries = (int.from_bytes(bytes(sub_values_list), "little"))

            return values, size_of_entries
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_handle_parse_struct function\n{e}')

    # TODO the recursion seems weird
    def get_gdb_value_with_no_name(self, gdb_value, current_symbol, all_parents_names, gdb_val_to_name_dicts = []):
        try:
            if current_symbol.type.code == gdb.TYPE_CODE_STRUCT or current_symbol.type.code == gdb.TYPE_CODE_UNION:
                for item in current_symbol.type.fields():
                    if item.name is not None:
                        gdb_val = gdb.parse_and_eval(f'{all_parents_names}.{item.name}')
                        val = {'gdb_value': gdb_val,
                                'name': item.name}
                        gdb_val_to_name_dicts.append(val)
                        # print(dict)
                        #what to do here
                    else:
                        self.get_gdb_value_with_no_name(gdb_value, item, all_parents_names, gdb_val_to_name_dicts)

            
            
            return gdb_val_to_name_dicts
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    get_gdb_value_with_no_name function\n{e}')
    
    def get_gdb_value_by_hierarchy(self, gdb_value, current_symbol):    
        try:   
            values_lists = []
            all_parents_names = '.'.join(gdb_value.parent_names)
            #print(f'the full name is : {all_parents_names}')
            
            #print(f'gdb_value.gdb_value == {gdb_value.gdb_value}' )
            if current_symbol.name is None:     #need to enter its children and skip this current name
                #print(f'in no name')
                values_lists = self.get_gdb_value_with_no_name(gdb_value, current_symbol, all_parents_names, []) # return list of gdb.Value after parse and eval if successes
                
            elif len(gdb_value.parent_names) > 0: 
                #print(f'in name')
                gdb_val = gdb.parse_and_eval(f'{all_parents_names}.{current_symbol.name}')
                # if current_symbol.name == 'offset':
                #     gdb_val_2 = gdb.parse_and_eval(f'cpd.entries[1].{current_symbol.name}')
                #     print(f'the val is {gdb_val_2}')
                val = {'gdb_value': gdb_val,
                        'name': current_symbol.name}
                values_lists.append(val)
            
            #for i in values_lists:
                #print(f'the i is {i}')
            return values_lists
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    get_gdb_value_by_hierarchy function\n{e}')
    
    def get_variables_list(self, fuzz_variable, is_fuzz_parameters):
        item_to_fuzz_list = []
        if is_fuzz_parameters:
            item_to_fuzz_list = (self.gdb_get_function_parameters())
        if fuzz_variable != '':
            item_to_fuzz_list.append(self.gdb_get_variable(fuzz_variable))
        return item_to_fuzz_list
                        
    def gdb_get_variable(self, fuzz_varriable):
        try:  
            variable_value = gdb.parse_and_eval(fuzz_varriable)
            if variable_value:
                var = GdbValue(
                    name=fuzz_varriable,
                    result=self.RESULT_INIT_VALUE,
                    gdb_value=variable_value,
                    type=variable_value.type,
                    size=variable_value.type.sizeof,
                    code_type=variable_value.type.code,
                    address=variable_value.address)
                return var
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_get_variable function\n{e}')

    def gdb_get_function_parameters(self):
        try:
            frame = gdb.selected_frame()
            block = frame.block()
            parameter_list = []
            for symbol in block:
                if symbol.is_argument:
                    variable = frame.read_var(symbol)
                    var = GdbValue(
                        name=symbol.name,
                        result=self.RESULT_INIT_VALUE,
                        gdb_value=variable,
                        type=symbol.type,
                        size=symbol.type.sizeof,
                        code_type=symbol.type.code,
                        address=variable.address)
                    parameter_list.append(var)
            return parameter_list
        except Exception as e:
            add_exception_message(f'[GdbHandler] There has been an error in \
                                    gdb_get_function_parameters function\n{e}')
    
    def gdb_execute(self, cmd):
        add_info_message(f'[GdbHandler] gdb_execute: {cmd}')
        try:
            gdb.execute(cmd)
        except Exception as e:
            add_exception_message(f'[GdbHandler] Error in execute\n{e}')
            raise Exception(e)

