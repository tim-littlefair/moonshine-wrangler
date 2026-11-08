#! python3

import json
import os
from xml.dom import minidom

from db_schema_and_constants import APPS
from db_populate_for_app import populate_product_metadata_for_app


def populate_tone_mobile_product_metadata(cxn, extracted_json_dir):
    # Rumble LT, Studio, Stage support "eq" modules instead of "reverb"
    # For the moment we are ignoring these
    _TONE_MOBILE_MODULE_TYPES = ( "amp", "stomp", "mod", "delay", "reverb", ) 
    ( _TONE_MOBILE_APP_ID, ) = [ k for k in APPS.keys() if APPS[k][0] == 'fender-tone-mobile' ]
    _PRODUCT_NAME_FILTER = None
    _get_root_node = lambda json_filename: None
    _get_product_nodes = lambda root_node: ( 
        # The Fender Tone LT Mobile app supports Mustang GT, GTX, LTX and 
        # Mustang Micro Plus models and also two non-LT Rumble models
        # (6204, "mmp"),         # Mustang Micro Plus; released 2024
        (6205, "mustang-ltx"), # Mustang LTX50, LTX100; released 2025

        # For the moment we are mainly interested in the MMP 
        #(6201, "mustang-gt"),  # Mustang GT40, GT100, GT200; released around 2016
        #(6202, "rumble"),      # Rumble Studio 40, Stage 800; released around 2016
        #(6203, "mustang-gtx"), # Mustang GTX50, GTX100; released around 2020
        #(6205, "mustang-ltx"), # Mustang LTX50, LTX100; released 2025
    )
    _get_product_name_and_id = lambda product_node: product_node
    _get_module_nodes = lambda product_node, module_type_name: __get_module_nodes(product_node, module_type_name)
    _get_module_name_and_id = lambda module_node: __get_module_name_and_id(module_node)
    _get_module_aliases = lambda module_node: module_node[_ALIAS_FROM_ML]
    populate_product_metadata_for_app(
        cxn, extracted_json_dir, 
        _TONE_MOBILE_MODULE_TYPES, _TONE_MOBILE_APP_ID, _PRODUCT_NAME_FILTER, 
        _get_root_node, _get_product_nodes, _get_product_name_and_id,
         _get_module_nodes, _get_module_name_and_id, _get_module_aliases
    )

_EXTRACTED_MOBILE_DATA_DIR = "_work/tone_mobile_data"
_MODULE_NAME_WITHOUT_PREFIX = "_name_without_prefix"
_MODULE_TYPE_NAME = "_module_type_name"
_ALIAS_FROM_ML = "_alias_from_module_list"

def __get_module_nodes(product_node, module_type_name):
    global _missing_modules
    product_name = product_node[1]
    product_modules = None
    if product_name == "mustang-gtx":
        ( product_modules, ) = _mobile_json_objects(f"config/productFamily-gtx")
    elif product_name == "rumble":
        ( product_modules, ) = _mobile_json_objects(f"config/productFamily-rumble")
    elif product_name == "mmp":
        ( product_modules, ) = _mobile_json_objects(f"config/productFamily-mustang-micro-plus")
    elif product_name == "mustang-ltx":
        ( product_modules, ) = _mobile_json_objects(f"config/productFamily-mustang-ltx")
    else:
        ( product_modules, ) = _mobile_json_objects(f"config/productFamily-mustang")
    dspunits_for_type = None
    if( 
        (product_name == "mustang" and module_type_name == "eq") or
        (product_name == "rumble" and module_type_name == "reverb")
    ):
        # rumble has no 'reverb' modules, mustang has no 'eq' modules
        return []
    elif module_type_name == "amp":
            dspunits_for_type = product_modules[module_type_name]["dspUnits"]        
    else:
        try:
            ( dspunits_for_type, ) =  [
                ec["dspUnits"]
                for ec in product_modules["effectCategories"]
                if ec["categoryName"] == module_type_name 
            ]
        except ValueError:
            return []
    product_modules = []
    for du in dspunits_for_type:
        merged_modules = {}
        trimmed_module_name = du["FenderId"].replace("DUBS_","").replace("ACD_","").replace("Mustang","").replace("Reverb","")
        merged_modules[_MODULE_NAME_WITHOUT_PREFIX] = du["FenderId"]
        merged_modules[_MODULE_TYPE_NAME] = module_type_name
        merged_modules[_ALIAS_FROM_ML] = du.get("menuName18Max",trimmed_module_name)
        product_modules += [ merged_modules ]
    return product_modules


_next_mobile_module_id = 7201
_MOBILE_MODULE_NAMES_TO_TYPES_AND_IDS = {}
def __get_module_name_and_id(module_node):
    global _next_mobile_module_id
    module_key = ( 
        module_node[_MODULE_TYPE_NAME], 
        module_node[_MODULE_NAME_WITHOUT_PREFIX]
    )
    if  module_key not in _MOBILE_MODULE_NAMES_TO_TYPES_AND_IDS.keys():
        _MOBILE_MODULE_NAMES_TO_TYPES_AND_IDS[module_key] = _next_mobile_module_id
        _next_mobile_module_id +=1
    return (module_key[1], _MOBILE_MODULE_NAMES_TO_TYPES_AND_IDS[module_key])


def _mobile_json_objects(fname_prefix):
    matching_paths = [
        os.path.join(_EXTRACTED_MOBILE_DATA_DIR,fname_prefix) + ".json"
    ]
    return [ json.load(open(path)) for path in matching_paths ]