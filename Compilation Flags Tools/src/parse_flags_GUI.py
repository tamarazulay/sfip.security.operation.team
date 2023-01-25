from tkinter import *
from tkinter import ttk
from tkinter.filedialog import askopenfilename, asksaveasfilename
from tkinter import messagebox, simpledialog

from parse_flags_to_dict import *


def updateTable(fdict):
    tbl_data.delete(*tbl_data.get_children())

    index = 0
    for proj_name, flags_to_files_dict in fdict.items():
        proj_name = proj_name[12:]
        tbl_data.insert(parent='', index='end', iid=proj_name, text='',
                        values=proj_name)
        for ind, (key, value) in enumerate(flags_to_files_dict.items()):
            tbl_data.insert(parent=proj_name, index='end', iid=str(index), text='',
                            values=(ind+1, key, value))
            index += 1

    msg = f'Found {index} files'
    messagebox.showinfo("Info", msg)


def updateTableWithList(flist):
    tbl_data.delete(*tbl_data.get_children())

    index = 0
    for file in flist:
        tbl_data.insert(parent='', index='end', iid=str(index), text='',
                        values=(index+1, file, flist[file]))
        index += 1

    msg = f'Found {index} files'
    messagebox.showinfo("Info", msg)


class ParseGUI:
    def __init__(self):
        self.parser = None
        self.verifier = None


    def open_build_file(self):
        lbl_msg['text'] = ''
        filepath = askopenfilename(
            filetypes=[("build.ninja Files", "*.*")] ##
        )
        if not filepath:
            lbl_msg['text'] = r"Can't load file"
            return

        self.parser = ParseFiles(filepath)
        lbl_msg['text'] = r"File loaded"
        btn_parse['state'] = 'normal'
        btn_open_required_flags['state'] = 'disabled'
        btn_verify['state'] = 'disabled'


    def open_flags_file(self):
        lbl_msg['text'] = ''
        filepath = askopenfilename(
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if not filepath:
            lbl_msg['text'] = r"Can't load file"
            return

        self.verifier = VerifyFlags(filepath, self.parser.files_to_flags_dict)
        lbl_msg['text'] = r"File loaded"

        btn_verify['state'] = 'normal'


    def parse(self):
        flags_dict = self.parser.parse_ninja() ##
        updateTable(flags_dict)

        btn_open_required_flags['state'] = 'normal'
        btn_search['state'] = 'normal'
        btn_verify['state'] = 'disabled'


    def verify(self):
        flags_dict = self.verifier.verify()
        updateTable(flags_dict)


    def search(self):
        s = ''
        try:
            s = simpledialog.askstring("Specific flag finder", "Enter flags with space seperator (Ex. 'werror wshadow')")
            if s is None:
                return
        except:
            return
        files_list = flag_to_files(self.parser.files_to_flags_dict, s.split(' '))
        updateTable(files_list)


gui = ParseGUI()

window = Tk()
window.title("Parse build flags")

window.rowconfigure(0, minsize=800, weight=1)
window.columnconfigure(1, minsize=800, weight=1)

tbl_data = ttk.Treeview(window)

tbl_data['columns'] = ('file_id', 'file_name', 'flags')

tbl_data.column("#0", width=20, stretch=NO)
tbl_data.column("file_id", anchor=CENTER, width=15)
tbl_data.column("file_name", anchor=CENTER, width=80)
tbl_data.column("flags", anchor=CENTER, width=600)

# tbl_data.heading("#0", text="#", anchor=CENTER)
tbl_data.heading("file_id", text="Id", anchor=CENTER)
tbl_data.heading("file_name", text="Filename", anchor=CENTER)
tbl_data.heading("flags", text="Flags", anchor=CENTER)

frm_buttons = Frame(window, relief=RAISED, bd=2)
btn_open_build = Button(frm_buttons, text="Load build", command=gui.open_build_file)
btn_parse = Button(frm_buttons, text="Parse", command=gui.parse, state='disabled')
btn_open_required_flags = Button(frm_buttons, text="Load flags", command=gui.open_flags_file, state='disabled')
btn_verify = Button(frm_buttons, text="Verify", command=gui.verify, state='disabled')
btn_search = Button(frm_buttons, text="Search", command=gui.search, state='disabled')
lbl_msg = Label(frm_buttons, text='')


btn_open_build.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
btn_parse.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
btn_open_required_flags.grid(row=2, column=0, sticky="ew", padx=5, pady=5)
btn_verify.grid(row=3, column=0, sticky="ew", padx=5, pady=5)
lbl_msg.grid(row=5, column=0, sticky="ew")
# ent_flags.grid(row=6, column=0, sticky="ew")
btn_search.grid(row=6, column=0, sticky="ew", padx=5, pady=5)

frm_buttons.grid(row=0, column=0, sticky="ns")

tbl_data.grid(row=0, column=1, sticky="nsew")

tree_scrolly = Scrollbar(window, orient=VERTICAL, command=tbl_data.yview)
tree_scrolly.grid(row=0, column=2, sticky='ns')
tbl_data.config(yscrollcommand=tree_scrolly.set)

window.mainloop()
