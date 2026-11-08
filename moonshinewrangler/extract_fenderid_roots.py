#! python

# process_tone_mobile_xapk.py

import os
import shutil
import re
import subprocess
import sqlite3
import sys

# For the moment, we are only interested in modules mentioned
# in the JSON metadata for the Mustang LT and Mustang Micro Plus 
# devices because these are the devices available to the developer to 
# test.
# The developer will be happy to welcome PRs to (preferably optionally)
# extend the script to cover metadata related to Rumble LT, Studio and Stage,
# Mustang GT/GTX models, if and when the authors of the PRs have the 
# relevant hardware and are prepared to do testing of the maneline software
# (or anything else which integrates data generated under this project).
# NB At the present time the modules mentioned in the metadata for the 
# LTX model are a subset of the modules supported on the MMP's metadata
# so for now there is no reason to do a PR to include these.
_TONE_LT_FILES = "./_work/tone_lt_data/module-list-mustang.json"
_TONE_MOBILE_FILES="./_work/tone_mobile_data/config/productFamily-mustang-micro-plus.json"

_FID_PREFIX_AND_SUFFIX_PATTERNS = [
    re.compile("^DUBS_"),
    re.compile("^ACD_"),
    re.compile("^Fender"),
    re.compile("^Mustang"),
    re.compile("ACD$"),
    re.compile("GT$"),
    re.compile("GTVintage$"),
    re.compile("Lite$"),
    re.compile("Bass$"),
    re.compile("Simple$"),
    re.compile("High$"),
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
    if False:
        pass
    else:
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
                        print(f"{variant_candidate} -> {next_fid_root}")
                    else:
                        pass
            fid_families[next_fid_root] = variants
    return fid_families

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

def link_fuse_module_to_family(cxn, family_names, module_type_id, fuse_module_id, family_name):
    if family_name not in family_names:
        print(f"Family name not found: {family_name}")
        return
    (row,) = cxn.execute("""
        SELECT * FROM app_modules 
        WHERE module_type_id=? 
        AND app_module_id=?
    """,(module_type_id, fuse_module_id))
    cxn.execute(
        "INSERT INTO module_families VALUES (?, ?, ?, ?, ?, ?)",
        (row[0], row[1], row[2], row[3], row[4], family_name, )
    )

def find_orphan_module_records(cxn):
    return cxn.execute("""
        SELECT * FROM app_modules am
        WHERE app_module_id NOT IN ( 
            SELECT app_module_id 
            FROM module_families mf
            WHERE MF.module_type_id = am.module_type_id
        )
        ORDER BY module_type_id, app_module_id
    """)


def add_fuse_modules_to_families(cxn, family_names):
    # Fender Tone LT Desktop and Fender Tone Mobile use string 
    # attributes with tag "FenderId" as the primary identifiers 
    # for modules, and the family names are substrings of these 
    # (after removal of a range of prefixes and suffixes)
    # Fender FUSE uses numeric primary identifiers, but 
    # also has Name and ShortName attributes which might
    # be similar to the UI display names tagged with 'menuName18Max'
    # in the ToneLT/ToneMobile JSON.

    # https://fender-mustang-amps-and-fuse.fandom.com/wiki/Amp_Models
    # contains a list of the Fender FUSE UI amp module names with 
    # the make/model number the module is intended to represent
    # The following family assignments.
    # This information is used in conjuction with the FenderId 
    # and menuName18Max tagged values in in the ToneLT and ToneMobile
    # JSON to group FUSE amps into families.
    link_fuse_module_to_family(cxn, family_names, 0,83,"Deluxe65")     # '65 Deluxe
    link_fuse_module_to_family(cxn, family_names, 0,93,"Rect2")        # American90s;Metal '90s
    link_fuse_module_to_family(cxn, family_names, 0,94,"Jcm800")       # Brit '80s
    link_fuse_module_to_family(cxn, family_names, 0,97,"Ac30Tb")       # Brit '60s
    link_fuse_module_to_family(cxn, family_names, 0,100,"Bassman59")   # '59 Bassman
    link_fuse_module_to_family(cxn, family_names, 0,103,"Deluxe57")    # '57 Deluxe
    link_fuse_module_to_family(cxn, family_names, 0,106,"Princeton65") # Princeton
    link_fuse_module_to_family(cxn, family_names, 0,109,"Evh3")        # Metal 2000
    link_fuse_module_to_family(cxn, family_names, 0,114,"SuperSonic")  # Super-Sonic    
    link_fuse_module_to_family(cxn, family_names, 0,117,"Twin65")      # '65 Twin
    link_fuse_module_to_family(cxn, family_names, 0,121,"Plexi87")     # Brit '70s
    link_fuse_module_to_family(cxn, family_names, 0,124,"Champ57")     # '57 Champ
    link_fuse_module_to_family(cxn, family_names, 0,241,"LinearGain")  # Studio Pre
    link_fuse_module_to_family(cxn, family_names, 0,246,"Twin57")      # '57 Twin
    link_fuse_module_to_family(cxn, family_names, 0,249,"Silvertone")  # '60s Thrift
    link_fuse_module_to_family(cxn, family_names, 0,252,"Or120")       # Brit Colour
    link_fuse_module_to_family(cxn, family_names, 0,255,"DR103")       # Brit Watts

    orphan_app_modules_1 = find_orphan_module_records(cxn)
    if orphan_app_modules_1.rowcount>0:
        # List orphan fuse modules
        print("Orphan modules exist - copy and amend the following lines to fix:")
        for row in orphan_app_modules_1:
            print(f"""    # link_fuse_module_to_family(cxn, family_names, {row[0]},{row[1]},"{row[4]}") # {row[4]}""")
    else:
        #print("There are no orphan modules")
        pass

def extract_families():
    all_fid_roots = extract_fenderid_roots()
    sorted_fid_roots = sorted(all_fid_roots)
    return group_fids_into_families(sorted_fid_roots)

def report_on_families(cxn):
    _MODULE_TYPES = [ "Amplifiers", "Stomp", "Mod", "Delay", "Reverb" ]
    for modtype_id in range(0,5):
        print(_MODULE_TYPES[modtype_id])
        print("-"*20)
        current_family = None
        family_record_rows = cxn.execute("""
            SELECT * FROM module_families 
            WHERE module_type_id = ?
            ORDER BY 6, 1, 2
        """, (modtype_id,))
        for fr in family_record_rows:
            if fr[5]!=current_family:
                current_family=fr[5]
                print(f"\n  {current_family}")
            print(f"""    {fr[1]} {fr[2]} {fr[3]} "{fr[4]}" """)
        print("="*20)


if __name__ == "__main__":
    all_fid_roots = extract_fenderid_roots()
    fid_roots_sorted_by_length = sorted(all_fid_roots,key=len)
    fid_families= group_fids_into_families(fid_roots_sorted_by_length)
    print("\n".join(sorted(fid_families.keys())))
    print(len(fid_families.keys()))
    for family_name in fid_families.keys(): 
        insert_family_records(cxn, family_name)
    add_fuse_modules_to_families()
