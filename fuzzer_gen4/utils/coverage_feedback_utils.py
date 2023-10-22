
from .simics_handler import *
from .log_wrapper import *

class Coverage_feedback_utils(object):
    def __init__(self) -> None:
       
        self.simics_handler = SimicsHandler()
        self.magic="ILoveCoffee"
        self.bitmap_size= 0x10000
        self.all_memory_space=0x400000
        self.is_coverage_initialized = False


    def __find_bitmap_address(self):

        """ searching the magic to identify the bitmap address """      
        
        index =-1
        with open("../../simics_logs/dump_all_memory","rb") as f:
            index=f.read().index(self.magic.encode())
        self.bitmap_address=index+len(self.magic)
        add_info_message("[Feedback initiation] Bitmap address is: "+hex(self.bitmap_address))
         

    def __zero_bitmap(self):
        
        """
        to zero the bitmap memory space: 
        first dump all memory space, 
        zero the bitmap memory space of the dumped memory 
        load the memory back 
        """
        self.simics_handler.simics_dump_memory(0,self.all_memory_space,"memory_state_old")
        with open("../../simics_logs/memory_state_old","rb") as old_f:
            with open("../../simics_logs/memory_state_new","wb") as new_f:
                old_f.seek(0)
                new_f.write(old_f.read(self.bitmap_address))
                new_f.write(b"\x00"*self.bitmap_size)
                old_f.seek(self.bitmap_address+self.bitmap_size)
                new_f.write(old_f.read(self.all_memory_space-self.bitmap_address-self.bitmap_size))
        
        self.simics_handler.simics_load_memory(0, "memory_state_new")


    def __feedback_initiation(self):

        """ dump all memory and extract the phyisical address of the bitmap by searching the magic """

        add_info_message("[Feedback initiation]")
        self.simics_handler.simics_dump_memory(0, self.all_memory_space,"dump_all_memory")
        self.__find_bitmap_address()        
        self.is_coverage_initialized = True

    def get_feedback(self):

        """ dump the bitmap memory """
        add_info_message("[coverage_feedback_utils] Trying to get feedback")
        self.simics_handler.stop_simics() 
        
        if not self.is_coverage_initialized:
            self.__feedback_initiation() 

        
        self.simics_handler.simics_dump_memory(self.bitmap_address,self.bitmap_size,"dump_bitmap")        
        with open("../../simics_logs/dump_bitmap", "rb") as f:
            bitmap= f.read()

        self.__zero_bitmap()
        self.simics_handler.continue_simics()
        add_info_message("[coverage_feedback_utils] Get bitmap feedback completed")
        return bitmap    
            


            
                 