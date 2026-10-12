#! python3

import os
import traceback

from db_schema_and_constants import APPS, create_db_schema, populate_constant_tables, _DB_DIR
from db_populate_from_fuse_data import populate_fuse_product_metadata
from db_populate_from_tone_lt_data import populate_tone_lt_product_metadata
from db_populate_from_tone_mobile_data import populate_tone_mobile_product_metadata
from extract_fenderid_roots import extract_families, insert_family_records, add_fuse_modules_to_families, report_on_families

def dump(cxn):
    for tbl in ( 
        # "apps", "app_products", "module_types", 
        "app_modules", 
        # "app_product_modules" 
    ):
        print(f"{tbl}:","|".join([s[1] for s in cxn.execute(f"PRAGMA TABLE_INFO('{tbl}')")]))
        for row in cxn.execute(f"SELECT * FROM {tbl} ORDER BY 1,2;"):
            print(row)

if __name__ == "__main__":
    if os.path.exists(_DB_DIR) is False:
        os.mkdir(_DB_DIR)
    cxn = create_db_schema()
    #cxn.autocommit = True
    try:
        populate_constant_tables(cxn)
        populate_tone_mobile_product_metadata(cxn,"./_work/tone_mobile_data")        
        populate_tone_lt_product_metadata(cxn,"./_work/tone_lt_data")
        populate_fuse_product_metadata(cxn,"_work/fuse_data/all_products.xml")
        #dump(cxn)

        fid_families = extract_families()
        for family_name in sorted(fid_families.keys()):
            insert_family_records(cxn, family_name)
        add_fuse_modules_to_families(cxn, fid_families.keys())
        report_on_families(cxn)

    except:
        traceback.print_exc()
        #dump(cxn)

