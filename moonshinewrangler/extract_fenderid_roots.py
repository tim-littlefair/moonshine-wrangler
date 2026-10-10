#! python

# process_tone_mobile_xapk.py

import os
import shutil
import re
import subprocess
import sqlite3
import sys

_TONE_LT_FILES = "./_work/tone_lt_data/module-list-*.json"
_TONE_MOBILE_FILES="./_work/tone_mobile_data/productFamily-*.json"

_FID_PREFIX_AND_SUFFIX_PATTERNS = [
    re.compile("^DUBS_"),
    re.compile("^ACD_"),
    re.compile("^Fender"),
    re.compile("^Mustang"),
    re.compile("ACD$"),
    re.compile("GT$"),
    # The suffix Reverb is handled explicitly below because we want
    # to strip it from effects of type reverb, but not from the 
    # amp name SonicReverb
    # re.compile("Reverb") 
]
def strip_prefixes_and_suffixes(full_fenderid):
    fid_root = full_fenderid
    for p in _FID_PREFIX_AND_SUFFIX_PATTERNS:
        fid_root = re.sub(p, "", fid_root)
    if fid_root != "SuperReverb":
        fid_root = re.sub("Reverb$", "", fid_root)
    return fid_root

def extract_fenderid_roots():
    dubs_prefix_regex = "DUBS_[[:alnum:]_]+"
    acd_prefix_regex = "ACD_[[:alnum:]_]+"
    grep_cmd = f"grep -h -E -o -e {dubs_prefix_regex} -e {acd_prefix_regex} {_TONE_LT_FILES} {_TONE_MOBILE_FILES}|sort|uniq"
    grep_result = subprocess.run(grep_cmd, shell=True, text=True, capture_output=True)
    grep_result.check_returncode()
    all_fender_ids = grep_result.stdout.strip().split("\n")
    all_fid_suffixes = [
        strip_prefixes_and_suffixes(fid)
        for fid in all_fender_ids
    ]
    all_fid_suffixes.sort()
    last_suffix = "_"
    all_fid_roots = []
    for fid_root in all_fid_suffixes:
        if fid_root == last_suffix:
            continue
        else:
            all_fid_roots += [ fid_root ]
        last_suffix=fid_root
    return all_fid_roots

def group_fids_into_families(all_fid_roots):
    fid_roots_to_process = list(reversed(all_fid_roots))
    fid_families = {}
    while len(fid_roots_to_process)>0:
        next_fid_root = fid_roots_to_process.pop()
        variants = []
        if next_fid_root in ("Fuzz","Wah", "Phaser","Whammy"):
            # There are multiple effects containing the 
            # substrings Fuzz, Wah etc which we do not wish to 
            # treat as variants of a common family
            # TBD: Are there any other substrings
            # we need to handle here
            pass
        else:
            for variant_candidate in fid_roots_to_process:
                if next_fid_root in variant_candidate:
                    variants += [ variant_candidate ]
                    fid_roots_to_process.remove(variant_candidate)
                    # print(f"{variant_candidate} -> {next_fid_root}")
                else:
                    pass
        fid_families[next_fid_root] = variants
    return fid_families

def extract_families():
    all_fid_roots = extract_fenderid_roots()
    fid_roots_sorted_by_length = sorted(all_fid_roots,key=len)
    return group_fids_into_families(fid_roots_sorted_by_length)


def insert_family_records(cxn, family_name):
    am_rows = cxn.execute(
        "SELECT * FROM app_modules WHERE app_module_name like ?;",
        (f"%{family_name}%",)
    )
    for row in am_rows:
        cxn.execute(
            "INSERT INTO module_families VALUES (?, ?, ?, ?, ?, ?)",
            (row[0], row[1], row[2], row[3], row[4], family_name, )
        )

def list_isolated_module_records(cxn, family_names):

    imr_rows = cxn.execute("""
        SELECT * FROM app_modules am
        WHERE app_module_id NOT IN ( 
            SELECT app_module_id 
            FROM module_families mf
            WHERE MF.module_type_id = am.module_type_id
        )
        ORDER BY module_type_id, app_module_id
    """)
    for row in imr_rows:
        all_names = f"{row[2]};{row[4]}"
        for name in all_names.split(";"):
            name = re.sub(r"[\ \-']","",name)
            name = re.sub("Fender","",name)
            #print("trying", name)
            candidate_families = [
                fn for fn in family_names
                if name in fn
            ]
            if len(candidate_families) == 1:
                cxn.execute(
                    "INSERT INTO module_families VALUES (?, ?, ?, ?, ?, ?)",
                    (row[0], row[1], row[2], row[3], row[4], candidate_families[0], )
                )
                break
    imr_rows = cxn.execute("""
        SELECT * FROM app_modules am
        WHERE app_module_id NOT IN ( 
            SELECT app_module_id 
            FROM module_families mf
            WHERE MF.module_type_id = am.module_type_id
        )
        ORDER BY module_type_id, app_module_id
    """)
    for row in imr_rows:
        print("X",row,"Y")


if __name__ == "__main__":
    fid_families = extract_families()
    print("\n".join(sorted(fid_families.keys())))
    print(len(fid_families.keys()))
    for family_name in fid_families.keys():
        insert_family_records(family_name)
    


