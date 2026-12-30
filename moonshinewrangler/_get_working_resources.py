# python3
# _get_working_resources.py
# Author: Tim Littlefair, October 2025-
# The purpose of this script is to provide a standardized method of
# acquiring all of the reference files used by the build of this
# library which, for copyright and other reasons, we prefer not
# to store in version control.

import hashlib
import os
import requests
import shutil
import time
import subprocess


# URLS which, as at 3/1/2026, can be used programmatically to download reference files listed above
_REFERENCE_FILE_DIRECT_URLS = (
    
    ### Note that all items in this list are either 1-tuples or 2-tuples.
    ### The first element of all tuples is the URL for the file
    ### + if the URL for the file ends with a sensible name to save the file to, 
    ###   there is no second element in the tuple and the save filename is 
    ###   discovered by running os.path.basename() on the URL
    ### + if the URL for the file does not end in a sensible filename, there is 
    ###   a second element which is the save filename (which is also passed through
    ###   os.path.basename(), which does not change its value)

    # + Fender FUSE (interoperating with 'classic' v1/v2 Mustang I/II/III/IV/V)
    ('https://www.fmicassets.com/fender/support/software/fender_software/fender_fuse/pc/FenderFUSE_FULL_2.7.1.exe',),
    ('https://www.fmicassets.com/fender/support/software/fender_software/fender_fuse/mac/FenderFUSE_FULL_2.7.1.dmg',),

    # + Fender Tone LT Desktop (interoperating with Mustang LT25, LT50, LT40S and Rumble LT25)
    ('https://download.fender.com/tone/windows/Fender Tone.msi',),
    ('https://download.fender.com/tone/macos/Fender Tone.dmg',),


    # + Fender Tone Mobile (interoperating with GT-, GTX-, LTX- series and Mustang Micro Plus)
    # See manual download items dictionary

    # The following files are the Windows and macOS versions of a firmware updater for the Mustang Micro Plus
    ('https://www.fmicassets.com/Damroot/Original/10132/Fender-Device-Manager-Installer_v1_1.exe',),
    ('https://www.fmicassets.com/Damroot/Original/10132/Fender-Device-Manager_v1_1.dmg',),

    # Manuals for classic, LT40S, GTX- and MMP devices
    ('https://www.fmicassets.com/Damroot/Original/10001/OM_leg_gtramp_Mustang_12_Advanced_Manual_English.pdf',),
    ('https://www.fmicassets.com/Damroot/Original/10001/OM_23114XX000_Mustang_LT40S_US.pdf',),
    ('https://www.fmicassets.com/Damroot/Original/10062/OM_2311600000_Mustang-Micro-Plus_EN.pdf',),
    ('https://www.fmicassets.com/Damroot/Original/10001/OM_2310700000_Mustang_GTX_expanded_manual_ENGLISH.pdf',),
    ('https://www.fmicassets.com/Damroot/Original/10116/OM_2311700000_Mustang-LTX50_EN.pdf',),
    ('https://www.fmicassets.com/Damroot/Original/10001/OM_leg_gtramp_FUSE_MANUAL.pdf',),
    ('https://guitarpedaldemos.com/wp-content/uploads/2020/04/MustangI-V_v.2_advanced_manual_revA_English.pdf',),
    ('https://guitarpedaldemos.com/wp-content/uploads/2025/06/Fender_FUSE_2.0_manual_for__Mustang_1-2_Rev-G_English.pdf',),

    # Archives of .fuse files collected and preserved by the user community 
    # directly after Fender took down the web fuse.fender.com infrastructure
    # supporting of sharing of presets in the .fuse format supported by the 
    # Fender FUSE companion app
    # The following files are sourced from:
    # https://guitarpedaldemos.com/fender-fuse-mustang-v2-archive
    # For some reason Wayback Machine/archive.org fails to capture them
    ('https://guitarpedaldemos.com/wp-content/uploads/2020/04/entire-archive.zip',),
    ('https://guitarpedaldemos.com/wp-content/uploads/2020/04/intheblues.zip',),
    ('https://guitarpedaldemos.com/wp-content/uploads/2020/04/factory-presets.zip',),


)

# URLS which, as at 3/1/2026, can be used manually with a browser to download
# files for which no direct URL is known into the reference files directory.
# Expect to need to click through one or two additional links to get the
# target file(s)

