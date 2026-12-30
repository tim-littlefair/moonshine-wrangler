#! python

# process_tone_mobile_xapk.py

import os
import shutil
import subprocess
import sys

from helpers import extract_streams_and_paths
from helpers import set_indent_level, find_strings, save_file

_TONE_MOBILE_XAPK_PATH = "./_work/reference_files/Fender+Tone_5.1.3.112680_APKPure.xapk"
_TONE_MOBILE_DATA = "./_work/tone_mobile_data"

def extract_metadata():
    shutil.rmtree(_TONE_MOBILE_DATA,ignore_errors=True)

    streams_and_paths = extract_streams_and_paths(
        _TONE_MOBILE_XAPK_PATH,
        extension_list = [ ".xapk", ".apk", ".zip", ]
    )
    #print("\n".join([str(s_and_p) for s_and_p in streams_and_paths]))
    for s,p,_ in streams_and_paths:
        if (
            p in ( 'AndroidManifest.xml', 'stamp-cert-sha256', ) or
            p.startswith("META-INF") or 
            p.startswith("res") or
            p.endswith(".png") or
            "skin" in p or
            False
        ):
            pass  
        elif p == "config.arm64_v8a.apk":
            find_strings(s, p, _TONE_MOBILE_DATA+"/config")
        elif p == "lib/arm64-v8a/libmustangdevice.so":
            find_strings(s, p, _TONE_MOBILE_DATA+"/libmustang")
        elif p.startswith("lib/arm64-v8a/libtone"):
            find_strings(s, p, _TONE_MOBILE_DATA+"/libtone")
        else:
            _, ext = os.path.splitext(p)
            if ext in (".xml", ".plugin", ".package", ".dex", ):
                save_file(s, p, _TONE_MOBILE_DATA+"/other")
            else:
                print(f"Discarding {p}")



