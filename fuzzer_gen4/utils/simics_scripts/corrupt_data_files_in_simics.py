
def corrupt_data_file(src, dst):
    with open(src, "rb") as src_file:
        with open(dst, "r+b") as dst_file:
            dst_file.write(src_file.read())