_REFERENCE_FILE_MANUAL_URLS = {
    # As at 3/1/2023, page accessible via the following URL 
    # provides click through download links for the following Mustang firmware files:
    "https://drivers.softpedia.com/dyn-search.php?search_term=Fender+Mustang" : (
        # for both (v1) Mustang I and  II
        "MustangI-II_1.10.zip",
        # for all of (v1) Mustang III, IV and V
        "MustangIII-V_1.10.zip",
        # for both of v2 Mustang I amd II
        "V2_Mustang1_2.2.zip",
        # for all of v2 Mustang III, IV and V
        "V2_Mustang3_2.2.zip",
        # Mustang Floor is a device in pedal-board
        # form factor device introduced in 2012,
        # probably similar to the v1 Mustangs
        "MustangFloor_1.4.zip",    
    ),

    # As at 29/8/2026, page accessible via the following URL 
    # provides click through download links for various versions
    # pf the FenderTone Android app for Mustang GT-, GTX-, LTX- series 
    # and the Mustang Micro Plus.
    "https://apkpure.com/fender-tone/com.fender.tone" : (
        "Fender+Tone_5.1.3.112680_APKPure.xapk",
        # Older versions - we might look at these if we
        # want to check for module/attribute naming changes
        # over time
        "Fender Tone_5.0.2.108713_APKPure.xapk",
        "Fender Tone_5.0.1.108230_APKPure.xapk",
        "Fender Tone_4.0.8.105337_APKPure.xapk",
        "Fender Tone_5.0.0.107865_APKPure.xapk",
        "Fender Tone_3.1.0_APKPure.apk",
    ),

    "https://au.fender.com/products/mustang-lt40s" : (
        "Fender Tone.dmg",
        "Fender Tone.msi"
    )
}

_REFERENCE_FILE_EXPECTED_CHECKSUMS = {
    "Fender+Tone_5.1.3.112680_APKPure.xapk": "5c1c412db85f61d936968898726fcd11743f38c6724487e8c19c874a0f5a0f2b",
    "Fender Tone.dmg": "be78cbb8528af3c702d0e9b41d6002ea3ff5f1ffab253b2f4f5407ab881041fb",
    "Fender Tone.msi": "52884540ceae1f7dc507e5a387dbb31c6083c1747f6e2a83c53b8e1dff69fb29",
    "FenderFUSE_FULL_2.7.1.dmg": "e68de1a1c1068d34dda354e2678ddac4a796b2ccdface95b034a438455442919",
    "FenderFUSE_FULL_2.7.1.exe": "38bb32a2dff5549067efb99aa1d4caf70331a1b67b2882cf97fcea97c4d09f26",
    "Fender_FUSE_2.0_manual_for__Mustang_1-2_Rev-G_English.pdf": "59edf9b8eb50d36ad880bd4d12b52a36c43946bd3b643c085dd95a738ae53d99",
    "MustangI-V_v.2_advanced_manual_revA_English.pdf": "211ff31cfaa16be6c6720c5c2844455355d9846835c1b01956f9759d285e740f",
    "OM_2310700000_Mustang_GTX_expanded_manual_ENGLISH.pdf": "1a6c25e8bbd75144e42024d4db62518aefe10e0bd4668d8f566724f521fd2480",
    "OM_23114XX000_Mustang_LT40S_US.pdf": "9a99d378a96bf744cc00fd7f3675a2d305e2077e055bd8e1fd6a66cd81ab56b2",
    # As of Dec 2026, the checksum of the file served as the owners manual of the MMP has changed
    # since this script was last worked on earlier in the 2026.
    # The original checksum is in the commented line below - presumably the older version reflected
    # the original factory firmware version 1.0.39 shipped on my MMP, and the newer one reflects
    # current firmware 1.1.11.
    # I don't have a reference copy of the older file, but I suspect that the differences are minor.
    # "OM_2311600000_Mustang-Micro-Plus_EN.pdf": "8c24172a4b6e7f8aab88111b031d122f81133f962583e0ea305a03f394c0e2dc",
    "OM_2311600000_Mustang-Micro-Plus_EN.pdf": "322cda7ee5e443454001154b922ef45aeee75a7d61f7af47496cfb69de70a7c4",
    "OM_2311700000_Mustang-LTX50_EN.pdf": "8ec9f1920e7660e24428ade009d03bbf0266a12ed104fd04bed537ebeeff0b67",
    "OM_leg_gtramp_FUSE_MANUAL.pdf": "2a6da151721bf2dbbd02754f54bd4cca17c40b81f9948b2a43b3bc8f1c84e325",
    "OM_leg_gtramp_Mustang_12_Advanced_Manual_English.pdf": "df241e7f0c2e6809d60f88d3d3400ccfcc554dd6fbefd3a85d0b409b795de1ba",
    "MustangFloor_1.4.zip": "d4073df1dfae01d8ac36de5a1590e4d5931f65b2aa73a9163f50c2211022c21f",
    "MustangI-II_1.10.zip": "d338c4de73d3c9ce05ff57cb08a0ec8966b39ce36d350a5a365fa56b70c8b4ec",
    "MustangI-V_v.2_advanced_manual_revA_English.pdf": "211ff31cfaa16be6c6720c5c2844455355d9846835c1b01956f9759d285e740f",
    "MustangIII-V_1.10.zip": "d0b9b865d91f3bfe38744309e894fe3ff5ef1e8d5cd75a09b8afcb2bd1fd741d",
    "V2_Mustang1_2.2.zip": "b8542354fd396cc37da615a2abf07c85c706186f8d9325b588ba03de7918d962",
    "V2_Mustang3_2.2.zip": "80a23011bfafa738cef78e8a10ac15df58320217d0e0af323cf5566093079492",
    "Fender-Device-Manager_v1_1.dmg": "44d5dabb231da9b95ca926f2e6fd5d65651e0d1fd3aa7d1491361291742d8b2e",
    "entire-archive.zip": "562301403fa77b4e9ea09eb21f0a043be0aff7a2278a517151c7aef1c3ebd785",
    "factory-presets.zip": "6579c4ab6ecc3af6245d43b6ec075ff81da649e8c57b5fd6d5514fa9a430b6a0",
    "intheblues.zip": "87def677aedaee5e4dc5dfcd6a7767916696802c56fb1eba8778f634429b30f9"    
}