def extract_fenderid_roots():
    dubs_prefix_regex = "DUBS_[[:alnum:]_]+"
    acd_prefix_regex = "ACD_[[:alnum:]_]+"
    grep_cmd = f"grep -h -E -o -e {dubs_prefix_regex} -e {acd_prefix_regex} {_TONE_MOBILE_DATA}/productFamily-mustang.json|sort|uniq"
    grep_result = subprocess.run(grep_cmd, shell=True, text=True, capture_output=True)
    grep_result.check_returncode()
    all_fender_ids = grep_result.stdout.strip().split("\n")
    all_fid_suffixes = [
        fid.replace("DUBS_","").replace("ACD_","")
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
        if next_fid_root in ("Fuzz","Wah",):
            # There are multiple effects containing the 
            # substrings Fuzz and Wah which we do not wish to 
            # treat as variants of a common family
            # TBD: Are there any other substrings
            # we need to handle here
            pass
        else:
            for variant_candidate in fid_roots_to_process:
                if next_fid_root in variant_candidate:
                    variants += [ variant_candidate ]
                    fid_roots_to_process.remove(variant_candidate)
                else:
                    pass
        fid_families[next_fid_root] = variants
    return fid_families

"""
def find_tone_mobile_json_snippets(tone_mobile_dir):
    com_fendertone_apk_bytes = _GWR.extract_file_bytes_from_dmg(
        "_work/reference_files/Fender+Tone_5.1.3.112680_APKPure.xapk",
        "com.fendertone.apk"
    )
    libmustangdevice_so_bytes = _GWR.extract_file_bytes_from_dmg(
        com_fendertone_apk_bytes, "lib/arm64-v8a/libmustangdevice.so"
    )
    fender_tone_macos_executable_strings = _GWR.extract_strings_from_file_bytes(
        com_fendertone_apk_bytes
    )

    json_dict_objects = {}
    candidate_lineno = 0
    while candidate_lineno < len(fender_tone_macos_executable_strings):
        product_module_json_text = None
        try:
            # Note that we choose for candidate_lineno to match the 1-based index
            # of the line in the output if we ran /usr/bin/strings by hand,
            # not the 0-based array subscript.
            candidate_text = fender_tone_macos_executable_strings[candidate_lineno]
            candidate_lineno += 1

            candidate_dict = json.loads(candidate_text)
            if not isinstance(candidate_dict, dict):
                # The line of text was decodeable as JSON but did not
                # deserialize to a dictionary
                # Expected for integers, floats and strings which match
                # JSON constants like null, true, false
                continue
            if len(candidate_dict.keys()) == 0:
                # There are a few empty dictionaries, clearly these
                # are not interesting
                continue
            node_type_and_name = _get_node_type_and_name(candidate_dict)
            if node_type_and_name is None:
                continue
            node_type, node_name = node_type_and_name
            # print(f"{node_type}:{node_name}@{candidate_lineno}")

            " ""
            if node_type == "module_list":
                if product_module_json_text is None:
                    # This line contains a lists of the amp and effect modules
                    # available on the selected family
                    product_module_json_text = candidate_text
                    # Reset the line number to zero to trigger
                    # reprocessing of all lines already checked
                    candidate_lineno = 0
                    # No further processing on this pass - the line
                    # will be saved to a file with the right line number
                    # when it is reached in the next pass
                    continue
                else:
                    pass
            elif product_module_json_text is None:
                # We haven't seen the module_list node yet so
                # we don't know which effects to preserve and
                # which to ignore.
                # Ignore for now, this line will be processed again after
                # the module list is seen and the line number is reset.
                continue
            # " ""

            if node_type == "preset":
                candidate_dict = _make_preset_canonical(candidate_dict)
            candidate_pretty_json = json.dumps(candidate_dict, indent=4, sort_keys=True)
            candidate_pretty_hash = hashlib.sha256(candidate_pretty_json.encode("utf-8")).hexdigest()[0:7]
            if candidate_pretty_hash not in json_dict_objects.keys():

                # First occurrence of a particular canonical JSON text has been seen

                # The LT data captured includes metadata associated with the
                # Fender Rumble LT25 as well as the Mustang LT25/LT40S/LT50
                # amps.
                # We use the product_family_name parameter to restrict the data
                # captured to one family or the other so that we have
                # less data to plough through.
                candidate_fname = None
                if node_type == "preset":
                    product_name = candidate_dict["info"]["product_id"]
                    candidate_fname = f"{node_type}-{node_name}-{product_name}-{candidate_pretty_hash}.json"
                else:
                    candidate_fenderid = candidate_dict.get("FenderId", "")
                    " ""
                    if candidate_fenderid not in product_module_json_text:
                        # print(f"Filtering candidate of type {node_type} with FenderId {candidate_fenderid}")
                        continue
                    else:
                        pass
                    " ""
                    candidate_fname = f"{node_type}-{node_name}-{candidate_pretty_hash}.json"
                json_dict_objects[candidate_pretty_hash] = [
                    candidate_fname, candidate_pretty_json, [str(candidate_lineno),]
                ]
            else:
                # Second or later occurrence of a particular pattern has been seen
                json_dict_objects[candidate_pretty_hash][2] += [str(candidate_lineno),]
        except json.decoder.JSONDecodeError:
            continue
    # All snippets have been processed - dump the valid ones
    os.makedirs(tone_mobile_dir, exist_ok=True)
    lines_to_fnames = {}
    fnames_to_lines_csv = open(os.path.join(tone_mobile_dir, "_fnames_to_lines.csv"), "wt")
    for fname, text, lines in sorted(json_dict_objects.values()):
        line_list = ", ".join(sorted(lines))
        open(os.path.join(tone_mobile_dir, fname), "wt").write(text)
        print(f"{fname} found at line(s): {line_list}")
        for lineno in lines:
            lines_to_fnames[int(lineno)]=fname
        print(f'{fname},"{line_list}"',file=fnames_to_lines_csv)
    fnames_to_lines_csv.close()
    lines_to_fnames_csv = open(os.path.join(tone_mobile_dir, "_lines_to_fnames.csv"), "wt")
    for lineno in sorted(lines_to_fnames.keys()):
        print(f'{lineno},{lines_to_fnames[lineno]}',file=lines_to_fnames_csv)
    lines_to_fnames_csv.close()

    # For most or all of the DSP module definitions there are multiple JSON files
    # I am presuming that this reflects (hopefully small) differences in the definitions
    # between FMIC device models supported by the Fender TONE LT Desktop software.
    # I am going to make the assumption that the definitions are grouped by target model
    # in the source code, and that I can use the order of occurrence of the JSON strings
    # as a grouping mechanism to select a single coherent set of definitions.
    " ""
    first_line_of_group = min(lines_to_fnames.keys())
    last_line_of_group = first_line_of_group
    " ""
    group_start_lineno = None
    group_index = 0
    last_line_in_file = max(lines_to_fnames.keys())
    last_line_processed = 0
    _MIN_GAP_BETWEEN_GROUPS=1000
    for lineno in sorted(lines_to_fnames.keys()):
        fname_at_line = lines_to_fnames[lineno]
        if (
            fname_at_line.startswith("module_list") or 
            lineno==last_line_in_file or 
            lineno > last_line_processed + _MIN_GAP_BETWEEN_GROUPS
        ):
            ##if group_start_lineno is None:
            ##    print(f"No files found for {fname_at_line}",file=sys.stderr)
            ##    continue
            if group_start_lineno is not None:
                group_csv_basename = f"_module-group-{group_index}.csv"
                group_fnames = []
                for group_lineno in range(group_start_lineno, lineno):
                    if group_lineno in lines_to_fnames.keys():
                        group_fnames += [ lines_to_fnames[group_lineno] ]
                group_csv = open(os.path.join(tone_mobile_dir,group_csv_basename),"wt")
                if fname_at_line.startswith("module_list"):
                    print(fname_at_line,file=group_csv)
                else:
                    print("?",file=group_csv)
                for fname in sorted(set(group_fnames)):
                    print(fname,file=group_csv)
                group_csv.close()
                print(
                    f"{group_csv_basename} contains modules from lines {group_start_lineno} to {lineno}"
                )
                group_start_lineno = lineno + 1
                group_index += 1
            elif group_start_lineno is None:
                group_start_lineno = lineno
                # back off one line and reprocess
                lineno = lineno-1
            last_line_processed = lineno
    """
   
if __name__ == "__main__":
    if os.path.exists(_TONE_MOBILE_XAPK_PATH) is False:
        print("",file=sys.stderr)
        print(f"{_TONE_MOBILE_XAPK_PATH} not found",file=sys.stderr)
        print(f"This file may need to be downloaded manually from:",file=sys.stderr)
        print(f"https://apkpure.com/fender-tone/com.fender.tone",file=sys.stderr)
        print("",file=sys.stderr)
        sys.exit(1)
    extract_metadata()
    #all_fid_roots = extract_fenderid_roots()
    #fid_roots_sorted_by_length = sorted(all_fid_roots,key=len)
    #fid_families = group_fids_into_families(fid_roots_sorted_by_length)
    #print("!\n!".join(sorted(fid_families.keys())))
    #print(len(fid_families.keys()))


