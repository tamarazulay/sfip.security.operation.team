import re
from ctypes import sizeof
from pathlib import Path
from utils.config_parser import feature
from utils.utility import BpdtHeader, BpdtEntry, CpdHeader, CpdEntry


def parse_spi_image_map(map_file):
    # Define a path to the text file (replace 'path/to/yourfile.txt' with the actual path)
    file_path = map_file#'path/to/yourfile.txt'

    # Initialize an empty list to store the parsed sections
    # Dictionary to hold all area data
    area_dicts = {}

    # Open and read the file
    with open(file_path, 'r') as file:
        # Iterate through each line in the file
        for line in file:
            # Use regular expression to match the line pattern
            match = re.match(r'^([0-9A-F]{8})\s+([0-9A-F]{8})\s+([0-9A-F]{8})\s+(.+)$', line)
            if match:
                # Extract data using regex groups
                start, end, length, name = match.groups()
                # Collapse multiple spaces in name and strip trailing whitespace
                name = re.sub(r'\s{2,}', ' ', name).strip()

                # Use name as the key, create a new dictionary for each unique name
                # Note: Subareas and their parents have the same name, adjust logic here if needed!
                if name not in area_dicts:
                    area_dicts[name] = []

                # Append data dictionary to the list under the correct name
                area_dicts[name].append({
                    'Start': start,
                    'End': end,
                    'Length': length
                })

    return area_dicts

def get_max_len(map_data , key, start):
    temp = list(map_data) 
    try: 
        map_value = map_data.get(temp[temp.index(key) + 1],[])[0] 
        next_address_start = int(map_value['Start'], 16)
        res = next_address_start - start
    except (ValueError, IndexError): 
        res = None
    if(res is None or res > int(map_value['Length'],16)):
        res = int(map_value['Length'],16)
    return res

def get_image_layout_info(map_data, spi_image_path):
    layout_table = map_data.get("OSSE Layout Table", [])[0]
    layout_table_copy = map_data.get("OSSE Layout Table copy", [])[0]
    layout_table_len = get_max_len(map_data= map_data, key = "OSSE Layout Table", start=int(layout_table['Start'], 16)) or layout_table['Length']
   
    
    # Read data_size from spi_image.bin at offset1
    with open(spi_image_path, 'rb') as spi_image:
        spi_image.seek(int(layout_table['Start'], 16))
        data_size_bytes = spi_image.read(2)
        data_size = int.from_bytes(data_size_bytes, byteorder='little')
    
    return {
        "name": "image_layout",
        "offset1": int(layout_table['Start'], 16),
        "offset2": int(layout_table_copy['Start'], 16),
        "data_size": data_size,
        "max_length": layout_table_len
    }

def get_osse_bpdt_info(map_data, spi_image_path):
    bpdt_max_len = get_max_len(map_data= map_data, key = "OSSE Boot Partition 1", start=int(map_data['OSSE Boot Partition 1'][0]['Start'], 16)) or int(map_data['OSSE Boot Partition 1'][0]['Length'], 16)

    res = {
        "name": "bpdt",
        "offset1": int(map_data['OSSE Boot Partition 1'][0]['Start'], 16),
        "offset2": int(map_data['OSSE Boot Partition 2'][0]['Start'], 16),
        "max_length": bpdt_max_len
    }
    res["data_size"] = parse_osse_bpdt(spi_image_path, res['offset1'])
    return res

def get_cpd_mfst_info(map_data, spi_image_path, fullname, shortname):
    NAME_IN_MAP = fullname
    max_len = get_max_len(map_data= map_data, key = NAME_IN_MAP, start=int(map_data[NAME_IN_MAP][0]['Start'], 16)) or int(map_data[NAME_IN_MAP][0]['Length'], 16)

    res_cpd = {
        "name": "cpd",
        "offset1": int(map_data[NAME_IN_MAP][0]['Start'], 16),
        "offset2": int(map_data[NAME_IN_MAP][1]['Start'], 16),
        "max_length": max_len
    }

    parsed_cpd = parse_cpd(spi_image_path, res_cpd['offset1'], shortname)
    
    res_cpd['data_size'] = parsed_cpd['cpd_size']
    
    res_mfst = {
        "name": "mfst",
        "offset1": res_cpd['offset1'] + parsed_cpd['mfst_offset'],
        "offset2": res_cpd['offset2'] + parsed_cpd['mfst_offset'],
        "data_size": parsed_cpd['mfst_size'],
        "max_length": max_len - parsed_cpd['mfst_offset']
    }
    
    return res_cpd, res_mfst

def parse_osse_bpdt(spi_image_path, bpdt_offset):
    with open(spi_image_path, 'rb+') as img:
        img.seek(bpdt_offset)
        bpdt_header = BpdtHeader()
        img.readinto(bpdt_header)

    return sizeof(BpdtHeader) + bpdt_header.descriptor_count * sizeof(BpdtEntry)

def parse_cpd(spi_image_path, cpd_offset, feature_name):
    with open(spi_image_path, 'rb+') as img:
        img.seek(cpd_offset)
        cpd_header = CpdHeader()
        cpd_entries = []
        
        img.readinto(cpd_header)

        for _ in range(cpd_header.num_of_entries):
            cpd_entry = CpdEntry()
            img.readinto(cpd_entry)
            cpd_entries.append(cpd_entry)

        cpd_size = sizeof(CpdHeader) + cpd_header.num_of_entries * sizeof(CpdEntry)
        for entry in cpd_entries:
            name = bytes(entry.name).decode('ascii').strip('\x00')
            name_to_search = f'{feature_name}.man'
            
            if name == name_to_search:
                mfst_offset = entry.offset
                mfst_size = entry.length
                break

    return {
        'cpd_size': cpd_size,
        'mfst_offset': mfst_offset,
        'mfst_size': mfst_size
    }

def get_all_osse_info(build_path):
    build_path = Path(build_path)
    spi_image = build_path / 'SPI_image.bin'
    spi_map =   build_path / 'SPI_image.map'

    map = parse_spi_image_map(spi_map)
    
    layout_ptr = get_image_layout_info(map, spi_image)
    bpdt = get_osse_bpdt_info(map, spi_image)
    ossr_cpd, ossr_mfst = get_cpd_mfst_info(map, spi_image, fullname='OSSE Soft ROM',       shortname='OSSR')
    oskm_cpd, oskm_mfst = get_cpd_mfst_info(map, spi_image, fullname='OSSE Key Manifest',   shortname='OSKM')
    osrt_cpd, osrt_mfst = get_cpd_mfst_info(map, spi_image, fullname='OSSE Runtime',        shortname='OSRT')
    
    return {
        feature.layout_pointer: layout_ptr,
        feature.osse_bpdt:      bpdt,
        feature.ossr_cpd:       ossr_cpd,
        feature.ossr_mfst:      ossr_mfst,
        feature.oskm_cpd:       oskm_cpd,
        feature.oskm_mfst:      oskm_mfst,
        feature.osrt_cpd:       osrt_cpd,
        feature.osrt_mfst:      osrt_mfst,
    }