def checksum(dirname, filename):
    return hashlib.sha256(
        open(os.path.join(dirname,filename),"rb").read()
    ).hexdigest()

def get_reference_files(target_dir, downloads_dir=None):
    if downloads_dir is None:
        print("No directory specified for cached manual downloads")
    elif os.path.exists(downloads_dir) is False:
        print(f"No directory found at {downloads_dir}")
        print("Continuing without cache directory for manual downloads")
        downloads_dir=None
    else:
        print(f"Script will check for cached manual downloads in {downloads_dir}")
    os.makedirs(target_dir, exist_ok=True)
    required_files = sorted(_REFERENCE_FILE_EXPECTED_CHECKSUMS.keys())
    files_to_download = []
    files_present_and_correct = []
    files_present_but_incorrect = []
    for f in required_files:
        expected_checksum = _REFERENCE_FILE_EXPECTED_CHECKSUMS[f]
        if os.path.exists(os.path.join(target_dir, f)):
            pass
        elif (
            downloads_dir is not None and
            os.path.exists(os.path.join(downloads_dir, f))
        ):
            shutil.copyfile(
                os.path.join(downloads_dir, f),
                os.path.join(target_dir, f)
            )
        else:
            files_to_download += [ f ]
            continue
        actual_checksum = checksum(target_dir,f)
        if actual_checksum == expected_checksum:
            files_present_and_correct += [ f ]
        else:
            files_present_but_incorrect += [ f"{f} (actual_checksum={actual_checksum})" ]

    if len(files_present_and_correct)>0:
        print("\n + ".join(
            [ "The following file(s) are present and have expected checksum(s):" ] +
            files_present_and_correct
        ))
    if len(files_present_but_incorrect)>0:
        print("\n + ".join(
            [ "The following file(s) are present but have unexpected checksums:" ] +
            files_present_but_incorrect
        ))
        print("Remove or rename the existing files to re-attempt download")
    files_to_download_manually = {}
    urls_to_download = []
    direct_url_filenames = [ 
        # For URLs which end in a filename, the filename is extracted
        # from the URL, which is the only item in the url_entry tuple 
        # using os.path.basename().
        # For (presently the single) URL(s) which does not end a filename
        # the url_entry contains a second item which is the bare filename, 
        # which is still passed through os.path.basename() which does not change
        # it.
        os.path.basename(url_entry[-1])  
        for url_entry in _REFERENCE_FILE_DIRECT_URLS 
    ] 
    for f in files_to_download:
        if f in direct_url_filenames:
            urls_to_download += [ 
                url_entry[0] 
                for url_entry in _REFERENCE_FILE_DIRECT_URLS 
                if os.path.basename(url_entry[-1])==f
            ]
        else:
            ( manual_url, ) = [ 
                url for url in _REFERENCE_FILE_MANUAL_URLS.keys()
                if f in _REFERENCE_FILE_MANUAL_URLS[url]
            ]
            files_to_download_manually[manual_url] = (
                files_to_download_manually.get(manual_url,[]) + [f]
            )
    if(len(files_to_download_manually)>0):
        print("The following files are not present but can be downloaded manually from the URLs shown:")
        for url in files_to_download_manually.keys():
            print("\n  - ".join(
                [ " + " + url ] +
                list(files_to_download_manually[url])
            ))            
    if(len(urls_to_download)>0):
        print("\n + ".join(
            ["Additional files will be downloaded directly from the URLs shown:"] + 
            urls_to_download
        ))
    for url in urls_to_download:
        ( save_basename, ) = [
            os.path.basename(url_entry[-1])
            for url_entry in _REFERENCE_FILE_DIRECT_URLS
            if url_entry[0]==url
        ]
        save_path = os.path.join(target_dir, save_basename)
        if os.path.exists(save_path):
            print(f"{save_path} already found (not checked)")
            continue
        print(f"requesting {save_basename} from {url}", flush=True)
        start_time = time.time()
        request_headers={}
        response = requests.get(url, stream=True,headers=request_headers)
        response.raise_for_status()
        with open(save_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=102400):
                f.write(chunk)
        duration = int(time.time()-start_time)
        print(f"completed after {duration} seconds",flush=True)


def extract_file_bytes_from_dmg(dmg_path, file_entry_path):
    extract_cmd = f"/usr/bin/7z x '{dmg_path}' -so '{file_entry_path}'"
    sp_result = subprocess.run(extract_cmd, shell=True, capture_output=True)
    assert sp_result.returncode == 0
    return sp_result.stdout


def extract_strings_from_file_bytes(file_bytes):
    extract_cmd = "/usr/bin/strings"
    sp_result = subprocess.run(
        extract_cmd, shell=True, capture_output=True,
        input=file_bytes
    )
    assert sp_result.returncode == 0
    return str(sp_result.stdout, "UTF-8").split("\n")


def filter_name_chars(s):
    s = s.replace(" ", "_")
    return "".join([char for char in s if char.isalnum() or char == "_"])


def filter_fender_id(s):
    regex_list = ("DUBS_Mustang", "DUBS_", "Reverb", "ACD_", "GT")
    for regex in regex_list:
        s = s.replace(regex, "")
    return s


if __name__ == "__main__":

    import hashlib
    import json
    import sys

    _REFERENCE_FILE_PATH = "_work/reference_files"

    # scripts/run_all.sh switches --no-dldir and --dldir somedir
    # set the DLDIR environment variable to set a cache directory
    # where this script can find manually downloaded files
    _DOWNLOADS_DIR_PATH = os.environ.get("DLDIR", None)
    if _DOWNLOADS_DIR_PATH is None:
        # Default behaviour if nothing in environment
        _DOWNLOADS_DIR_PATH = os.path.expanduser("~/Downloads")
    elif _DOWNLOADS_DIR_PATH == "":
        # Explicit empty string in environment is an indicator that we don't 
        # wish to check a downloads directory
       _DOWNLOADS_DIR_PATH = None
    else:
        # Explicit cache directory for manual downloads
        _DOWNLOADS_DIR_PATH = os.path.expanduser(_DOWNLOADS_DIR_PATH)
    get_reference_files(_REFERENCE_FILE_PATH, _DOWNLOADS_DIR_PATH)
    expected_checksums = { }
    actual_checksums = { }
    if False: # enable temporarily when adding new files
        for f in os.listdir(_REFERENCE_FILE_PATH):
            actual_checksums[f]=checksum(_REFERENCE_FILE_PATH,f)
        json.dump(actual_checksums, sys.stdout, indent=4, sort_keys=True)

